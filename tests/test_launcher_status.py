import contextlib
import io
import json
import os
import shlex
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

if __package__:
    from . import standalone_fixture as fixture
else:
    import standalone_fixture as fixture
from omh import launcher, targets, transactions

ROOT = fixture.ROOT
rt = fixture.rt
st = fixture.st


class LauncherStatusTests(fixture.StandaloneFixture):
    @unittest.skipIf(os.name == "nt", "POSIX launcher shim")
    def test_launcher_shim_lifecycle(self):
        self.install()
        shim = Path.home() / ".local/bin/omh"
        self.assertTrue(shim.is_file())
        self.assertTrue(os.access(shim, os.X_OK))
        record = json.loads((self.home / "shim.json").read_text(encoding="utf-8"))
        self.assertEqual(
            shim.read_bytes(), launcher.shim_script(Path(record["source"]), Path(record["python"]))
        )
        result = subprocess.run(
            [
                str(shim),
                "status",
                "--home",
                str(self.home),
                "--skills-root",
                str(self.skills),
                "--json",
            ],
            env={"PATH": ""},
            capture_output=True,
            text=True,
            timeout=60,
            encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["targets"][0]["owner"], "omh")
        self.assertEqual(self.call("refresh")[0], 0)
        self.assertEqual(self.call("uninstall")[0], 0)
        self.assertTrue(shim.is_file())
        self.assertTrue((self.home / "shim.json").is_file())
        shim.parent.mkdir(parents=True, exist_ok=True)
        shim.write_text("#!/bin/sh\necho other tool\n", encoding="utf-8")
        code, result = self.call("install")
        self.assertNotEqual(code, 0, result)
        self.assertEqual(result["error"]["code"], "HARNESS_CONFLICT")
        self.assertIn("Unowned", result["error"]["message"])
        self.assertFalse((self.skills.parent / transactions.OWNER).exists())

    @unittest.skipIf(os.name == "nt", "POSIX launcher shim")
    def test_launcher_shim_imports_from_a_hostile_source_path(self):
        source = str(self.source)
        self.assertIn("'", source)
        self.assertIn("$()", source)
        self.assertIn("空间", source)
        self.install()
        shim = Path.home() / ".local/bin/omh"
        script = shim.read_text(encoding="utf-8")
        self.assertIn("空间", script)
        self.assertNotIn("\\u7a7a", script)
        self.assertIn("$()", script)
        self.assertIn(shlex.quote(source), script)
        env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
        env["PATH"] = ""
        result = subprocess.run(
            [str(shim), "--help"],
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("usage", result.stdout.lower())

    def test_status_json_matches_runtime_summary(self):
        self.install()
        code, result = self.call_overview()
        self.assertEqual(code, 0, result)
        self.assertEqual([item["id"] for item in result["runtimes"]], ["workflow"])
        self.assertRegex(result["runtimes"][0]["version"], r"^3\.\d+")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            text_code = st.main(["status", "--source", str(self.source), "--home", str(self.home)])
        self.assertEqual(text_code, 0)
        text = output.getvalue()
        self.assertIn(f"workflow({result['runtimes'][0]['version']})", text)
        self.assertIn("✓", text)
        self.assertIn("clean", text)
        if os.name != "nt":
            self.assertIn("→", text)

    def test_home_lock_refuses_competing_index_update(self):
        self.home.mkdir(parents=True)
        program = (
            "import sys\nfrom pathlib import Path\nfrom omh import standalone as st\n"
            "try:\n"
            '    st.remember_target(Path(sys.argv[1]), Path(sys.argv[2]), "codex", Path(sys.argv[3]), True)\n'
            "except st.rt.RuntimeFailure as error:\n"
            "    print(error.code)\n"
            "    raise SystemExit(1)\n"
        )
        with rt.lock(self.home / targets.HOME_LOCK):
            result = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-c",
                    program,
                    str(self.home),
                    str(self.root / "t"),
                    str(self.root / "skills"),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=30,
                encoding="utf-8",
            )
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("HARNESS_RUNTIME_BUSY", result.stdout)
        st.remember_target(
            self.home, self.root / "one", "codex", self.root / "one" / "skills", True
        )
        st.remember_target(
            self.home, self.root / "two", "claude-code", self.root / "two" / "skills", True
        )
        # The index is UTF-8. Windows locale text mode would decode 空间 as cp1252.
        recorded = json.loads((self.home / targets.TARGETS_FILE).read_bytes())
        self.assertEqual(set(recorded), {str(self.root / "one"), str(self.root / "two")})

    def test_stream_reconfigure_failure_is_a_stderr_json_error(self):
        class Stream(io.TextIOBase):
            def __init__(self):
                super().__init__()
                self.parts = []

            def write(self, text):
                self.parts.append(text)
                return len(text)

            def reconfigure(self, **kwargs):
                raise OSError("refused")

        stream = Stream()
        errors = io.StringIO()
        with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(errors):
            code = st.main(["status", "--home", str(self.home)])
        self.assertEqual(code, 1)
        self.assertEqual("".join(stream.parts), "")  # stdout stays a result stream.
        payload = json.loads(errors.getvalue())
        self.assertEqual(payload["error"]["code"], "OMH_ENVIRONMENT_INVALID")
        self.assertIn("stdout encoding", payload["error"]["message"])

    @unittest.skipIf(os.name == "nt", "POSIX launcher shim")
    def test_launcher_shim_honors_an_explicit_bin_directory(self):
        bin_dir = self.root / "custom bin 空间"
        code, result = self.call("install", "--bin-dir", str(bin_dir))
        self.assertEqual(code, 0, result)
        self.assertTrue((bin_dir / "omh").is_file())
        self.assertFalse((Path.home() / ".local/bin").exists())
        code, result = self.call("refresh", "--bin-dir", "relative/bin")
        self.assertNotEqual(code, 0, result)
        self.assertIn("absolute", result["error"]["message"])

    def test_status_overview_lists_every_target_and_reports_anomalies(self):
        second = self.root / "claude/skills"
        second.mkdir(parents=True)
        self.install()
        self.assertEqual(
            self.call("install", "--harness", "claude-code", "--skills-root", str(second))[0], 0
        )
        code, result = self.call_overview()
        self.assertEqual(code, 0, result)
        listed = {item["target"]: item for item in result["targets"]}
        self.assertEqual(set(listed), {str(self.skills.parent), str(second.parent)})
        self.assertTrue(all(item["state"] == "installed" for item in listed.values()))
        self.assertEqual(listed[str(second.parent)]["harness"], "claude-code")
        (self.skills / "example/SKILL.md").write_text("drifted\n", encoding="utf-8")
        code, result = self.call_overview()
        self.assertNotEqual(code, 0)
        drifted = [item for item in result["targets"] if item["target"] == str(self.skills.parent)][
            0
        ]
        self.assertEqual(drifted["modified"], {"skills/example/SKILL.md": "modified"})
        (self.skills / "example/SKILL.md").unlink()
        self.assertEqual(self.call("uninstall")[0], 0)
        code, result = self.call_overview()
        self.assertEqual([item["target"] for item in result["targets"]], [str(second.parent)])

    def test_status_overview_classifies_foreign_and_deleted_targets(self):
        foreign = self.root / "foreign/skills"
        foreign.mkdir(parents=True)
        self.home.mkdir(parents=True, exist_ok=True)
        (foreign.parent / transactions.OWNER).write_text(
            json.dumps(dict(owner="someone-else", manager="elsewhere")), encoding="utf-8"
        )
        (self.home / targets.TARGETS_FILE).write_text(
            json.dumps({str(foreign.parent): dict(harness="codex", skillsRoot=str(foreign))}),
            encoding="utf-8",
        )
        code, result = self.call_overview()
        self.assertNotEqual(code, 0)
        self.assertEqual(result["targets"][0]["state"], "foreign")
        (foreign.parent / transactions.OWNER).unlink()
        code, result = self.call_overview()
        self.assertNotEqual(code, 0)
        self.assertEqual(result["targets"][0]["state"], "missing")

    def test_status_text_output_is_human_readable(self):
        self.install()
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = st.main(["status", "--source", str(self.source), "--home", str(self.home)])
        self.assertEqual(code, 0)
        text = output.getvalue()
        self.assertIn(str(self.skills.parent), text)
        self.assertIn("✓", text)
        self.assertIn("files", text)
        self.assertIn("clean", text)
        self.assertIn("summary: 1 target, all clean", text)

    def test_future_session_executes_without_source_or_environment_binding(self):
        self.install()
        shutil.rmtree(self.source)
        argv = [
            "space arg",
            "中文",
            "quote'",
            '"quoted"',
            "",
            "C:\\path with spaces\\",
            "$(no shell)",
        ]
        result = self.launcher(*argv)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        value = json.loads(result.stdout)
        self.assertEqual(value["argv"], argv)
        self.assertEqual(Path(value["prefix"]), Path(self.prepared["root"]))

    def test_override_is_fail_closed_and_python_environment_is_sanitized(self):
        self.install()
        for override in (
            "",
            "python",
            str(self.root / "missing"),
            str(Path(sys.base_prefix) / ("python.exe" if os.name == "nt" else "bin/python3")),
        ):
            result = self.launcher(override=override)
            self.assertNotEqual(result.returncode, 0, result.stdout)
        result = self.launcher(
            extra_env=dict(
                PYTHONPATH=str(self.root / "injection"),
                PYTHONHOME=str(self.root / "wrong"),
                VIRTUAL_ENV="wrong",
            )
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(
            json.loads(result.stdout)["env"],
            dict(PYTHONPATH=None, PYTHONHOME=None, VIRTUAL_ENV=None),
        )
        self.assertEqual(self.launcher(override=self.prepared["python"]).returncode, 0)


if __name__ == "__main__":
    unittest.main()
