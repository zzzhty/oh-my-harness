"""Matt catalog cleanup keeps constraints and drops retired entrypoints."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import repo_skill_catalog  # noqa: E402


MATT = ROOT / "plugins/engineering/skills"
DESIGN = MATT / "codebase-design"


class MattSkillCleanupTests(unittest.TestCase):
    def test_matt_replacements_and_retired_entries(self) -> None:
        catalog = repo_skill_catalog.load_repo_skill_catalog(ROOT)
        matt = {s.name for s in catalog.sources if s.plugin == "engineering"}
        self.assertNotIn("teach", catalog.by_name)
        self.assertFalse((MATT / "teach").exists())
        self.assertNotIn("grill-me", matt)
        self.assertNotIn("improve-codebase-architecture", matt)
        self.assertIn("grilling", matt)
        self.assertNotIn("grill-with-docs", matt)
        self.assertIn("codebase-design", matt)
        self.assertFalse((MATT / "grill-me").exists())
        self.assertFalse((MATT / "improve-codebase-architecture").exists())

    def test_grilling_keeps_its_method_and_one_imported_boundary(self) -> None:
        text = (MATT / "grilling/SKILL.md").read_text(encoding="utf-8")
        for kept in (
            "design tree",
            "A reply settles only the stated decision, not unrelated permissions.",
            "do not add a second blanket confirmation",
            "A request to discuss remains a discussion.",
        ):
            self.assertIn(kept, text)
        self.assertEqual(
            text.count("A working directory by itself does not call for glossary or ADR writes."), 1
        )
        self.assertNotIn("grill-me", text)

    def test_architecture_review_is_explicit_and_not_a_vocabulary_load(self) -> None:
        skill = (DESIGN / "SKILL.md").read_text(encoding="utf-8")
        review = (DESIGN / "ARCHITECTURE-REVIEW.md").read_text(encoding="utf-8")
        report = (DESIGN / "HTML-REPORT.md").read_text(encoding="utf-8")
        self.assertIn("does not start that review", skill)
        self.assertIn("ARCHITECTURE-REVIEW.md", skill)
        self.assertIn("does not start this review", review)
        self.assertIn("The review ends as a proposal.", review)
        self.assertIn("does not start implementation", review)
        self.assertIn("not a completion gate", review)
        self.assertIn("[MIT license](LICENSE)", review)
        self.assertEqual((DESIGN / "LICENSE").read_bytes(), (ROOT / "docs/upstream/mattpocock/LICENSE").read_bytes())
        self.assertIn("<!doctype html>", report)
        self.assertIn("workflow:summary-in-html", report)
        self.assertIn("completed review as supplied findings", report)
        self.assertIn("The shared report skill or its required runtime is unavailable", report)
        self.assertIn("an unsafe destination or denied permission still stops delivery", report)
        self.assertIn("not as a separately shipped style library", report)
        self.assertNotIn("disable-model-invocation", skill.split("---", 2)[1])

    def test_compressed_entries_keep_their_constraints(self) -> None:
        docs = (MATT / "grilling/SKILL.md").read_text(encoding="utf-8")
        spec = (MATT / "to-spec/SKILL.md").read_text(encoding="utf-8")
        implement = (MATT / "implement/SKILL.md").read_text(encoding="utf-8")
        research = (MATT / "research/SKILL.md").read_text(encoding="utf-8")
        handoff = (ROOT / "plugins/workflow/skills/handoff/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("name: grilling", docs)
        self.assertNotIn("disable-model-invocation", docs.split("---", 2)[1])
        self.assertIn("When the user also requests documentation of confirmed decisions", docs)
        self.assertIn("`domain-modeling`", docs)
        self.assertNotIn("to-spec", docs)
        self.assertIn("do not restart an interview", spec)
        self.assertIn("only when separately authorized", spec)
        self.assertIn("unattended implementation", spec)
        self.assertNotIn("**Problem and outcome:**", spec)
        self.assertIn("does not authorize tracker setup", implement)
        self.assertIn("Record the starting commit", implement)
        self.assertIn("does not review uncommitted work", implement)
        self.assertIn("explicitly requires test-first", implement)
        self.assertIn("without automatically loading `tdd`", implement)
        self.assertIn("Fix actionable findings within scope, verify the fixes", implement)
        self.assertIn("report unresolved findings or verification limits", implement)
        self.assertIn(
            "If staging or committing is authorized, select only verified task changes", implement
        )
        self.assertIn("primary sources", research)
        self.assertIn("inference", research)
        self.assertIn("source links", research)
        self.assertIn("existing document owner", research)
        self.assertNotIn("disable-model-invocation", research)
        self.assertIn("$TMPDIR", handoff)
        self.assertIn("Redact secrets", handoff)
        self.assertIn("does not by itself require one", handoff)
