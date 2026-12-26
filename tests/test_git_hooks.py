"""Exercise the optional attribution hooks through Git, not mock hook calls."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


HOOKS = Path(__file__).resolve().parents[1] / "hooks"


class GitHookTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name).resolve()
        self.repo = root / "checkout with spaces"
        self.remote = root / "remote.git"
        self.repo.mkdir()
        self.env = os.environ.copy()
        for key in tuple(self.env):
            if key.startswith("GIT_"):
                del self.env[key]
        self.env.update(
            GIT_CONFIG_NOSYSTEM="1",
            GIT_CONFIG_GLOBAL=str(root / "empty-config"),
            LC_ALL="C",
        )
        (root / "empty-config").touch()
        self.git("init", "-q", "--initial-branch=main")
        self.git("init", "-q", "--bare", str(self.remote))
        self.git("config", "user.name", "Owner")
        self.git("config", "user.email", "owner@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        self.git("remote", "add", "origin", str(self.remote))
        self.git("config", "core.hooksPath", HOOKS.as_posix())

    def git(self, *args: str, ok: bool = True) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            ["git", *args], cwd=self.repo, env=self.env,
            capture_output=True, encoding="utf-8", errors="replace", check=False,
        )
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result

    def commit(self, message: str, *flags: str, ok: bool = True) -> None:
        self.git("commit", "--allow-empty", "-m", message, *flags, ok=ok)

    def push(self, *refs: str, ok: bool = True) -> subprocess.CompletedProcess[str]:
        return self.git("push", "origin", *refs, ok=ok)

    def test_first_commit_and_first_push(self) -> None:
        self.commit("chore: initial commit")
        self.push("main")
        self.assertEqual(
            self.git("rev-parse", "HEAD").stdout,
            self.git("--git-dir", str(self.remote), "rev-parse", "main").stdout,
        )

    def test_commit_message_rejects_case_and_whitespace_variants(self) -> None:
        for trailer in (
            "Co-authored-by: Agent <owner@example.invalid>",
            "co-AUTHORED-by: Agent <agent@example.invalid>",
            "  Co-authored-by : Agent <agent@example.invalid>",
        ):
            with self.subTest(trailer=trailer):
                self.commit("chore: attempt\n\n" + trailer, ok=False)
        self.commit("docs: describe Co-authored-by trailers")
        self.push("main")

    def test_push_rejects_bypassed_commit_hook_and_checks_every_commit(self) -> None:
        self.commit("chore: initial commit")
        self.push("main")
        good_head = self.git("rev-parse", "HEAD").stdout
        self.commit("chore: invalid\n\nCo-authored-by: Agent <owner@example.invalid>", "--no-verify")
        self.commit("chore: valid tip")
        result = self.push("main", ok=False)
        self.assertIn("contains a Co-authored-by trailer", result.stderr)
        self.assertEqual(
            self.git("--git-dir", str(self.remote), "rev-parse", "main").stdout, good_head,
        )

    def test_push_rejects_other_author_but_allows_owner_alias(self) -> None:
        self.commit("chore: alias", "--author=Alias <owner@example.invalid>")
        self.push("main")
        self.commit("chore: other", "--author=Agent <agent@example.invalid>")
        self.assertIn("author email", self.push("main", ok=False).stderr)

    def test_already_published_history_does_not_block_new_branch(self) -> None:
        self.commit("chore: upstream history\n\nCo-authored-by: Agent <agent@example.invalid>", "--no-verify",
                    "--author=Upstream <upstream@example.invalid>")
        self.git("push", "--no-verify", "origin", "main")
        self.git("switch", "-c", "topic")
        self.commit("feat: new work")
        self.push("topic")
        self.push(":topic")

    def test_tag_and_multiple_refs_do_not_hide_bad_commit(self) -> None:
        self.commit("chore: initial commit")
        self.push("main")
        self.git("switch", "-c", "bad")
        self.commit("chore: bad", "--author=Agent <agent@example.invalid>")
        self.git("tag", "-a", "bad-tag", "-m", "test")
        self.git("switch", "main")
        self.commit("chore: good")
        self.push("main", "bad", ok=False)
        self.push("refs/tags/bad-tag", ok=False)

    def test_stale_remote_tracking_ref_cannot_hide_unpublished_history(self) -> None:
        self.commit("chore: initial commit")
        self.push("main")
        self.commit("chore: invalid", "--author=Agent <agent@example.invalid>")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.assertIn("author email", self.push("main", ok=False).stderr)

    def omh(self, *args: str, ok: bool = True) -> subprocess.CompletedProcess[str]:
        env = dict(self.env, PYTHONPATH=str(HOOKS.parent))
        result = subprocess.run(
            [sys.executable, "-B", "-m", "omh", "--home", str(self.repo.parent / "omh-state"),
             "--source", str(HOOKS.parent), "git-hook", *args, "--json"],
            cwd=self.repo, env=env, capture_output=True, encoding="utf-8",
            errors="replace", check=False,
        )
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result

    def test_omh_hook_lifecycle_and_actual_git_calls(self) -> None:
        self.git("config", "--unset", "core.hooksPath")
        self.omh("status")
        self.omh("install")
        self.omh("install")
        self.commit("chore: invalid\n\nCo-authored-by: Agent <owner@example.invalid>", ok=False)
        self.commit("chore: good")
        self.push("main")
        self.omh("status")
        self.omh("uninstall")
        self.omh("uninstall")
        self.commit("chore: allowed after uninstall\n\nCo-authored-by: Agent <owner@example.invalid>")
        self.push("main")
        self.assertFalse((self.repo.parent / "omh-state").exists())

    def test_omh_status_detects_missing_owned_hooks_and_install_repairs(self) -> None:
        self.git("config", "--unset", "core.hooksPath")
        self.omh("install")
        path = self.repo / ".git/hooks/pre-push"
        path.unlink()
        self.omh("status", ok=False)
        self.omh("install")
        self.omh("status")
        self.assertTrue(path.is_file())

    def test_omh_does_not_override_custom_hooks_path(self) -> None:
        result = self.omh("install", ok=False)
        self.assertIn("Custom core.hooksPath", result.stderr)
        self.assertEqual(self.git("config", "--get", "core.hooksPath").stdout.strip(), HOOKS.as_posix())
        self.assertFalse((self.repo / ".git/hooks/commit-msg").exists())

    def test_omh_protects_unowned_and_modified_hooks(self) -> None:
        self.git("config", "--unset", "core.hooksPath")
        path = self.repo / ".git/hooks/commit-msg"
        path.write_bytes(b"foreign hook")
        self.omh("install", ok=False)
        self.omh("uninstall", ok=False)
        self.assertEqual(path.read_bytes(), b"foreign hook")
        path.unlink()
        self.omh("install")
        path.write_bytes(b"edited hook")
        self.omh("install", ok=False)
        self.omh("uninstall", ok=False)
        self.assertEqual(path.read_bytes(), b"edited hook")
        self.assertTrue((path.parent / "pre-push").is_file())

    def test_missing_identity_fails_closed(self) -> None:
        self.commit("chore: initial commit")
        self.git("config", "--unset", "user.email")
        self.push("main", ok=False)


if __name__ == "__main__":
    unittest.main()
