import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

if __package__:
    from . import standalone_fixture as fixture
else:
    import standalone_fixture as fixture
ROOT = fixture.ROOT
environment_snapshot = fixture.environment_snapshot
installed_targets_snapshot = fixture.installed_targets_snapshot


class InstallerTests(fixture.StandaloneFixture):
    def exercise_bootstrap_installer(self, argv):
        work, home, user_home, git, pinned, installer, env = self.bootstrap_installer_fixture(argv)
        bare = Path(env["OMH_REPO"])
        result = installer(OMH_HARNESS="codex,claude-code,claude,pi-agent,pi,antigravity,opencode")
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, output)
        for omh_id in ("claude", "pi"):
            self.assertEqual(output.count(f"install target: {omh_id} at "), 1, output)
        index = json.loads((home / "targets.json").read_bytes())
        self.assertEqual(
            {item["harness"] for item in index.values()}, {"codex", "claude", "pi", "antigravity", "opencode"}
        )
        self.assertTrue((home / "repo/.git").is_dir())
        skill_file = user_home / ".codex/skills/example/SKILL.md"
        self.assertTrue(skill_file.is_file())
        shim = user_home / ".local/bin" / ("omh.cmd" if os.name == "nt" else "omh")
        self.assertTrue(shim.is_file())
        if os.name == "nt":
            self.assertTrue((shim.parent / "omh-launcher.ps1").is_file())
        record = json.loads((home / "shim.json").read_bytes())
        self.assertEqual(Path(record["path"]), shim)
        # A wrong pin fails closed before anything moves.
        wrong = self.root / "wrong.ref"
        wrong.write_text("0" * 40 + "\n", encoding="utf-8")
        rejected = installer(OMH_REF_URL=str(wrong))
        self.assertNotEqual(rejected.returncode, 0, rejected.stdout + rejected.stderr)
        self.assertTrue((home / "repo/.git").is_dir())
        # v0.2.0 upgrades the clone in place and refreshes the target.
        skill = work / "plugins/workflow/skills/example/SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8") + "Upgraded\n", encoding="utf-8")
        git("add", "-A")
        git("commit", "-q", "-m", "two")
        git("tag", "-am", "annotated fixture", "v0.2.0")
        subprocess.run(
            ["git", "-C", str(work), "push", "--quiet", str(bare), "refs/tags/v0.2.0"],
            check=True,
            capture_output=True,
            timeout=60,
        )
        result = installer(OMH_VERSION="v0.2.0", OMH_REF_URL=str(pinned("v0.2.0")))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Upgraded", skill_file.read_text(encoding="utf-8"))
        if os.name == "nt":
            # Start outside the checkout, with no Python lookup in PATH.
            shim_env = dict(env, PATH=str(shim.parent))
            result = subprocess.run(
                [str(shim), "status", "--home", str(home), "--json"],
                cwd=self.root, env=shim_env, capture_output=True, text=True,
                timeout=60, encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            state = json.loads(result.stdout)
            self.assertEqual(Path(state["launcher"]["source"]), home / "repo")
            self.assertEqual(Path(state["launcher"]["python"]), Path(sys.executable))
            self.assertEqual(Path(state["source"]["path"]), home / "repo")
            # Git may be unavailable in the deliberately reduced PATH.
            actual = subprocess.run(
                ["git", "-C", str(home / "repo"), "rev-parse", "HEAD"],
                check=True, capture_output=True, text=True, encoding="utf-8",
                timeout=60,
            )
            self.assertEqual(actual.stdout.strip(),
                             pinned("v0.2.0").read_text(encoding="utf-8").strip())
        for folder in (".claude", ".pi/agent", ".gemini/config", ".config/opencode"):
            installed = user_home / folder / "skills/example/SKILL.md"
            self.assertIn("Upgraded", installed.read_text(encoding="utf-8"))

    @unittest.skipIf(os.name == "nt", "POSIX bootstrap script")
    def test_bootstrap_and_upgrade_flow_through_install_sh(self):
        self.exercise_bootstrap_installer(["/bin/sh", str(ROOT / "install.sh")])

    @unittest.skipIf(os.name == "nt", "POSIX bootstrap script")
    def test_bootstrap_can_opt_in_to_one_shell_for_multiple_targets(self):
        argv = ["/bin/sh", str(ROOT / "install.sh"), "--add-to-path", "zsh"]
        _, _, user, _, _, installer, _ = self.bootstrap_installer_fixture(argv)
        user.mkdir(mode=0o700, exist_ok=True)
        result = installer(OMH_HARNESS="codex,claude-code")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stderr.count("For this shell:"), 1)
        self.assertNotIn("To persist,", result.stderr)
        self.assertEqual((user / ".zshrc").read_text(encoding="utf-8").count("export PATH="), 1)
        self.assertFalse((user / ".bashrc").exists())

    def test_bootstrap_and_upgrade_flow_through_install_ps1(self):
        program = shutil.which("powershell") or shutil.which("pwsh")
        if program is None:
            self.skipTest("Windows bootstrap requires powershell or pwsh")
        self.exercise_bootstrap_installer(
            [
                program,
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(ROOT / "install.ps1"),
            ]
        )

    def exercise_installer_indexed_targets(self, argv):
        work, home, user_home, git, pinned, installer, env = self.bootstrap_installer_fixture(argv)
        # Seed a managed clone without bootstrapping an unwanted default target.
        repo = home / "repo"
        subprocess.run(
            ["git", "clone", "--quiet", "--branch", "v0.1.0", env["OMH_REPO"], str(repo)],
            check=True,
            capture_output=True,
            timeout=60,
        )
        targets = [
            ("codex", self.root / "custom codex 一/skills"),
            ("codex", self.root / "custom codex 二/skills"),
            ("claude-code", self.root / "custom claude 三/skills"),
        ]
        for harness, skills in targets:
            result = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-m",
                    "omh",
                    "install",
                    "--home",
                    str(home),
                    "--harness",
                    harness,
                    "--skills-root",
                    str(skills),
                    "--python",
                    sys.executable,
                    "--external-venv",
                    self.prepared["root"],
                    "--offline",
                ],
                cwd=repo,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        index_before = json.loads((home / "targets.json").read_bytes())
        skill = work / "plugins/workflow/skills/example/SKILL.md"
        skill.write_text(
            skill.read_text(encoding="utf-8") + "Upgraded all custom targets\n", encoding="utf-8"
        )
        git("add", "-A")
        git("commit", "-q", "-m", "two")
        git("tag", "v0.2.0")
        git("push", "--quiet", env["OMH_REPO"], "refs/tags/v0.2.0")
        # OMH_HARNESS is bootstrap-only and must not add targets on upgrade.
        result = installer(
            OMH_VERSION="v0.2.0", OMH_REF_URL=str(pinned("v0.2.0")), OMH_HARNESS="grok"
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for harness, skills in targets:
            with self.subTest(harness=harness, skills=str(skills)):
                self.assertIn(
                    "Upgraded all custom targets",
                    (skills / "example/SKILL.md").read_text(encoding="utf-8"),
                )
        self.assertEqual(json.loads((home / "targets.json").read_bytes()), index_before)
        for default in (".codex", ".claude", ".grok"):
            self.assertFalse((user_home / default / "skills").exists(), default)

    def exercise_installer_dirty_checkout(self, argv):
        work, home, user_home, git, pinned, installer, env = self.bootstrap_installer_fixture(argv)
        result = installer()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        repo = home / "repo"
        tracked = repo / "plugins/workflow/skills/example/SKILL.md"
        original = tracked.read_bytes()

        def repo_git(*args):
            return subprocess.run(
                ["git", "-C", str(repo), *args], check=True, capture_output=True, timeout=60
            ).stdout

        for kind in ("tracked", "staged", "untracked", "ignored"):
            with self.subTest(kind=kind):
                changed = (
                    tracked
                    if kind in ("tracked", "staged")
                    else tracked.parent
                    / (".local-note" if kind == "ignored" else "local notes 空间.txt")
                )
                changed.write_bytes(
                    original + f"Local {kind} content must not be distributed\n".encode()
                )
                if kind == "staged":
                    repo_git("add", "--", str(changed))
                if kind == "ignored":
                    repo_git("check-ignore", "--", str(changed))
                # Git may refresh index stat metadata while checking status. Compare
                # source bytes and staged diff, not incidental Git metadata bytes.
                before = {
                    k: v for k, v in environment_snapshot(repo).items() if not k.startswith(".git/")
                }
                targets_before = installed_targets_snapshot(user_home)
                state_before = (
                    repo_git("status", "--porcelain=v1", "--untracked-files=all", "--ignored"),
                    repo_git("diff", "--cached", "--binary"),
                    repo_git("rev-parse", "HEAD"),
                )
                trace = self.root / f"{kind}.trace"
                try:
                    result = installer(GIT_TRACE=str(trace))
                    self.assertEqual(
                        installed_targets_snapshot(user_home),
                        targets_before,
                        "dirty content was distributed",
                    )
                    self.assertEqual(
                        {
                            k: v
                            for k, v in environment_snapshot(repo).items()
                            if not k.startswith(".git/")
                        },
                        before,
                        "dirty checkout was changed",
                    )
                    self.assertEqual(
                        (
                            repo_git(
                                "status", "--porcelain=v1", "--untracked-files=all", "--ignored"
                            ),
                            repo_git("diff", "--cached", "--binary"),
                            repo_git("rev-parse", "HEAD"),
                        ),
                        state_before,
                    )
                    self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertRegex(
                        (result.stdout + result.stderr).lower(), r"dirty|local changes"
                    )
                    for line in trace.read_text(encoding="utf-8").splitlines():
                        if "built-in: git" in line:
                            self.assertNotRegex(line, r"\b(fetch|checkout)\b")
                finally:
                    if kind == "staged":
                        repo_git("reset", "--quiet", "HEAD", "--", str(changed))
                    if kind in ("untracked", "ignored"):
                        changed.unlink()
                    else:
                        tracked.write_bytes(original)

    def exercise_installer_post_checkout_changes(self, argv):
        work, home, user_home, git, pinned, installer, env = self.bootstrap_installer_fixture(argv)
        result = installer()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        repo = home / "repo"
        skill_path = "plugins/workflow/skills/example/SKILL.md"
        skill = work / skill_path
        skill.write_bytes(skill.read_bytes() + b"Upgraded release content\n")
        git("add", "-A")
        git("commit", "-q", "-m", "two")
        git("tag", "v0.2.0")
        git("push", "--quiet", env["OMH_REPO"], "refs/tags/v0.2.0")
        ref = pinned("v0.2.0")
        # Hooks are outside the worktree: the initial cleanliness check passes,
        # but checkout can still introduce local content before distribution.
        hook = repo / ".git/hooks/post-checkout"
        hook.write_bytes(
            b"#!/bin/sh\nprintf 'Hook-added local content\\n' >> " + skill_path.encode() + b"\n"
        )
        hook.chmod(0o755)
        clean = subprocess.run(
            ["git", "-C", str(repo), "status", "--porcelain=v1", "--ignored"],
            check=True,
            capture_output=True,
            timeout=60,
        )
        self.assertEqual(clean.stdout, b"")
        targets_before = installed_targets_snapshot(user_home)
        index_before = (home / "targets.json").read_bytes()
        result = installer(OMH_VERSION="v0.2.0", OMH_REF_URL=str(ref))
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertRegex((result.stdout + result.stderr).lower(), r"dirty|local changes")
        # Compare to committed bytes, not the upstream worktree's CRLF policy.
        committed = subprocess.run(
            ["git", "-C", str(work), "show", f"v0.2.0:{skill_path}"],
            check=True,
            capture_output=True,
            timeout=60,
        ).stdout
        self.assertEqual(
            (repo / skill_path).read_bytes(), committed + b"Hook-added local content\n"
        )
        head = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
            timeout=60,
            encoding="utf-8",
        )
        self.assertEqual(head.stdout.strip(), ref.read_text(encoding="utf-8").strip())
        self.assertEqual(installed_targets_snapshot(user_home), targets_before)
        self.assertEqual((home / "targets.json").read_bytes(), index_before)
        self.assertNotIn("refresh target:", result.stdout + result.stderr)

    def exercise_installer_corrupt_index(self, argv):
        work, home, user_home, git, pinned, installer, env = self.bootstrap_installer_fixture(argv)
        result = installer()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        index = home / "targets.json"
        original = index.read_bytes()
        valid = next(iter(json.loads(original).values()))
        invalid_indexes = [b"{broken json", b"[]", b'{"broken": {"harness": "codex"}}']
        for entry in (
            None,
            {"harness": "codex", "skillsRoot": "relative/skills"},
            {"harness": 1, "skillsRoot": str(self.root / "skills")},
        ):
            # Validate the entire index before refreshing even its valid entries.
            invalid_indexes.append(json.dumps({"valid": valid, "broken": entry}).encode())
        for invalid in invalid_indexes:
            with self.subTest(index=invalid):
                index.write_bytes(invalid)
                before = installed_targets_snapshot(user_home)
                result = installer(OMH_HARNESS="grok")
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(index.read_bytes(), invalid)
                self.assertEqual(installed_targets_snapshot(user_home), before)
                self.assertNotIn("refresh target:", result.stdout + result.stderr)
        index.write_bytes(original)

    @unittest.skipIf(os.name == "nt", "POSIX bootstrap script")
    def test_installer_refreshes_every_indexed_target_sh(self):
        self.exercise_installer_indexed_targets(["/bin/sh", str(ROOT / "install.sh")])

    def test_installer_refreshes_every_indexed_target_ps1(self):
        program = shutil.which("powershell") or shutil.which("pwsh")
        if program is None:
            self.skipTest("Windows bootstrap requires powershell or pwsh")
        self.exercise_installer_indexed_targets(
            [
                program,
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(ROOT / "install.ps1"),
            ]
        )

    @unittest.skipIf(os.name == "nt", "POSIX bootstrap script")
    def test_installer_preserves_dirty_same_tag_checkout_sh(self):
        self.exercise_installer_dirty_checkout(["/bin/sh", str(ROOT / "install.sh")])

    def test_installer_preserves_dirty_same_tag_checkout_ps1(self):
        program = shutil.which("powershell") or shutil.which("pwsh")
        if program is None:
            self.skipTest("Windows bootstrap requires powershell or pwsh")
        self.exercise_installer_dirty_checkout(
            [
                program,
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(ROOT / "install.ps1"),
            ]
        )

    @unittest.skipIf(os.name == "nt", "POSIX bootstrap script")
    def test_installer_preserves_post_checkout_changes_sh(self):
        self.exercise_installer_post_checkout_changes(["/bin/sh", str(ROOT / "install.sh")])

    def test_installer_preserves_post_checkout_changes_ps1(self):
        program = shutil.which("powershell") or shutil.which("pwsh")
        if program is None:
            self.skipTest("Windows bootstrap requires powershell or pwsh")
        self.exercise_installer_post_checkout_changes(
            [
                program,
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(ROOT / "install.ps1"),
            ]
        )

    @unittest.skipIf(os.name == "nt", "POSIX bootstrap script")
    def test_installer_rejects_corrupt_target_index_sh(self):
        self.exercise_installer_corrupt_index(["/bin/sh", str(ROOT / "install.sh")])

    def test_installer_rejects_corrupt_target_index_ps1(self):
        program = shutil.which("powershell") or shutil.which("pwsh")
        if program is None:
            self.skipTest("Windows bootstrap requires powershell or pwsh")
        self.exercise_installer_corrupt_index(
            [
                program,
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(ROOT / "install.ps1"),
            ]
        )


if __name__ == "__main__":
    unittest.main()
