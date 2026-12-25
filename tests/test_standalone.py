import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import sys
import unittest
from unittest.mock import patch


if __package__:
    from . import standalone_fixture as fixture
else:
    import standalone_fixture as fixture
from omh import transactions, projection

rt = fixture.rt
st = fixture.st


class StandaloneTests(fixture.StandaloneFixture):
    def test_read_only_plan_and_status_do_not_create_directories(self):
        code, result = self.call("status")
        self.assertEqual(code, 1)  # Not installed yet: reported, still read-only.
        self.assertEqual(result["targets"][0]["state"], "missing")
        self.assertGreater(len(self.call("plan")[1]["changes"]), 0)
        self.assertFalse(self.home.exists())
        self.assertFalse(self.skills.parent.exists())

    def test_command_flags_are_scoped(self):
        for arguments in (
            ["status", "--operation", "install", "--home", str(self.home)],
            ["plan", "--offline", "--home", str(self.home)],
            ["uninstall", "--python", sys.executable, "--home", str(self.home)],
            ["recover", "--bin-dir", "/absolute/bin", "--home", str(self.home)],
            ["update", "--harness", "codex", "--home", str(self.home)],
            ["refresh", "--to", "v9.9.9", "--home", str(self.home)],
            ["status", "--force", "--home", str(self.home)],
            ["uninstall", "--force", "--harness", "codex", "--home", str(self.home)],
            ["plan", "--force", "--operation", "uninstall", "--home", str(self.home)],
            ["plan", "--bin-dir", str(self.root / "bin"), "--operation", "uninstall"],
        ):
            with self.assertRaises(SystemExit) as stopped:
                with (
                    contextlib.redirect_stdout(io.StringIO()),
                    contextlib.redirect_stderr(io.StringIO()),
                ):
                    st.main(arguments)
            self.assertEqual(stopped.exception.code, 2, arguments)

    def test_update_delegates_only_from_the_managed_clone(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = st.main(["update", "--source", str(self.source), "--home", str(self.home)])
        self.assertEqual(code, 1)
        payload = json.loads(err.getvalue())
        self.assertEqual(payload["error"]["code"], "OMH_SOURCE_NOT_MANAGED")
        self.assertIn("omh refresh", payload["error"]["message"])
        # From the managed clone the verb execs the tree's installer (ADR 0009).
        home = self.root / "managed home"
        repo = home / "repo"
        (repo / ".git").mkdir(parents=True)
        with patch.object(st.update.subprocess, "call", return_value=0) as delegate:
            with (
                contextlib.redirect_stdout(io.StringIO()),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                code = st.main(
                    ["update", "--source", str(repo), "--home", str(home), "--to", "v9.9.9"]
                )
        self.assertEqual(code, 0)
        argv, keywords = delegate.call_args
        if os.name == "nt":
            program = shutil.which("powershell") or shutil.which("pwsh")
            self.assertIsNotNone(program)
            expected = [
                program,
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(repo / "install.ps1"),
            ]
        else:
            expected = ["/bin/sh", str(repo / "install.sh")]
        self.assertEqual(argv[0], expected)
        self.assertEqual(keywords["env"]["OMH_HOME"], str(home))
        self.assertEqual(keywords["env"]["OMH_VERSION"], "v9.9.9")
        with patch.object(st.update.subprocess, "call", return_value=0) as forced:
            with (
                contextlib.redirect_stdout(io.StringIO()),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                code = st.main(
                    ["update", "--source", str(repo), "--home", str(home), "--force"]
                )
        self.assertEqual(code, 0)
        forced_argv = forced.call_args[0][0]
        self.assertEqual(forced_argv[-1], "-Force" if os.name == "nt" else "--force")

    def test_update_on_windows_delegates_to_install_ps1(self):
        # The command shape is asserted here, including on POSIX hosts, so the
        # Windows argv does not depend on a Windows runner to be reviewed.
        repo = self.root / "repo"
        program = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"

        def which(name):
            return program if name == "powershell" else None

        with patch("os.name", "nt"), patch("omh.standalone.shutil.which", side_effect=which):
            argv = st.update_installer(repo)
        self.assertEqual(
            argv,
            [
                program,
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(repo / "install.ps1"),
            ],
        )
        with patch("os.name", "nt"), patch("omh.standalone.shutil.which", return_value=None):
            with self.assertRaises(rt.RuntimeFailure) as caught:
                st.update_installer(repo)
        self.assertEqual(caught.exception.code, "OMH_ENVIRONMENT_INVALID")
        self.assertIn("install.ps1", str(caught.exception))

    def test_default_output_is_human_and_json_opts_in(self):
        self.install()
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = st.main(
                [
                    "plan",
                    "--source",
                    str(self.source),
                    "--home",
                    str(self.home),
                    "--skills-root",
                    str(self.skills),
                ]
            )
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertFalse(text.startswith("{"))
        self.assertIn(str(self.skills.parent), text)
        self.assertIn("0 changes", text)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = st.main(
                [
                    "refresh",
                    "--source",
                    str(self.source),
                    "--home",
                    str(self.home),
                    "--skills-root",
                    str(self.skills),
                    "--python",
                    sys.executable,
                    "--external-venv",
                    self.prepared["root"],
                    "--offline",
                ]
            )
        self.assertEqual(code, 0)
        self.assertIn("up to date", out.getvalue())
        self.assertIn(str(self.skills.parent), out.getvalue())

    def test_default_harness_hint_lists_other_installed_targets(self):
        second = self.root / "claude/skills"
        second.mkdir(parents=True)
        self.install()
        self.assertEqual(
            self.call("install", "--harness", "claude-code", "--skills-root", str(second))[0], 0
        )
        self.assertEqual(self.call("uninstall")[0], 0)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = st.main(["plan", "--source", str(self.source), "--home", str(self.home)])
        self.assertEqual(code, 0)
        self.assertIn("defaults to codex", err.getvalue())
        self.assertIn("installed targets: claude", err.getvalue())

    def test_global_instructions_are_projected_protected_and_uninstalled(self):
        self.install()
        instructions = self.skills.parent / "AGENTS.md"
        source = self.source / "agents/global-instructions.md"
        self.assertEqual(instructions.read_bytes(), source.read_bytes())
        receipt = json.loads((self.skills.parent / transactions.OWNER).read_text(encoding="utf-8"))
        self.assertIn("AGENTS.md", receipt["slots"])
        self.assertIn("AGENTS.md", receipt["files"])
        self.assertEqual(self.call("plan")[1]["changes"], [])
        instructions.write_text("# user override\n", encoding="utf-8")
        code, result = self.call("refresh")
        self.assertNotEqual(code, 0, result)
        self.assertEqual(result["error"]["code"], "HARNESS_CONFLICT")
        self.assertIn("User-modified", result["error"]["message"])
        instructions.write_bytes(source.read_bytes())
        self.assertEqual(self.call("refresh")[0], 0)
        self.assertEqual(self.call("uninstall")[0], 0)
        self.assertFalse(instructions.exists())
        for name, text in (("AGENTS.md", "unowned"), ("AGENTS.override.md", "shadow")):
            skills = self.root / f"conflict {name}/skills"
            skills.mkdir(parents=True)
            (skills.parent / name).write_text(text, encoding="utf-8")
            code, result = self.call("install", "--skills-root", str(skills))
            self.assertNotEqual(code, 0, result)
            self.assertEqual(result["error"]["code"], "HARNESS_CONFLICT")

    def test_claude_code_target_uses_its_native_instructions_name(self):
        skills = self.root / "claude/skills"
        skills.mkdir(parents=True)
        code, result = self.call(
            "install", "--harness", "claude-code", "--skills-root", str(skills)
        )
        self.assertEqual(code, 0, result)
        self.assertTrue((skills.parent / "CLAUDE.md").is_file())
        self.assertFalse((skills.parent / "AGENTS.md").exists())
        self.assertEqual(
            (skills.parent / "CLAUDE.md").read_bytes(),
            (self.source / "agents/global-instructions.md").read_bytes(),
        )

    def test_grok_target_defaults_to_grok_root_and_shadows_conflict(self):
        def grok_call(command, *extra):
            out, err = io.StringIO(), io.StringIO()
            arguments = [
                "--source",
                str(self.source),
                "--home",
                str(self.home),
                "--harness",
                "grok",
                "--json",
            ]
            if command in ("prepare", "install", "refresh"):
                arguments += [
                    "--python",
                    sys.executable,
                    "--external-venv",
                    self.prepared["root"],
                    "--offline",
                ]
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = st.main([command, *arguments, *extra])
            return code, json.loads(out.getvalue() or err.getvalue())

        # No --skills-root: the default resolves under the patched HOME.
        code, result = grok_call("install")
        self.assertEqual(code, 0, result)
        grok = Path.home() / ".grok"
        self.assertTrue((grok / "skills/example/SKILL.md").is_file())
        self.assertEqual(
            (grok / "AGENTS.md").read_bytes(),
            (self.source / "agents/global-instructions.md").read_bytes(),
        )
        self.assertEqual(grok_call("uninstall")[0], 0)
        for shadow in ("Claude.md", "AGENT.md"):
            (grok / shadow).write_text("# other rules\n", encoding="utf-8")
            code, result = grok_call("install")
            self.assertNotEqual(code, 0, result)
            self.assertEqual(result["error"]["code"], "HARNESS_CONFLICT")
            self.assertFalse((grok / "skills/sop").exists() and (grok / "skills/example").exists())
            (grok / shadow).unlink()

    def test_shared_script_binding_keeps_windows_backslashes(self):
        source = b'OMH_SHARED_SCRIPTS = Path(__file__).resolve().parents[3] / "scripts"\n'
        support = Path(r"C:\Users\runner\AppData\Local\Temp\omh\.omh-support\workflow")
        bound = projection.bind_shared_scripts(source, support)
        namespace = {}
        exec(b"from pathlib import Path\n" + bound, namespace)
        self.assertEqual(namespace["OMH_SHARED_SCRIPTS"], support)

    def test_stdlib_group_does_not_install_pip(self):
        root = Path(self.prepared["root"])
        pip = root / ("Scripts/pip.exe" if os.name == "nt" else "bin/pip")
        self.assertFalse(pip.exists())
        self.assertTrue((root / "pyvenv.cfg").is_file())


if __name__ == "__main__":
    unittest.main()
