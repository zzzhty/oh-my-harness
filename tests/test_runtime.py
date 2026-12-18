import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import standalone_fixture as fixture
else:
    import standalone_fixture as fixture
ROOT = fixture.ROOT
SPEC = fixture.SPEC
rt = fixture.rt
environment_snapshot = fixture.environment_snapshot


class RuntimeTests(unittest.TestCase):
    PROGRAM = ROOT / "plugins/workflow/scripts/omh_runtime.py"

    def protocol(self, *arguments):
        return subprocess.run(
            [sys.executable, "-I", "-B", str(self.PROGRAM), *arguments],
            capture_output=True,
            text=True,
            timeout=30,
            encoding="utf-8",
        )

    def test_protocol_cli_rejects_unknown_or_missing_arguments(self):
        for arguments in (
            ["prepare", "--requst", "x"],
            ["verify"],
            ["prepare", "--extra-typo"],
            ["run"],
        ):
            result = self.protocol(*arguments)
            self.assertEqual(result.returncode, 2, (arguments, result.stdout, result.stderr))
            self.assertEqual(result.stdout, "")
            self.assertIn("usage:", result.stderr)

    def test_protocol_cli_envelopes_and_exit_codes(self):
        # ADR 0003: prepare/verify answer on stdout with exit zero.
        result = self.protocol("verify", "--request", "{}")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["error"]["code"], "HARNESS_RUNTIME_INVALID")
        # run keeps the helper's stdout channel as the caller's result.
        result = self.protocol(
            "run", "--binding", str(ROOT / "no-such-binding.json"), "--", "helper.py"
        )
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertEqual(result.stdout, "")
        self.assertIn("error", json.loads(result.stderr))

    @unittest.skipUnless(os.name == "posix", "POSIX venv layout fixture")
    def test_relocated_build_falls_back_to_symlinked_seeding(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            request = dict(
                protocol=1,
                spec=SPEC,
                bundleRoot=str(ROOT),
                python=sys.executable,
                deploymentRoot=str(root / "runtimes"),
                externalVenv=None,
                offline=True,
                wheelCache=str(root / "wheels"),
            )
            original = rt.run_process

            def broken_copies(python, args, *positional, **keywords):
                output = original(python, args, *positional, **keywords)
                if "venv" in args and "--copies" in args:
                    # Simulate a relocated build: the copied interpreter cannot run.
                    rt.venv_python(args[-1]).write_text(
                        "broken copied interpreter", encoding="utf-8"
                    )
                return output

            with patch.object(rt, "run_process", side_effect=broken_copies):
                prepared = rt.prepare(request)
            self.assertEqual(rt.verify(SPEC, prepared, ""), prepared)
            marker = json.loads((Path(prepared["root"]) / ".omh-runtime.json").read_bytes())
            self.assertEqual(marker["seed"], "--symlinks")
            self.assertTrue(Path(prepared["python"]).is_symlink())

    def test_failed_process_keeps_stderr_and_stdout_tails(self):
        with self.assertRaises(rt.RuntimeFailure) as caught:
            rt.run_process(
                sys.executable,
                ["-c", 'import sys; sys.stderr.write("pip exploded\\n"); raise SystemExit(3)'],
            )
        self.assertIn("stderr:", str(caught.exception))
        self.assertIn("pip exploded", str(caught.exception))
        with self.assertRaises(rt.RuntimeFailure) as caught:
            rt.run_process(
                sys.executable,
                ["-c", 'import sys; sys.stdout.write("ensurepip missing\\n"); raise SystemExit(1)'],
            )
        self.assertIn("stdout:", str(caught.exception))
        self.assertIn("ensurepip missing", str(caught.exception))

    def test_lock_grammar_and_platform_paths(self):
        spec = {**SPEC, "requirementsLock": "requirements.lock"}
        valid = "FakeDep==1.0 --hash=sha256:" + "a" * 64 + "\n"
        self.assertEqual(rt.requirements(spec, locked=valid)[1], {"FakeDep": "1.0"})
        for text in (
            "FakeDep>=1\n",
            "--index-url example\n",
            "FakeDep==1\n",
            "thing @ https://example.test/x.whl\n",
        ):
            with self.assertRaises(rt.RuntimeFailure):
                rt.requirements(spec, locked=text)
        self.assertEqual(
            rt.venv_python(Path("C:/Python env"), True), Path("C:/Python env/Scripts/python.exe")
        )
        lock = Path("C:/空 间/lock")
        args = rt.pip_arguments(lock, Path("C:/wheel cache"), True)
        self.assertEqual(args[-1], str(lock))
        self.assertIn("--require-hashes", args)
        self.assertIn("--no-index", args)

    def test_invalid_version_and_imports_never_create_venv(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            request = dict(
                protocol=1,
                spec={**SPEC, "minimumPython": [3, sys.version_info.minor + 1]},
                bundleRoot=str(ROOT),
                python=sys.executable,
                deploymentRoot=str(root / "runtimes"),
                externalVenv=None,
                offline=True,
                wheelCache=str(root / "wheels"),
            )
            with self.assertRaises(rt.RuntimeFailure):
                rt.prepare(request)
            self.assertFalse((root / "runtimes").exists())

    def test_owned_partial_preparation_resumes_without_deleting_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            request = dict(
                protocol=1,
                spec=SPEC,
                bundleRoot=str(ROOT),
                python=sys.executable,
                deploymentRoot=str(root / "runtimes"),
                externalVenv=None,
                offline=True,
                wheelCache=str(root / "wheels"),
            )
            old = rt.prepare(request)
            changed = {**request, "spec": {**SPEC, "imports": ["json"]}}
            original = rt.run_process

            def fail_venv(python, args, *positional, **keywords):
                if args[:4] == ["-I", "-B", "-m", "venv"]:
                    rt.fail("injected interrupted preparation")
                return original(python, args, *positional, **keywords)

            with patch.object(rt, "run_process", side_effect=fail_venv):
                with self.assertRaises(rt.RuntimeFailure):
                    rt.prepare(changed)
            partial = next(
                p.parent
                for p in (root / "runtimes/workflow").glob("*/.omh-runtime.json")
                if p.parent != Path(old["root"])
            )
            custom = partial / "custom.txt"
            custom.write_text("keep", encoding="utf-8")
            recovered = rt.prepare(changed)
            self.assertEqual(Path(recovered["root"]), partial)
            self.assertEqual(custom.read_text(encoding="utf-8"), "keep")
            rt.verify(SPEC, old, "")

    @unittest.skipUnless(os.name == "posix", "POSIX preparation link fixtures")
    def test_partial_preparation_never_writes_through_user_links(self):
        for kind in (
            "config_symlink",
            "config_hardlink",
            "activation_symlink",
            "library_symlink",
            "wheel_data_symlink",
        ):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as folder:
                root = Path(folder).resolve()
                request = dict(
                    protocol=1,
                    spec=SPEC,
                    bundleRoot=str(ROOT),
                    python=sys.executable,
                    deploymentRoot=str(root / "runtimes"),
                    externalVenv=None,
                    offline=True,
                    wheelCache=str(root / "wheels"),
                )
                if kind == "wheel_data_symlink":
                    bundle = root / "bundle"
                    bundle.mkdir()
                    (bundle / "requirements.lock").write_text(
                        "FakeDep==1.0 --hash=sha256:" + "a" * 64 + "\n", encoding="utf-8"
                    )
                    request.update(
                        bundleRoot=str(bundle),
                        spec={**SPEC, "requirementsLock": "requirements.lock"},
                    )
                original = rt.run_process

                def fail_venv(python, args, *positional, original=original, **keywords):
                    if args[:4] == ["-I", "-B", "-m", "venv"]:
                        rt.fail("injected interruption")
                    return original(python, args, *positional, **keywords)

                with patch.object(rt, "run_process", side_effect=fail_venv):
                    with self.assertRaises(rt.RuntimeFailure):
                        rt.prepare(request)
                partial = next((root / "runtimes/workflow").glob("*/.omh-runtime.json")).parent
                outside = root / "user data"
                outside.write_text("keep user contents", encoding="utf-8")
                if kind == "config_symlink":
                    (partial / "pyvenv.cfg").symlink_to(outside)
                elif kind == "config_hardlink":
                    os.link(outside, partial / "pyvenv.cfg")
                elif kind == "activation_symlink":
                    (partial / "bin").mkdir()
                    (partial / "bin/activate").symlink_to(outside)
                else:
                    directory = root / "user modules"
                    directory.mkdir()
                    (partial / ("share" if kind == "wheel_data_symlink" else "lib")).symlink_to(
                        directory, target_is_directory=True
                    )
                with self.assertRaises(rt.RuntimeFailure):
                    rt.prepare(request)
                self.assertEqual(outside.read_text(encoding="utf-8"), "keep user contents")

    @unittest.skipUnless(os.name == "posix", "POSIX ordinary venv alias fixture")
    def test_partial_preparation_accepts_ordinary_venv_aliases(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            request = dict(
                protocol=1,
                spec=SPEC,
                bundleRoot=str(ROOT),
                python=sys.executable,
                deploymentRoot=str(root / "runtimes"),
                externalVenv=None,
                offline=True,
                wheelCache=str(root / "wheels"),
            )
            original = rt.run_process

            def fail_venv(python, args, *positional, **keywords):
                if args[:4] == ["-I", "-B", "-m", "venv"]:
                    rt.fail("injected interruption")
                return original(python, args, *positional, **keywords)

            with patch.object(rt, "run_process", side_effect=fail_venv):
                with self.assertRaises(rt.RuntimeFailure):
                    rt.prepare(request)
            partial = next((root / "runtimes/workflow").glob("*/.omh-runtime.json")).parent
            (partial / "bin").mkdir()
            (partial / "bin/python").symlink_to(Path(sys.executable).resolve())
            (partial / "lib").mkdir()
            (partial / "lib64").symlink_to(partial / "lib", target_is_directory=True)
            user_file = root / "user file"
            user_file.write_text("keep", encoding="utf-8")
            (partial / "my note").symlink_to(user_file)
            executable = Path(sys.executable).resolve()
            before = hashlib.sha256(executable.read_bytes()).hexdigest()
            prepared = rt.prepare(request)
            # ADR 0010: the seeding strategy decides the executable's shape.
            marker = json.loads((Path(prepared["root"]) / ".omh-runtime.json").read_bytes())
            if marker["seed"] == "--copies":
                self.assertFalse(Path(prepared["python"]).is_symlink())
            else:
                self.assertTrue(Path(prepared["python"]).is_symlink())
                self.assertEqual(Path(prepared["python"]).resolve(), executable)
            self.assertEqual(hashlib.sha256(executable.read_bytes()).hexdigest(), before)
            self.assertEqual(user_file.read_text(encoding="utf-8"), "keep")
            self.assertTrue((partial / "my note").is_symlink())

    def test_valid_runtime_does_not_depend_on_marker_format_or_identity(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            request = dict(
                protocol=1,
                spec=SPEC,
                bundleRoot=str(ROOT),
                python=sys.executable,
                deploymentRoot=str(root / "runtimes"),
                externalVenv=None,
                offline=True,
                wheelCache=str(root / "wheels"),
            )
            prepared = rt.prepare(request)
            Path(prepared["root"], ".omh-runtime.json").unlink()
            Path(prepared["root"], "unrelated-marker.json").write_text(
                "irrelevant marker", encoding="utf-8"
            )
            legacy = {k: v for k, v in prepared.items() if k != "deploymentRoot"}
            legacy["identity"] = "a historical identity"
            self.assertEqual(rt.verify(SPEC, legacy, ""), legacy)
            self.assertEqual(rt.prepare(request), prepared)
            self.assertFalse(Path(prepared["root"], ".omh-runtime.json").exists())

    def test_unknown_incompatible_directory_is_not_rebuilt(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            request = dict(
                protocol=1,
                spec=SPEC,
                bundleRoot=str(ROOT),
                python=sys.executable,
                deploymentRoot=str(root / "runtimes"),
                externalVenv=None,
                offline=True,
                wheelCache=str(root / "wheels"),
            )
            original = rt.run_process

            def fail_venv(python, args, *positional, **keywords):
                if args[:4] == ["-I", "-B", "-m", "venv"]:
                    rt.fail("injected interruption")
                return original(python, args, *positional, **keywords)

            with patch.object(rt, "run_process", side_effect=fail_venv):
                with self.assertRaises(rt.RuntimeFailure):
                    rt.prepare(request)
            marker = next((root / "runtimes/workflow").glob("*/.omh-runtime.json"))
            marker.unlink()
            custom = marker.parent / "user.txt"
            custom.write_text("do not replace", encoding="utf-8")
            with self.assertRaises(rt.RuntimeFailure):
                rt.prepare(request)
            self.assertEqual(custom.read_text(encoding="utf-8"), "do not replace")
            self.assertFalse(rt.venv_python(marker.parent).exists())

    def test_explicit_runtime_deployment_can_live_under_the_source_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            source = root / "source"
            source.mkdir()
            request = dict(
                protocol=1,
                spec=SPEC,
                bundleRoot=str(source),
                python=sys.executable,
                deploymentRoot=str(source / ".runtime-envs"),
                externalVenv=None,
                offline=True,
                wheelCache=str(root / "wheels"),
            )
            prepared = rt.prepare(request)
            self.assertTrue(Path(prepared["root"]).is_relative_to(source / ".runtime-envs"))
            rt.verify(SPEC, prepared, "")

    @unittest.skipUnless(os.name == "posix", "POSIX external venv alias fixture")
    def test_external_venv_alias_is_resolved_and_never_modified(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            request = dict(
                protocol=1,
                spec=SPEC,
                bundleRoot=str(ROOT),
                python=sys.executable,
                deploymentRoot=str(root / "runtimes"),
                externalVenv=None,
                offline=True,
                wheelCache=str(root / "wheels"),
            )
            prepared = rt.prepare(request)
            before = environment_snapshot(Path(prepared["root"]))
            alias = root / "external alias"
            alias.symlink_to(prepared["root"], target_is_directory=True)
            reused = rt.prepare({**request, "externalVenv": str(alias)})
            self.assertTrue(reused["external"])
            self.assertEqual(reused["root"], prepared["root"])
            self.assertEqual(environment_snapshot(Path(prepared["root"])), before)

    def test_external_dependency_mismatch_never_runs_pip(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            request = dict(
                protocol=1,
                spec=SPEC,
                bundleRoot=str(ROOT),
                python=sys.executable,
                deploymentRoot=str(root / "runtimes"),
                externalVenv=None,
                offline=True,
                wheelCache=str(root / "wheels"),
            )
            prepared = rt.prepare(request)
            before = environment_snapshot(Path(prepared["root"]))
            request.update(
                externalVenv=prepared["root"], spec={**SPEC, "imports": ["OMH_NONEXISTENT_MODULE"]}
            )
            with self.assertRaises(rt.RuntimeFailure):
                rt.prepare(request)
            self.assertEqual(environment_snapshot(Path(prepared["root"])), before)

    def test_offline_hash_locked_wheel_and_missing_dependency_diagnosis(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            source = root / "bundle"
            source.mkdir()
            wheels = root / "wheels"
            wheels.mkdir()
            wheel = wheels / "omh_test_dep-1.0-py3-none-any.whl"
            with zipfile.ZipFile(wheel, "w") as archive:
                archive.writestr("omh_test_dep.py", "VALUE = 42\n")
                archive.writestr(
                    "omh_test_dep-1.0.dist-info/METADATA",
                    "Metadata-Version: 2.1\nName: omh-test-dep\nVersion: 1.0\n",
                )
                archive.writestr(
                    "omh_test_dep-1.0.dist-info/WHEEL",
                    "Wheel-Version: 1.0\nGenerator: OMH-test\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
                )
                archive.writestr("omh_test_dep-1.0.dist-info/RECORD", "")
            lock = (
                "omh-test-dep==1.0 --hash=sha256:"
                + hashlib.sha256(wheel.read_bytes()).hexdigest()
                + "\n"
            )
            (source / "requirements.lock").write_text(lock, encoding="utf-8")
            spec = {**SPEC, "requirementsLock": "requirements.lock", "imports": ["omh_test_dep"]}
            request = dict(
                protocol=1,
                spec=spec,
                bundleRoot=str(source),
                python=sys.executable,
                deploymentRoot=str(root / "runtimes"),
                externalVenv=None,
                offline=True,
                wheelCache=str(wheels),
            )
            config = root / "hostile-pip.ini"
            escaped = root / "unowned target"
            config.write_text("[global]\ntarget = " + str(escaped) + "\n", encoding="utf-8")
            with patch.dict(os.environ, {"PIP_CONFIG_FILE": str(config)}):
                prepared = rt.prepare(request)
            self.assertFalse(escaped.exists())
            rt.verify(spec, prepared, lock)
            (source / "requirements.lock").write_text(
                lock.replace(hashlib.sha256(wheel.read_bytes()).hexdigest(), "0" * 64),
                encoding="utf-8",
            )
            with self.assertRaises(rt.RuntimeFailure) as caught:
                rt.prepare(request)
            self.assertEqual(caught.exception.code, "HARNESS_RUNTIME_OFFLINE_MISSING")
            rt.verify(spec, prepared, lock)
            bad_external = {
                **request,
                "externalVenv": prepared["root"],
                "spec": {**spec, "imports": ["OMH_NONEXISTENT_MODULE"]},
            }
            snapshot = environment_snapshot(Path(prepared["root"]))
            with self.assertRaises(rt.RuntimeFailure):
                rt.prepare(bad_external)
            self.assertEqual(environment_snapshot(Path(prepared["root"])), snapshot)

    @unittest.skipUnless(os.name == "nt", "Windows native junction fixture")
    def test_junction_is_rejected_on_python_311(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            (root / "actual").mkdir()
            subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(root / "junction"), str(root / "actual")],
                check=True,
                capture_output=True,
            )
            self.addCleanup(
                lambda: (root / "junction").rmdir() if (root / "junction").exists() else None
            )
            with self.assertRaises(rt.RuntimeFailure):
                rt.safe_path(root / "junction/file")


if __name__ == "__main__":
    unittest.main()
