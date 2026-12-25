"""Cross-version installer handoff and managed update --force."""

import os
import shutil
import subprocess
import sys
import unittest

if __package__:
    from . import standalone_fixture as fixture
else:
    import standalone_fixture as fixture

ROOT = fixture.ROOT


class BootstrapHandoffTests(fixture.StandaloneFixture):
    def windows_installer(self):
        program = shutil.which("powershell") or shutil.which("pwsh")
        if program is None:
            self.skipTest("Windows bootstrap requires powershell or pwsh")
        return [
            program,
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(ROOT / "install.ps1"),
        ]

    def exercise_cross_version_handoff(self, argv):
        work, home, user_home, git, pinned, installer, env = self.bootstrap_installer_fixture(argv)
        result = installer()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for path in work.rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            if "resolve_harness_id" in text:
                path.write_text(
                    text.replace("resolve_harness_id", "resolve_destination_harness"),
                    encoding="utf-8",
                )
        skill = work / "plugins/workflow/skills/example/SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8") + "Handoff upgrade\n", encoding="utf-8")
        git("add", "-A")
        git("commit", "-q", "-m", "rename harness resolver")
        git("tag", "v0.2.0")
        git("push", "--quiet", env["OMH_REPO"], "refs/tags/v0.2.0")
        self.assertNotIn(
            "resolve_harness_id",
            (work / "omh/parameters.py").read_text(encoding="utf-8"),
        )
        result = installer(OMH_VERSION="v0.2.0", OMH_REF_URL=str(pinned("v0.2.0")))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(
            "Handoff upgrade",
            (user_home / ".codex/skills/example/SKILL.md").read_text(encoding="utf-8"),
        )

    def exercise_update_force(self, argv):
        work, home, user_home, git, pinned, installer, env = self.bootstrap_installer_fixture(argv)
        result = installer()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        projected = user_home / ".codex/skills/example/SKILL.md"
        projected.write_text("local drift\n", encoding="utf-8")
        skill = work / "plugins/workflow/skills/example/SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8") + "Forced update\n", encoding="utf-8")
        git("add", "-A")
        git("commit", "-q", "-m", "force update")
        git("tag", "v0.2.0")
        git("push", "--quiet", env["OMH_REPO"], "refs/tags/v0.2.0")
        unrelated = user_home / ".codex/skills/manual-local-copy/SKILL.md"
        unrelated.parent.mkdir(parents=True)
        unrelated.write_text("keep me\n", encoding="utf-8")
        update_env = {**env, "OMH_REF_URL": str(pinned("v0.2.0"))}
        refused = subprocess.run(
            [sys.executable, "-B", "-m", "omh", "update", "--to", "v0.2.0", "--home", str(home)],
            cwd=home / "repo",
            env=update_env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=300,
        )
        self.assertNotEqual(refused.returncode, 0, refused.stdout + refused.stderr)
        self.assertEqual(projected.read_text(encoding="utf-8"), "local drift\n")
        forced = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "omh",
                "update",
                "--to",
                "v0.2.0",
                "--force",
                "--home",
                str(home),
            ],
            cwd=home / "repo",
            env=update_env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=300,
        )
        self.assertEqual(forced.returncode, 0, forced.stdout + forced.stderr)
        self.assertIn("Forced update", projected.read_text(encoding="utf-8"))
        self.assertEqual(unrelated.read_text(encoding="utf-8"), "keep me\n")

    def exercise_missing_bootstrap(self, argv, force_flag, dev_flag):
        work, home, user_home, git, pinned, installer, env = self.bootstrap_installer_fixture(argv)
        result = installer()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        (work / "omh/bootstrap.py").unlink()
        git("add", "-A")
        git("commit", "-q", "-m", "source without bootstrap endpoint")
        git("tag", "v0.0.1")
        git("push", "--quiet", env["OMH_REPO"], "refs/tags/v0.0.1", "HEAD:refs/heads/main")
        commit = (pinned("v0.1.0")).read_text(encoding="utf-8").strip()
        ref = str(pinned("v0.0.1"))
        before = fixture.installed_targets_snapshot(user_home)
        manager_files = ("targets.json", "shim.json", "install-config.json", "runtime-state.json")
        manager_before = {name: (home / name).read_bytes() for name in manager_files}
        update_env = {**env, "OMH_REF_URL": ref, "OMH_VERSION": "v0.0.1"}
        for flags in ([], [force_flag]):
            with self.subTest(flags=flags):
                result = subprocess.run(
                    [*argv, *flags], env=update_env, capture_output=True,
                    text=True, encoding="utf-8", timeout=300,
                )
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("selected source lacks omh/bootstrap.py", result.stderr)
                self.assertEqual(
                    subprocess.check_output(
                        ["git", "-C", str(home / "repo"), "rev-parse", "HEAD"],
                        text=True, encoding="utf-8",
                    ).strip(), commit,
                )
                self.assertEqual(before, fixture.installed_targets_snapshot(user_home))
                self.assertEqual(manager_before, {name: (home / name).read_bytes() for name in manager_files})
                # Fresh stable installation must not publish an incomplete source.
                fresh = self.root / "fresh manager"
                result = subprocess.run(
                    [*argv, *flags], env={**update_env, "OMH_HOME": str(fresh)},
                    capture_output=True, text=True, encoding="utf-8", timeout=300,
                )
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("selected source lacks omh/bootstrap.py", result.stderr)
                self.assertFalse((fresh / "repo").exists())
                self.assertFalse(list(fresh.glob(".repo.clone.*")))
                self.assertEqual(before, fixture.installed_targets_snapshot(user_home))
                # Development acquisition observes the same required entrypoint.
                dev_env = {**env, "OMH_HOME": str(fresh)}
                for key in ("OMH_VERSION", "OMH_REF_URL"):
                    dev_env.pop(key)
                result = subprocess.run(
                    [*argv, dev_flag, *flags], env=dev_env, capture_output=True,
                    text=True, encoding="utf-8", timeout=300,
                )
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("selected source lacks omh/bootstrap.py", result.stderr)
                self.assertFalse((fresh / "repo").exists())
                self.assertFalse(list(fresh.glob(".repo.clone.*")))
                self.assertEqual(before, fixture.installed_targets_snapshot(user_home))

    @unittest.skipIf(os.name == "nt", "POSIX bootstrap script")
    def test_missing_bootstrap_sh(self):
        self.exercise_missing_bootstrap(["/bin/sh", str(ROOT / "install.sh")], "--force", "--dev")

    def test_missing_bootstrap_ps1(self):
        self.exercise_missing_bootstrap(self.windows_installer(), "-Force", "-Dev")

    @unittest.skipIf(os.name == "nt", "POSIX bootstrap script")
    def test_cross_version_handoff_sh(self):
        self.exercise_cross_version_handoff(["/bin/sh", str(ROOT / "install.sh")])

    def test_cross_version_handoff_ps1(self):
        self.exercise_cross_version_handoff(self.windows_installer())

    @unittest.skipIf(os.name == "nt", "POSIX bootstrap script")
    def test_installer_force_overwrites_drift_sh(self):
        self.exercise_update_force(["/bin/sh", str(ROOT / "install.sh")])

    def test_installer_force_overwrites_drift_ps1(self):
        self.exercise_update_force(self.windows_installer())


if __name__ == "__main__":
    unittest.main()
