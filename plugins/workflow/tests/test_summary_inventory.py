"""Behavioral coverage for the summary inventory command's selected scope."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


COLLECTOR = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "summary-in-html"
    / "scripts"
    / "collect_summary_inputs.py"
)


class SummaryInventoryTests(unittest.TestCase):
    def collect(self, root, *args, **env):
        result = subprocess.run(
            [sys.executable, "-B", str(COLLECTOR), "--root", str(root), *args],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env={**os.environ, **env},
        )
        return json.loads(result.stdout)

    def test_git_status_distinguishes_unknown_clean_and_dirty(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            self.assertIsNone(
                self.collect(root, GIT_CEILING_DIRECTORIES=str(root.parent))["git"]["dirty"]
            )
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            self.assertIs(self.collect(root)["git"]["dirty"], False)
            subprocess.run(
                ["git", "-C", str(root), "config", "status.showUntrackedFiles", "no"], check=True
            )
            (root / "README.md").write_text("untracked", encoding="utf-8")
            self.assertIs(self.collect(root)["git"]["dirty"], True)
            broken = self.collect(root, GIT_INDEX_FILE=str(root / "README.md"))["git"]
            self.assertIsNotNone(broken["root"])
            self.assertIsNone(broken["dirty"])

    def test_partial_inventory_never_runs_worktree_status(self):
        with tempfile.TemporaryDirectory() as temp:
            parent = Path(temp).resolve()
            repo = parent / "repo"
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            src = repo / "src"
            src.mkdir()
            (src / "lib.py").touch()
            (repo / "private-notes.md").touch()

            # Trace the Git subprocesses: discarding status output would still read private names.
            for index, (root, args, whole_tree) in enumerate(
                (
                    (repo, ("--scope", "."), True),
                    (repo, ("--scope", "src"), False),
                    (repo, ("--scope", "src/lib.py", "--scope", "src"), False),
                    (src, (), False),
                )
            ):
                with self.subTest(root=root, args=args):
                    trace = parent / f"trace-{index}.jsonl"
                    result = self.collect(root, *args, GIT_TRACE2_EVENT=trace.as_posix())
                    events = (
                        json.loads(line) for line in trace.read_text(encoding="utf-8").splitlines()
                    )
                    commands = {event["name"] for event in events if event["event"] == "cmd_name"}
                    self.assertEqual("status" in commands, whole_tree)
                    self.assertIs(result["git"]["dirty"], True if whole_tree else None)
                    if not whole_tree:
                        self.assertNotIn("private-notes.md", json.dumps(result))

    def test_truncation_requires_an_omitted_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for count in (1, 2):
                (root / f"{count}.txt").touch()
                (scope,) = self.collect(root, "--max-files", "1")["scopes"]
                self.assertEqual(scope["file_count_seen"], count)
                self.assertEqual(len(scope["files"]), 1)
                self.assertIs(scope["truncated_files"], count > 1)

    def test_cli_does_not_follow_descendant_links_outside_scope(self):
        with tempfile.TemporaryDirectory() as temp:
            parent = Path(temp)
            root = parent / "repo"
            scope = root / "selected"
            scope.mkdir(parents=True)
            (scope / "README.md").write_text("included", encoding="utf-8")
            (root / "sibling.py").write_text("out of scope", encoding="utf-8")
            external = parent / "external"
            external.mkdir()
            (external / "external.py").write_text("outside repository", encoding="utf-8")
            try:
                (scope / "sibling.py").symlink_to(root / "sibling.py")
                (scope / "external.py").symlink_to(external / "external.py")
                (scope / "alias").symlink_to(external, target_is_directory=True)
            except (NotImplementedError, OSError) as exc:
                self.skipTest(f"symbolic link fixture unavailable: {exc}")

            (inventory,) = self.collect(root, "--scope", "selected")["scopes"]
            self.assertEqual([row["path"] for row in inventory["files"]], ["selected/README.md"])
            self.assertEqual(inventory["directories"], [])
            self.assertEqual(inventory["file_count_seen"], 1)
