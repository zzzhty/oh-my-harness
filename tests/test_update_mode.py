"""Exercise the managed update entry point against an offline Git remote."""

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


class UpdateModeTests(fixture.StandaloneFixture):
    def exercise(self, argv):
        work, home, user_home, git, _, installer, env = self.bootstrap_installer_fixture(argv)
        mode = home / "update-mode"
        repo = home / "repo"
        projected = user_home / ".codex/skills/example/SKILL.md"
        skill = work / "plugins/workflow/skills/example/SKILL.md"
        release = git("rev-parse", "HEAD").stdout.strip()
        result = installer()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(mode.exists())

        def cli(*args, **overrides):
            return subprocess.run(
                [sys.executable, "-B", "-m", "omh", *args, "--home", str(home)],
                cwd=repo,
                env={**env, **overrides},
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=300,
            )

        def advance(label):
            skill.write_text(skill.read_text(encoding="utf-8") + label + "\n", encoding="utf-8")
            git("commit", "-qam", label)
            git("push", "--quiet", env["OMH_REPO"], "HEAD:refs/heads/main")
            return git("rev-parse", "HEAD").stdout.strip()

        def installed(label, commit, expected_mode):
            self.assertIn(label, projected.read_text(encoding="utf-8"))
            result = cli("status", "--json")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                json.loads(result.stdout)["update"], {"mode": expected_mode, "commit": commit}
            )

        installed("Example", release, "stable")
        for flags in (("--dev", "--stable"), ("--dev", "--to", "v0.1.0")):
            self.assertEqual(cli("update", *flags).returncode, 2)
        first = advance("development one")
        result = cli("update", "--dev")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(mode.read_bytes(), b"dev\n")
        installed("development one", first, "dev")

        second = advance("development two")
        result = cli("update")
        self.assertEqual(result.returncode, 0, result.stderr)
        installed("development two", second, "dev")

        local = repo / ".local-note"
        local.write_text("preserve this\n", encoding="utf-8")
        result = cli("update")
        self.assertNotEqual(result.returncode, 0, result.stderr)
        self.assertIn("local changes", result.stderr)
        self.assertEqual(local.read_text(encoding="utf-8"), "preserve this\n")
        installed("development two", second, "dev")
        local.unlink()

        result = cli("update", OMH_REPO=str(work / "missing"))
        self.assertNotEqual(result.returncode, 0, result.stderr)
        installed("development two", second, "dev")

        result = cli("update", "--stable", "--to", "v0.1.0", OMH_REF_URL=str(work / "missing.ref"))
        self.assertNotEqual(result.returncode, 0, result.stderr)
        self.assertEqual(mode.read_bytes(), b"dev\n")
        installed("development two", second, "dev")

        result = cli("update", "--to", "v0.1.0")
        self.assertEqual(result.returncode, 0, result.stderr)
        installed("Example", release, "dev")
        self.assertNotIn("development", projected.read_text(encoding="utf-8"))
        result = cli("update")
        self.assertEqual(result.returncode, 0, result.stderr)
        installed("development two", second, "dev")

        result = cli("update", "--stable", "--to", "v0.1.0")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(mode.read_bytes(), b"stable\n")
        installed("Example", release, "stable")
        result = cli("update")
        self.assertEqual(result.returncode, 0, result.stderr)
        installed("Example", release, "stable")

    @unittest.skipUnless(os.name != "nt" and os.geteuid() != 0, "requires nonroot POSIX")
    def test_fresh_dev_readonly_profile_fails_before_publish_and_can_retry(self):
        argv = ["/bin/sh", str(fixture.ROOT / "install.sh"), "--dev", "--add-to-path", "bash"]
        _, home, user_home, git, _, _, env = self.bootstrap_installer_fixture(argv)
        git("push", "--quiet", env["OMH_REPO"], "HEAD:refs/heads/main")
        for key in ("OMH_VERSION", "OMH_REF_URL"):
            env.pop(key)
        user_home.mkdir(mode=0o700)
        startup = user_home / ".bashrc"
        original = b"# managed elsewhere\n"
        startup.write_bytes(original)
        startup.chmod(0o444)

        def install():
            return subprocess.run(
                argv, env=env, capture_output=True, text=True, encoding="utf-8", timeout=300
            )

        refused = install()
        self.assertNotEqual(refused.returncode, 0, refused.stderr)
        self.assertIn(".bashrc", refused.stderr)
        for path in (home / "repo", home / "targets.json", home / "update-mode",
                     user_home / ".codex", user_home / ".local/bin/omh"):
            self.assertFalse(path.exists(), path)
        self.assertEqual(startup.read_bytes(), original)
        startup.chmod(0o644)
        retried = install()
        self.assertEqual(retried.returncode, 0, retried.stderr)
        self.assertEqual((home / "update-mode").read_bytes(), b"dev\n")
        self.assertEqual(startup.read_bytes().splitlines()[1:2], [b"# oh-my-harness"])

    def exercise_fresh_dev(self, argv, flag):
        work, home, user_home, git, _, _, env = self.bootstrap_installer_fixture(argv)
        remote = env["OMH_REPO"]
        git("push", "--quiet", remote, ":refs/tags/v0.1.0")
        mode = home / "update-mode"
        repo = home / "repo"
        skill = work / "plugins/workflow/skills/example/SKILL.md"
        projected = user_home / ".codex/skills/example/SKILL.md"
        env = {
            key: value for key, value in env.items() if key not in ("OMH_VERSION", "OMH_REF_URL")
        }

        def install(*flags, **overrides):
            return subprocess.run(
                [*argv, *flags],
                env={**env, **overrides},
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=300,
            )

        def advance(label):
            skill.write_text(skill.read_text(encoding="utf-8") + label + "\n", encoding="utf-8")
            git("commit", "-qam", label)
            git("push", "--quiet", remote, "HEAD:refs/heads/main")
            return git("rev-parse", "HEAD").stdout.strip()

        for flags, options, message in (
            ((), {}, "OMH_VERSION is required"),
            (("-Unknown" if flag == "-Dev" else "--unknown",), {}, "usage"),
            ((flag,), {"OMH_VERSION": "v0.1.0"}, "cannot be combined"),
        ):
            result = install(*flags, **options)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(message, result.stderr)
        self.assertFalse(repo.exists())
        self.assertFalse(mode.exists())
        git("push", "--quiet", remote, "HEAD:refs/heads/fixture-default", "HEAD:refs/tags/main")
        subprocess.run(
            ["git", "-C", remote, "symbolic-ref", "HEAD", "refs/heads/fixture-default"],
            check=True,
            capture_output=True,
            timeout=30,
        )
        subprocess.run(
            ["git", "-C", remote, "update-ref", "-d", "refs/heads/main"],
            check=True,
            capture_output=True,
            timeout=30,
        )
        result = install(flag)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(repo.exists())
        self.assertFalse(mode.exists())
        git("push", "--quiet", remote, ":refs/tags/main")
        first = advance("fresh development install")
        if os.name != "nt":
            user_home.mkdir(mode=0o700, exist_ok=True)
            startup = user_home / ".zshrc"
            startup.symlink_to(user_home / "user-config")
            refused = install(flag, "--add-to-path", "zsh")
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn(".zshrc", refused.stderr)
            self.assertFalse(repo.exists())
            self.assertTrue(startup.is_symlink())
            startup.unlink()
        failed_home = home.with_name("failed install")
        result = install(flag, OMH_HOME=str(failed_home), OMH_HARNESS="unsupported")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("does not support", result.stderr)
        self.assertFalse((failed_home / "update-mode").exists())

        result = install(flag)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(first, result.stderr)
        self.assertEqual(mode.read_bytes(), b"dev\n")
        self.assertIn("fresh development install", projected.read_text(encoding="utf-8"))
        second = advance("new main source")
        result = install(flag)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("already exists", result.stderr)
        self.assertNotIn("new main source", projected.read_text(encoding="utf-8"))

        # A one-shot install override must not be required by ordinary updates.
        # Redirect the compiled-in default to an offline decoy to catch a silent fallback.
        decoy = str(home.parent / "decoy.git")
        subprocess.run(
            ["git", "clone", "--quiet", "--bare", remote, decoy],
            check=True,
            capture_output=True,
            timeout=60,
        )
        subprocess.run(
            ["git", "-C", decoy, "update-ref", "refs/heads/main", first],
            check=True,
            capture_output=True,
            timeout=30,
        )
        subprocess.run(
            [
                "git",
                "config",
                "--file",
                str(home.parent / "gitconfig"),
                f"url.{decoy}.insteadOf",
                "https://github.com/zzzhty/oh-my-harness",
            ],
            check=True,
            capture_output=True,
            timeout=30,
        )
        update_env = {key: value for key, value in env.items() if key != "OMH_REPO"}
        update_env["GIT_CONFIG_GLOBAL"] = str(home.parent / "gitconfig")
        update_env["GIT_CONFIG_NOSYSTEM"] = "1"

        def cli(*args):
            return subprocess.run(
                [sys.executable, "-B", "-m", "omh", *args, "--home", str(home)],
                cwd=repo,
                env=update_env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=300,
            )

        result = cli("update")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("new main source", projected.read_text(encoding="utf-8"))
        status = cli("status", "--json")
        self.assertEqual(status.returncode, 0, status.stderr)
        self.assertEqual(json.loads(status.stdout)["update"], {"mode": "dev", "commit": second})
        subprocess.run(
            ["git", "-C", str(repo), "remote", "remove", "origin"],
            check=True,
            capture_output=True,
            timeout=30,
        )
        result = cli("update")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("requires origin or OMH_REPO", result.stderr)
        status = cli("status", "--json")
        self.assertEqual(json.loads(status.stdout)["update"], {"mode": "dev", "commit": second})

    def exercise_dev_recovery(self, argv, flag):
        work, home, user_home, git, _, _, initial = self.bootstrap_installer_fixture(argv)
        env = {
            key: value
            for key, value in initial.items()
            if key not in ("OMH_VERSION", "OMH_REF_URL")
        }
        remote = env["OMH_REPO"]
        git("push", "--quiet", remote, "HEAD:refs/heads/main", ":refs/tags/v0.1.0")
        repo = home / "repo"
        mode = home / "update-mode"
        conflict = user_home / ".grok/AGENTS.md"
        user_home.mkdir(mode=0o700, exist_ok=True)
        conflict.parent.mkdir(parents=True)
        conflict.write_text("existing instructions\n", encoding="utf-8")
        shell_args = [] if os.name == "nt" else ["--add-to-path", "zsh"]
        result = subprocess.run(
            [*argv, flag, *shell_args],
            env={**env, "OMH_HARNESS": "codex,grok"},
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=300,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(conflict.read_text(encoding="utf-8"), "existing instructions\n")
        self.assertFalse(mode.exists())
        self.assertTrue((user_home / ".codex/skills/example/SKILL.md").exists())
        self.assertFalse((user_home / ".grok/skills/example/SKILL.md").exists())
        self.assertFalse((user_home / ".zshrc").exists())
        marker = (
            "Resolve the error above, then run these commands in order. Stop if a command fails:"
        )
        self.assertIn(marker, result.stderr)
        commands = [
            line.strip()
            for line in result.stderr.split(marker, 1)[1].splitlines()
            if line.startswith("  ")
        ]
        self.assertEqual(len(commands), 3, result.stderr)
        self.assertIn("--harness", commands[1])
        self.assertIn("grok", commands[1])
        self.assertIn("--dev", commands[2])
        conflict.unlink()
        # Exercise the printed recovery commands as-is, including path quoting.
        if os.name == "nt":
            script_body = '$ErrorActionPreference = "Stop"\n' + commands[0] + "\n"
            script_body += "".join(
                cmd + "\nif ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }\n" for cmd in commands[1:]
            )
            script = work.parent / "recover.ps1"
            script.write_text(script_body, encoding="utf-8-sig")
            recovery = [*argv[:-1], str(script)]
        else:
            recovery = ["/bin/sh", "-ec", "\n".join(commands)]
        result = subprocess.run(
            recovery, env=env, capture_output=True, text=True, encoding="utf-8", timeout=300
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(mode.read_bytes(), b"dev\n")
        self.assertTrue((user_home / ".grok/skills/example/SKILL.md").is_file())
        if shell_args:
            self.assertIn("export PATH=", (user_home / ".zshrc").read_text(encoding="utf-8"))
        result = subprocess.run(
            [sys.executable, "-B", "-m", "omh", "status", "--json", "--home", str(home)],
            cwd=repo,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=300,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    @unittest.skipIf(os.name == "nt", "POSIX installer")
    def test_posix_dev_recovery(self):
        self.exercise_dev_recovery(["/bin/sh", str(fixture.ROOT / "install.sh")], "--dev")

    @unittest.skipIf(os.name == "nt", "POSIX installer")
    def test_posix_fresh_dev(self):
        self.exercise_fresh_dev(["/bin/sh", str(fixture.ROOT / "install.sh")], "--dev")

    def windows_installer(self, name):
        if os.name != "nt":
            self.skipTest("Windows installer requires Windows")
        program = shutil.which(name)
        if not program:
            self.skipTest(f"{name} is not installed")
        version = subprocess.run(
            [program, "-NoProfile", "-Command", "$PSVersionTable.PSVersion.ToString()"],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
        print(f"Installer host: {program} ({version.stdout.strip()})", flush=True)
        return [
            program,
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(fixture.ROOT / "install.ps1"),
        ]

    def test_windows_powershell_fresh_dev(self):
        self.exercise_fresh_dev(self.windows_installer("powershell.exe"), "-Dev")

    def test_powershell_7_fresh_dev(self):
        self.exercise_fresh_dev(self.windows_installer("pwsh.exe"), "-Dev")

    def test_windows_powershell_dev_recovery(self):
        self.exercise_dev_recovery(self.windows_installer("powershell.exe"), "-Dev")

    def test_powershell_7_dev_recovery(self):
        self.exercise_dev_recovery(self.windows_installer("pwsh.exe"), "-Dev")

    @unittest.skipIf(os.name == "nt", "POSIX installer")
    def test_posix(self):
        self.exercise(["/bin/sh", str(fixture.ROOT / "install.sh")])

    def test_powershell(self):
        program = shutil.which("powershell") or shutil.which("pwsh")
        if not program:
            self.skipTest("PowerShell is not installed")
        self.exercise(
            [
                program,
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(Path(fixture.ROOT) / "install.ps1"),
            ]
        )
