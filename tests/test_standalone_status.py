"""Synthetic checks for harness filtering and installer verification."""

import os
import shutil
import subprocess
import unittest

if __package__:
    from . import standalone_fixture as fixture
else:
    import standalone_fixture as fixture


class StandaloneStatusTests(fixture.StandaloneFixture):
    def exercise_installer_verification_failure(self, argv):
        work, home, user_home, git, pinned, installer, env = self.bootstrap_installer_fixture(argv)
        self.assertEqual(installer().returncode, 0)
        # Make the downloaded CLI return an unhealthy status after a real refresh.
        # This fault is in the synthetic upstream, never in user state.
        cli = work / "omh/__main__.py"
        cli.write_text(
            "import sys\nif sys.argv[1:2] == ['status']:\n    raise SystemExit(1)\n"
            + cli.read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        skill = work / "plugins/workflow/skills/example/SKILL.md"
        skill.write_text(
            skill.read_text(encoding="utf-8") + "Refreshed before verification\n", encoding="utf-8"
        )
        git("add", "-A")
        git("commit", "-q", "-m", "fixture failure")
        git("tag", "v0.2.0")
        git("push", "--quiet", env["OMH_REPO"], "refs/tags/v0.2.0")
        result = installer(OMH_VERSION="v0.2.0", OMH_REF_URL=str(pinned("v0.2.0")))
        output = result.stdout + result.stderr
        self.assertNotEqual(result.returncode, 0, output)
        self.assertIn("Target writes completed", output)
        self.assertIn("verification failed for codex", output)
        self.assertNotIn("done: v0.2.0", output)
        self.assertIn(
            "Refreshed before verification",
            (user_home / ".codex/skills/example/SKILL.md").read_text(encoding="utf-8"),
        )

    @unittest.skipIf(os.name == "nt", "POSIX bootstrap script")
    def test_installer_verification_failure_sh(self):
        self.exercise_installer_verification_failure(["/bin/sh", str(fixture.ROOT / "install.sh")])

    def test_installer_verification_failure_ps1(self):
        program = shutil.which("powershell") or shutil.which("pwsh")
        if program is None:
            self.skipTest("Windows bootstrap requires powershell or pwsh")
        self.exercise_installer_verification_failure(
            [
                program,
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(fixture.ROOT / "install.ps1"),
            ]
        )

    def exercise_legacy_bootstrap_layouts(self, argv):
        work, _, user_home, git, pinned, installer, env = self.bootstrap_installer_fixture(argv)
        program = """import argparse
import sys
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('command', choices=('install', 'refresh', 'status'))
parser.add_argument('--home', required=True)
parser.add_argument('--harness', choices=('codex', 'claude-code'), required=True)
parser.add_argument('--skills-root', required=True, type=Path)
parser.add_argument('--python')
args = parser.parse_args()
marker = args.skills_root / 'legacy-cli-result'
if args.command == 'status':
    sys.exit(0 if marker.read_text(encoding='utf-8') == args.harness else 1)
marker.parent.mkdir(parents=True, exist_ok=True)
marker.write_text(args.harness, encoding='utf-8')
"""
        package = work / "omh"
        (package / "standalone.py").write_text(
            "HARNESS_ROOTS = {'codex': '.codex', 'claude-code': '.claude'}\n",
            encoding="utf-8",
        )
        (package / "__main__.py").write_text(program, encoding="utf-8")
        (package / "harness.py").unlink()
        (package / "parameters.py").unlink()
        for tag, harness, root in (
            ("v0.2.0", "codex", ".codex"),
            ("v0.3.0", "claude", ".claude"),
        ):
            with self.subTest(tag=tag):
                if harness == "claude":
                    (package / "parameters.py").write_text(
                        "def harness_name(value):\n"
                        "    return 'claude-code' if value == 'claude' else value\n",
                        encoding="utf-8",
                    )
                git("add", "-A")
                git("commit", "-q", "-m", "legacy package layout")
                git("tag", tag)
                git("push", "--quiet", env["OMH_REPO"], f"refs/tags/{tag}")
                result = installer(
                    OMH_VERSION=tag,
                    OMH_REF_URL=str(pinned(tag)),
                    OMH_HARNESS=harness,
                    OMH_HOME=str(user_home / tag),
                )
                output = result.stdout + result.stderr
                self.assertEqual(result.returncode, 0, output)
                self.assertIn("Target writes completed; verifying selected targets.", output)
                marker = user_home / root / "skills" / "legacy-cli-result"
                self.assertEqual(
                    marker.read_text(encoding="utf-8"),
                    "claude-code" if harness == "claude" else harness,
                )

    @unittest.skipIf(os.name == "nt", "POSIX bootstrap script")
    def test_legacy_bootstrap_layouts_sh(self):
        self.exercise_legacy_bootstrap_layouts(["/bin/sh", str(fixture.ROOT / "install.sh")])

    def test_legacy_bootstrap_layouts_ps1(self):
        program = shutil.which("powershell") or shutil.which("pwsh")
        if program is None:
            self.skipTest("Windows bootstrap requires powershell or pwsh")
        self.exercise_legacy_bootstrap_layouts(
            [
                program,
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(fixture.ROOT / "install.ps1"),
            ],
        )

    def test_installer_fetches_only_verified_release_tag_ps1(self):
        program = shutil.which("powershell") or shutil.which("pwsh")
        if program is None:
            self.skipTest("Windows bootstrap requires powershell or pwsh")
        argv = [
            program,
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(fixture.ROOT / "install.ps1"),
        ]
        _, home, user_home, git, pinned, installer, env = self.bootstrap_installer_fixture(argv)
        git("tag", "-a", "v0.2.0", "-m", "annotated fixture")
        git("tag", "unrelated")
        git("push", "--quiet", env["OMH_REPO"], "--tags")
        wrong = home.parent / "wrong.ref"
        wrong.write_text("0" * 40 + "\n", encoding="utf-8")
        for tag, message in (("missing", "could not fetch tag"), ("v0.2.0", "the release pins")):
            with self.subTest(tag=tag):
                result = installer(OMH_VERSION=tag, OMH_REF_URL=str(wrong))
                output = result.stdout + result.stderr
                self.assertNotEqual(result.returncode, 0, output)
                self.assertIn(message, output)
                self.assertFalse((home / "repo").exists())
                self.assertFalse(list(home.glob(".repo.clone.*")))
                self.assertFalse((user_home / ".codex/skills/example/SKILL.md").exists())

        result = installer(OMH_VERSION="v0.2.0", OMH_REF_URL=str(pinned("v0.2.0")))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        refs = subprocess.check_output(
            ["git", "-C", str(home / "repo"), "for-each-ref", "--format=%(refname)"],
            encoding="utf-8",
            errors="replace",
        ).splitlines()
        self.assertEqual(refs, ["refs/tags/v0.2.0"])
        tag_type = subprocess.check_output(
            ["git", "-C", str(home / "repo"), "cat-file", "-t", "refs/tags/v0.2.0"],
            encoding="utf-8",
            errors="replace",
        ).strip()
        self.assertEqual(tag_type, "tag")

    def test_installer_refuses_release_missing_an_indexed_harness(self):
        if os.name == "nt":
            program = shutil.which("powershell") or shutil.which("pwsh")
            if program is None:
                self.skipTest("Windows bootstrap requires powershell or pwsh")
            argv = [
                program,
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(fixture.ROOT / "install.ps1"),
            ]
        else:
            argv = ["/bin/sh", str(fixture.ROOT / "install.sh")]
        work, home, user_home, git, pinned, installer, env = self.bootstrap_installer_fixture(argv)
        result = installer(OMH_HARNESS="codex,copilot")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        repo = home / "repo"

        def repo_git(*args):
            return subprocess.check_output(
                ["git", "-C", str(repo), *args], text=True, encoding="utf-8", timeout=60
            ).strip()

        before_head = repo_git("rev-parse", "HEAD")
        index = home / "targets.json"
        before_index = index.read_bytes()
        roots = (".codex", ".copilot", ".local/bin")
        before_targets = {name: fixture.environment_snapshot(user_home / name) for name in roots}
        for name in (".codex", ".copilot"):
            self.assertTrue((user_home / name / ".omh-owner.json").is_file())

        cli = work / "omh" / "standalone.py"
        original = cli.read_text(encoding="utf-8")
        cli.write_text(original + "\nHARNESS_ROOTS.pop('copilot')\n", encoding="utf-8")
        git("commit", "-qam", "fixture without Copilot")
        git("tag", "v0.0.1")
        git("push", "--quiet", env["OMH_REPO"], "refs/tags/v0.0.1")

        # Bootstrap options cannot override the persisted Copilot target.
        result = installer(
            OMH_VERSION="v0.0.1", OMH_REF_URL=str(pinned("v0.0.1")), OMH_HARNESS="codex"
        )
        output = result.stdout + result.stderr
        self.assertNotEqual(result.returncode, 0, output)
        self.assertIn("release v0.0.1 does not support OMH harness(es): copilot", output)
        self.assertIn("leaving the checkout and installed targets unchanged", output)
        self.assertNotIn("refresh target:", output)
        self.assertEqual(repo_git("rev-parse", "HEAD"), before_head)
        self.assertEqual(repo_git("status", "--porcelain", "--ignored"), "")
        self.assertEqual(index.read_bytes(), before_index)
        self.assertEqual(
            {name: fixture.environment_snapshot(user_home / name) for name in roots}, before_targets
        )

    def test_status_filters_explicit_harness_without_changing_schema(self):
        self.install()
        second = self.root / "claude secondary/skills"
        self.assertEqual(
            self.call("install", "--harness", "claude-code", "--skills-root", str(second))[0], 0
        )
        (second / "example/SKILL.md").write_text("drift", encoding="utf-8")
        code, unfiltered = self.call_overview()
        self.assertEqual(code, 1)
        self.assertEqual(len(unfiltered["targets"]), 2)
        code, filtered = self.call_overview("--harness", "codex")
        self.assertEqual(code, 0)
        self.assertEqual(set(filtered), set(unfiltered))
        self.assertEqual(
            filtered["targets"], [t for t in unfiltered["targets"] if t["harness"] == "codex"]
        )
        code, filtered = self.call_overview("--harness", "claude-code")
        self.assertEqual(code, 1)
        self.assertEqual(
            filtered["targets"], [t for t in unfiltered["targets"] if t["harness"] == "claude-code"]
        )
        code, missing = self.call_overview("--harness", "grok")
        self.assertEqual(code, 1)
        self.assertEqual(missing["targets"], [])
