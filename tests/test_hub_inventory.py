"""Check actual consumers and resources of the pure Hub composition."""

from collections import Counter
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from repo_skill_catalog import load_repo_skill_catalog


class HubInventoryTests(unittest.TestCase):
    def test_only_consumed_runtime_groups_and_owned_resources_are_declared(self):
        manifest = json.loads((ROOT / "content-manifest.json").read_text(encoding="utf-8"))
        catalog = load_repo_skill_catalog(ROOT)
        skills = {f"{s.plugin}:{s.name}": s for s in catalog.sources}
        maintenance = {
            "doc-alignment",
            "housekeeping",
            "lessons",
            "minimality",
            "compress-skill",
            "prune-checks",
            "retro",
            "writing-for-agents",
            "optimize-prompt",
        }
        self.assertEqual({s.name for s in catalog.sources if s.plugin == "maintenance"}, maintenance)
        self.assertEqual(
            Counter(s.plugin for s in catalog.sources),
            {"maintenance": len(maintenance), "workflow": 6, "engineering": 15},
        )
        engineering = {
            "reframe", "sharpen", "research", "grilling", "grill-with-docs", "to-spec",
            "domain-modeling", "codebase-design", "prototype", "implement", "diagnosing-bugs",
            "tdd", "code-review", "blast-radius", "create-verification-skill",
        }
        workflow = {
            "skill-guide", "triage", "supervise",
            "sop", "handoff", "summary-in-html",
        }
        self.assertEqual({s.name for s in catalog.sources if s.plugin == "engineering"}, engineering)
        self.assertEqual({s.name for s in catalog.sources if s.plugin == "workflow"}, workflow)
        self.assertNotIn("maintenance:repo-lessons", skills)
        self.assertNotIn("workflow:long-running-task", skills)
        self.assertNotIn("workflow:orchestrate-subagents", skills)
        self.assertNotIn("workflow:long-running-task", manifest["runtimeBindings"])
        self.assertNotIn("maintenance:skill-maintainer", skills)
        self.assertIn("maintenance:writing-for-agents", skills)
        self.assertIn("engineering:blast-radius", skills)
        for name in ("reframe", "sharpen"):
            identity = f"engineering:{name}"
            with self.subTest(skill=identity):
                source = skills[identity].path
                self.assertNotIn(identity, manifest["runtimeBindings"])
                self.assertTrue((source / "NOTICE.md").is_file())
                self.assertTrue((source / "agents/openai.yaml").is_file())
        self.assertIn("engineering:create-verification-skill", skills)
        self.assertNotIn("maintenance:prune-checks", manifest["runtimeBindings"])
        self.assertNotIn("historicalIdentities", manifest)
        groups = {group["id"]: group for group in manifest["runtimeGroups"]}
        self.assertEqual(set(groups), set(manifest["runtimeBindings"].values()))
        self.assertEqual(set(groups), {"maintenance", "workflow"})
        for identity in manifest["runtimeBindings"]:
            self.assertIn(identity, skills)
            self.assertTrue(list((skills[identity].path / "scripts").glob("*.py")), identity)
        for group in groups.values():
            self.assertEqual(group["imports"], [])
            self.assertIsNone(group["requirementsLock"])
        self.assertFalse((ROOT / "runtimes/watcher").exists())
        self.assertEqual(list((ROOT / "plugins").glob("*/.codex-plugin/skill-watcher.json")), [])
        doc = skills["maintenance:doc-alignment"].path
        for resource in (
            "scripts/audit_docs.py",
            "scripts/doc_alignment/audit_repo.py",
            "scripts/doc_alignment/report.py",
            "scripts/check_planning_tree.py",
            "references/doc-audit.md",
            "config/repos.example.json",
        ):
            self.assertTrue((doc / resource).is_file(), resource)


if __name__ == "__main__":
    unittest.main()
