"""Saved installation options must survive refresh and managed update."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import standalone_fixture as fixture
else:
    import standalone_fixture as fixture
from omh import install_options


class InstallOptionsTests(fixture.StandaloneFixture):
    def read_config(self):
        return json.loads((self.home / install_options.FILE).read_bytes())

    def command(self, verb, *args):
        code, out, err = self.run_cli(verb, "--skills-root", str(self.skills), "--json", *args)
        return code, json.loads(out or err)

    def test_refresh_remembers_options_and_preserves_external_environment(self):
        deployment = self.root / "custom runtime"
        bin_dir = self.root / "custom bin"
        external = str(self.prepared["root"])
        before = fixture.environment_snapshot(Path(external))
        code, result = self.command("install", "--python", sys.executable, "--offline",
                                    "--external-venv", external, "--deployment-root", str(deployment),
                                    "--bin-dir", str(bin_dir))
        self.assertEqual(code, 0, result)
        expected = dict(schemaVersion=1, python=sys.executable, deploymentRoot=str(deployment),
                        externalVenv=external, offline=True)
        self.assertEqual(self.read_config(), expected)
        with patch.dict(os.environ, {"OMH_PYTHON": str(self.root / "missing interpreter")}):
            code, value = self.command("refresh")
            self.assertEqual(code, 1, value)
        self.assertEqual(self.read_config(), expected)
        with patch.dict(os.environ):
            os.environ.pop("OMH_PYTHON", None)
            code, value = self.command("refresh")
            self.assertEqual(code, 0, value)
        self.assertEqual(self.read_config(), expected)
        self.assertEqual(Path(value["launcher"]["path"]).parent, bin_dir)
        self.assertEqual(value["runtimes"]["workflow"]["root"], external)
        self.assertEqual(fixture.environment_snapshot(Path(external)), before)
        self.assertEqual(self.call_overview()[1]["installConfig"], expected)
        code, value = self.command("refresh", "--managed-venv", "--online")
        self.assertEqual(code, 0, value)
        self.assertIsNone(self.read_config()["externalVenv"])
        self.assertFalse(self.read_config()["offline"])
        self.assertTrue(Path(value["runtimes"]["workflow"]["root"]).is_relative_to(deployment))
        self.assertEqual(fixture.environment_snapshot(Path(external)), before)

    def test_migrate_legacy_choices_without_replacing_external_venv(self):
        self.install()
        (self.home / install_options.FILE).unlink()
        with patch.dict(os.environ):
            os.environ.pop("OMH_PYTHON", None)
            code, value = self.command("refresh")
        self.assertEqual(code, 0, value)
        self.assertEqual(self.read_config()["externalVenv"], self.prepared["root"])
        self.assertFalse(self.read_config()["offline"])
        self.assertEqual(value["runtimes"]["workflow"]["root"], self.prepared["root"])

    def test_missing_external_venv_is_not_replaced_or_saved(self):
        self.install()
        config = self.read_config()
        config["externalVenv"] = str(self.root / "missing")
        install_options.save(self.home, config)
        binding = self.skills.parent / ".omh-runtime/workflow.json"
        before = binding.read_bytes()
        code, value = self.command("refresh")
        self.assertEqual(code, 1, value)
        self.assertEqual(self.read_config(), config)
        self.assertEqual(binding.read_bytes(), before)

    def test_managed_update_preserves_configuration(self):
        if os.name == "nt":
            program = shutil.which("powershell")
            argv = [program, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                    str(fixture.ROOT / "install.ps1")]
        else:
            argv = ["/bin/sh", str(fixture.ROOT / "install.sh")]
        work, home, user_home, git, pinned, installer, env = self.bootstrap_installer_fixture(argv)
        result = installer(OMH_HARNESS="codex,claude")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        repo = home / "repo"
        external = self.prepared["root"]
        deployment = self.root / "managed runtime"
        # No environment override: use the interpreter saved in the manager home.
        env.pop("OMH_PYTHON")
        if os.name == "nt":
            env["PSModuleAnalysisCachePath"] = str(self.root / "ps-module-cache")
        def cli(*args):
            return subprocess.run([sys.executable, "-B", "-m", "omh", *args, "--home", str(home)],
                                  cwd=repo, env=env, capture_output=True, text=True,
                                  encoding="utf-8", timeout=300)
        refreshed = cli("refresh", "codex", "--external-venv", external,
                        "--deployment-root", str(deployment), "--offline")
        self.assertEqual(refreshed.returncode, 0, refreshed.stdout + refreshed.stderr)
        config = (home / install_options.FILE).read_bytes()
        skill = work / "plugins/workflow/skills/example/SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8") + "Updated\n", encoding="utf-8")
        git("add", "-A")
        git("commit", "-m", "advance")
        git("push", "--quiet", env["OMH_REPO"], "HEAD:refs/heads/main")
        result = cli("update", "--dev")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual((home / install_options.FILE).read_bytes(), config)
        # A pinned source without the configuration reader must not switch HEAD.
        current = git("rev-parse", "HEAD").stdout.strip()
        dirty = subprocess.check_output(["git", "-C", str(repo), "status", "--porcelain",
                                         "--untracked-files=all", "--ignored"], encoding="utf-8", timeout=30)
        self.assertEqual(dirty, "")
        git("rm", "omh/install_options.py")
        git("commit", "-m", "unsupported older source fixture")
        git("tag", "v0.0.9")
        git("push", "--quiet", env["OMH_REPO"], "refs/tags/v0.0.9")
        env["OMH_REF_URL"] = str(pinned("v0.0.9"))
        rejected = cli("update", "--to", "v0.0.9")
        self.assertNotEqual(rejected.returncode, 0, rejected.stdout + rejected.stderr)
        self.assertIn("cannot preserve saved installation configuration", rejected.stderr)
        actual = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"],
                                         encoding="utf-8", timeout=30).strip()
        self.assertEqual(actual, current)
        self.assertEqual((home / install_options.FILE).read_bytes(), config)
        for name in (".codex", ".claude"):
            binding = json.loads((user_home / name / ".omh-runtime/workflow.json").read_bytes())
            self.assertEqual(binding["prepared"]["root"], external)
            self.assertTrue(binding["prepared"]["external"])
            self.assertIn("Updated", (user_home / name / "skills/example/SKILL.md").read_text(encoding="utf-8"))

    def test_malformed_configuration_does_not_reset_choices(self):
        self.install()
        config = self.home / install_options.FILE
        config.write_bytes(b"{bad")
        code, value = self.command("refresh")
        self.assertEqual(code, 1, value)
        self.assertEqual(value["error"]["code"], "OMH_RECEIPT_INVALID")
        self.assertEqual(config.read_bytes(), b"{bad")

    def test_failed_projection_keeps_previous_installation_options(self):
        self.install()
        previous = self.read_config()
        rules = self.skills.parent / "AGENTS.md"
        original = rules.read_bytes()
        runtime = self.home / "runtime-state.json"
        binding = self.skills.parent / ".omh-runtime/workflow.json"
        previous_runtime = runtime.read_bytes()
        previous_binding = binding.read_bytes()
        rules.write_text("user-owned edit", encoding="utf-8")
        code, value = self.command("refresh", "--managed-venv", "--online",
                                    "--deployment-root", str(self.root / "different"))
        self.assertEqual(code, 1, value)
        self.assertEqual(value["error"]["code"], "HARNESS_CONFLICT")
        self.assertEqual(self.read_config(), previous)
        self.assertEqual(rules.read_text(encoding="utf-8"), "user-owned edit")
        self.assertEqual(runtime.read_bytes(), previous_runtime)
        self.assertEqual(binding.read_bytes(), previous_binding)
        rules.write_bytes(original)
        code, proposed = self.command("plan", "--operation", "refresh")
        self.assertEqual(code, 0, proposed)
        self.assertEqual(proposed["changes"], [])
        code, result = self.command("refresh")
        self.assertEqual(code, 0, result)
        self.assertEqual(result["changed"], 0)