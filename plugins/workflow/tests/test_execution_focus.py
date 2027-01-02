"""Check instruction ownership and retained host boundaries, not model compliance."""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


class ExecutionFocusContractTests(unittest.TestCase):
    def test_retired_wrapper_has_no_live_entrypoint(self):
        for plugin in ("maintenance", "engineering", "workflow"):
            for retired in ("long-running-task", "orchestrate-subagents"):
                self.assertFalse((ROOT / "plugins" / plugin / "skills" / retired).exists())
        for path in (ROOT / "plugins").glob("*/skills/*/SKILL.md"):
            with self.subTest(path=path):
                for retired in ("long-running-task", "orchestrate-subagents"):
                    self.assertNotIn(retired, path.read_text(encoding="utf-8"))

    def test_current_guide_links_to_global_owner(self):
        instructions = ROOT / "agents/global-instructions.md"
        for path, link in (
            (ROOT / "README.md", "agents/global-instructions.md#execution-focus"),
            (ROOT / "plugins/workflow/README.md", "../../agents/global-instructions.md#execution-focus"),
            (ROOT / "docs/adr/0011-use-native-goals-for-long-running-tasks.md",
             "../../agents/global-instructions.md#execution-focus"),
        ):
            with self.subTest(path=path):
                self.assertIn(f"]({link})", path.read_text(encoding="utf-8"))
                self.assertEqual((path.parent / link.split("#")[0]).resolve(), instructions)
        self.assertIn("## Execution focus", instructions.read_text(encoding="utf-8"))

    def test_retained_host_and_authority_boundaries(self):
        text = (ROOT / "agents/global-instructions.md").read_text(encoding="utf-8")
        for boundary in (
            "only on explicit request",
            "do not silently switch modes",
            "not two jobs",
            "query acceptance before retrying",
            "A status request is read-only",
            "terminal success is not verified delivery",
            "expiry and revocation",
            "a task record or prior approval cannot extend authority",
        ):
            with self.subTest(boundary=boundary):
                self.assertIn(boundary, text)


if __name__ == "__main__":
    unittest.main()
