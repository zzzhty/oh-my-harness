from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = ROOT / "skills" / "lessons"
SKILL = SKILL_ROOT / "SKILL.md"
REPOSITORY = SKILL_ROOT / "references" / "repository.md"
README = ROOT / "README.md"


class LessonsTests(unittest.TestCase):
    def test_skill_is_explicit_and_encodes_repeated_mistakes(self) -> None:
        skill = SKILL.read_text(encoding="utf-8")
        metadata = (SKILL_ROOT / "agents" / "openai.yaml").read_text(encoding="utf-8")
        notice = (SKILL_ROOT / "NOTICE.md").read_text(encoding="utf-8")
        frontmatter = skill.split("---", 2)[1]
        body = skill.split("---", 2)[2]

        self.assertIn("explicitly invokes `lessons`", skill)
        self.assertIn("references/repository.md", body)
        repository = REPOSITORY.read_text(encoding="utf-8")
        self.assertIn("explicitly asks to encode repeated historical mistakes", repository)
        self.assertIn("Ordinary bugfixes and reviews are not a trigger", frontmatter)
        self.assertIn("current repository", body)
        self.assertIn("unless the user explicitly requests them", body)
        self.assertIn("Do not fan out across other repositories", repository)
        self.assertIn("separate occurrences of the same mistake", repository)
        self.assertIn("at least two distinct historical commits firsthand", repository)
        self.assertIn("change nothing", repository)
        self.assertIn("`Violation`", repository)
        self.assertIn("`Fix`", repository)
        self.assertIn("`Principle`", repository)
        self.assertIn("same command", repository)
        self.assertIn("may only shrink", repository)
        self.assertIn("real pre-fix code", repository)
        self.assertIn("current tree passes", repository)
        self.assertIn("agent instruction file", repository)
        self.assertLess(repository.index("**Architecture.**"), repository.index("**Types.**"))
        self.assertLess(
            repository.index("**Types.**"), repository.index("**A lint or check script.**")
        )
        self.assertLess(
            repository.index("**A lint or check script.**"), repository.index("**A test.**")
        )
        self.assertLess(
            repository.index("**A test.**"),
            repository.index("**Docs or agent instructions, last.**"),
        )
        self.assertIn("scripts/check_architecture.py", repository)
        self.assertIn("scripts/architecture_baseline.json", repository)
        self.assertIn("not required names", repository)

        self.assertNotRegex(skill + repository, r"\bgh\s")
        for banned in ("Cursor", "Cloud Agent", ".cursor/"):
            self.assertNotIn(banned, skill + repository)
        self.assertNotIn("disable-model-invocation", frontmatter)
        self.assertIn("allow_implicit_invocation: false", metadata)
        self.assertIn("$lessons", metadata)
        self.assertIn("Lauren Tan", notice)
        self.assertIn("Copyright (c) 2026 Lauren Tan", notice)
        self.assertIn("MIT License", notice)
        self.assertIn("`correct`", notice)
        self.assertIn("`lessons`", README.read_text(encoding="utf-8"))

    def test_lesson_precedes_enforcement_without_an_evidence_ledger(self) -> None:
        skill = REPOSITORY.read_text(encoding="utf-8")
        discovery = skill.split("## Find classes", 1)[1].split("## Encode", 1)[0]
        lesson = discovery.index("A single verified incident can support a lesson or proposal")
        promotion = discovery.index("Before promoting a lesson")
        self.assertLess(lesson, promotion)
        self.assertIn("not a new enforced rule", discovery[lesson:promotion])
        self.assertIn("point to it rather than restating it", discovery[lesson:promotion])
        self.assertIn(
            "do not copy the incident chronology or create an archive", discovery[lesson:promotion]
        )
        self.assertIn("at least two distinct historical commits firsthand", discovery[promotion:])

    def test_work_findings_need_neither_repository_history_nor_html(self) -> None:
        skill = SKILL.read_text(encoding="utf-8")
        self.assertIn("No repository is required", skill)
        self.assertIn("includes successful repository work", skill)
        self.assertIn("optional guidance", skill)
        self.assertIn("link to the applicable SOP or step", skill)
        self.assertIn("neither starts the procedure nor changes its requirements", skill)
        self.assertIn("including changes to agent instructions", skill)
        self.assertIn("cannot count as a verified repository occurrence", skill)
        self.assertIn("no authority to change rules or add checks", skill)
        self.assertIn("Return concise text by default", skill)
        self.assertIn("Only for requested HTML, load `workflow:summary-in-html`", skill)
        self.assertIn("select `summary`", skill)

    def test_history_is_a_discovery_gate_not_a_persistent_rule_payload(self) -> None:
        skill = REPOSITORY.read_text(encoding="utf-8")
        discovery = skill.split("## Find classes", 1)[1].split("## Encode", 1)[0]
        output = skill.split("## Rules a check must carry", 1)[1].split("## Report", 1)[0]
        report = skill.split("## Report", 1)[1]
        self.assertIn("separate occurrences of the same mistake", discovery)
        self.assertIn("Other evidence can help", discovery)
        self.assertIn("does not replace them", discovery)
        self.assertIn("do not add a rule for it", discovery)
        self.assertIn("`Principle` explains why the rule exists", output)
        self.assertIn("do not include the supporting commits in check output", output)
        self.assertIn("historical evidence, commit IDs, or commit links in `AGENTS.md`", output)
        self.assertNotIn("Every rule cites", output)
        self.assertNotIn("includes the two commit ids", output)
        self.assertIn("may cite the two supporting commits in the one-time change report", report)
        self.assertIn("no persistent evidence record is required", report)


if __name__ == "__main__":
    unittest.main()
