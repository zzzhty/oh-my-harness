from __future__ import annotations

import unittest
from pathlib import Path


WORKFLOW_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = WORKFLOW_ROOT.parents[1]
SUPERVISE_ROOT = WORKFLOW_ROOT / "skills" / "supervise"
SUMMARY_ROOT = WORKFLOW_ROOT / "skills" / "summary-in-html"
SOP_ROOT = WORKFLOW_ROOT / "skills" / "sop"
OPTIMIZE_PROMPT_ROOT = REPO_ROOT / "plugins/maintenance/skills/optimize-prompt"


def skill_description(skill_file: Path) -> str:
    for line in skill_file.read_text(encoding="utf-8").splitlines():
        if line.startswith("description:"):
            return line.split(":", 1)[1].strip()
    raise AssertionError(f"description missing: {skill_file}")


class InvocationContractTests(unittest.TestCase):
    def test_summary_trigger_covers_reference_and_walkthrough_modes(self) -> None:
        description = skill_description(SUMMARY_ROOT / "SKILL.md")
        metadata = (SUMMARY_ROOT / "agents" / "openai.yaml").read_text(encoding="utf-8")

        self.assertIn("HTML summary of supplied findings", description)
        self.assertIn("HTML summary of supplied findings", metadata)
        self.assertIn("developer reference", description)
        self.assertIn("source-code walkthrough", description)
        self.assertIn("step-by-step code handoffs", description)
        self.assertIn("real entry points", description)
        self.assertIn("summaries and source-code walkthroughs", metadata)
        self.assertIn("summary or entry-first source-code walkthrough", metadata)

    def test_supervise_trigger_is_scoped_to_user_requested_supervision_or_delegation(self) -> None:
        description = skill_description(SUPERVISE_ROOT / "SKILL.md")
        metadata = (SUPERVISE_ROOT / "agents" / "openai.yaml").read_text(encoding="utf-8")

        self.assertIn("explicitly asks", description)
        self.assertIn("subagents", description)
        self.assertIn("parallel agents", description)
        self.assertIn("tool availability", description.lower())
        self.assertNotIn("PR review", description)
        self.assertNotIn("architecture review", description)
        self.assertNotIn("debugging", description)
        self.assertNotIn("migration", description)
        self.assertNotIn("allow_implicit_invocation: false", metadata)
        self.assertIn("user-requested subagents", metadata)
        self.assertIn("execution supervision", description)
        self.assertIn("stage acceptance", description)
        self.assertIn("bounded assignments", metadata)
        self.assertIn("prompt-declared permissions", metadata)

    def test_summary_document_types_have_distinct_authoring_routes(self) -> None:
        skill = (SUMMARY_ROOT / "SKILL.md").read_text(encoding="utf-8")
        common = skill.split("## Common Evidence Inventory", 1)[1].split(
            "## Document-Type Routing", 1
        )[0]
        routing = skill.split("## Document-Type Routing", 1)[1].split(
            "## Shared Artifact Steps", 1
        )[0]
        summary_route = next(line for line in routing.splitlines() if "For every `summary`" in line)
        walkthrough_route = next(
            line for line in routing.splitlines() if "For `walkthrough`" in line
        )

        self.assertIn("use only that material and skip repository discovery", common)
        self.assertLess(
            common.index("Never inventory private records"),
            common.index("collect_summary_inputs.py"),
        )
        self.assertIn("collect_summary_inputs.py", common)
        self.assertIn("source-of-truth status", common)
        self.assertNotIn("chapter_contract.md", common)
        self.assertNotIn("walkthrough_contract.md", common)
        self.assertNotIn("complete caller", common)

        self.assertIn("references/chapter_contract.md", summary_route)
        self.assertIn("every `summary`", summary_route)
        self.assertNotIn("walkthrough_contract.md", summary_route)

        self.assertIn("references/walkthrough_contract.md", walkthrough_route)
        self.assertIn("complete caller, handoff, and return route", walkthrough_route)
        self.assertNotIn("chapter_contract.md", walkthrough_route)

    def test_requested_visuals_are_prepared_before_rendering(self) -> None:
        skill = (SUMMARY_ROOT / "SKILL.md").read_text(encoding="utf-8")
        steps = skill.split("## Shared Artifact Steps", 1)[1].split("## Completion", 1)[0]
        visuals = steps.index("references/visual_asset_contract.md")
        render = steps.index("scripts/render_summary_html.py")
        self.assertLess(visuals, render)
        # The checker only sees images already referenced by the HTML.
        post_render = steps[render : steps.index("scripts/check_summary_html.py")]
        self.assertIn("each requested visual", post_render)
        self.assertIn("alt text and caption", post_render)

    def test_optimize_prompt_uses_authorized_evaluators_without_cross_invocation(self) -> None:
        optimize_prompt = (
            REPO_ROOT / "plugins/maintenance/skills/optimize-prompt" / "SKILL.md"
        ).read_text(encoding="utf-8")

        self.assertIn("active environment or plan authorizes delegation", optimize_prompt)
        self.assertIn("does not invoke `supervise`", optimize_prompt)
        self.assertNotIn("current environment exposes subagent tools", optimize_prompt)

    def test_companion_skills_do_not_switch_to_retired_wrapper(self) -> None:
        for skill_file in (SOP_ROOT / "SKILL.md", OPTIMIZE_PROMPT_ROOT / "SKILL.md"):
            with self.subTest(skill_file=skill_file):
                text = skill_file.read_text(encoding="utf-8")
                self.assertNotIn("long-running-task", text)
                self.assertIn("native Goal or detached execution requires explicit selection and support", text)

    def test_sop_exposes_non_executing_modes_and_scopes_maintenance_to_authoring(self) -> None:
        description = skill_description(SOP_ROOT / "SKILL.md").lower()
        metadata = (SOP_ROOT / "agents" / "openai.yaml").read_text(encoding="utf-8").lower()
        for mode in ("validate", "explain", "dry-run"):
            self.assertIn(mode, description)
            self.assertIn(mode, metadata)

        skill = (SOP_ROOT / "SKILL.md").read_text(encoding="utf-8")
        before, rest = skill.split("## Create Or Update", 1)
        authoring, after = rest.split("## Execute", 1)
        reference = "references/maintenance.md"
        self.assertIn(reference, authoring)
        self.assertNotIn(reference, before + after)
        self.assertTrue((SOP_ROOT / reference).is_file())

    def test_sop_execute_branch_requires_ready_gate_before_actions(self) -> None:
        skill = (SOP_ROOT / "SKILL.md").read_text(encoding="utf-8")
        execute = skill.split("## Execute", 1)[1].split("## Completion", 1)[0]

        gate = execute.index("check_sop_ready.py <sop-file>")
        first_action = execute.index("Follow the declared steps")
        self.assertLess(gate, first_action)
        self.assertIn("without `--allow-draft`", execute)
        self.assertIn("confirm the top-level status is `Ready`", execute)
        self.assertIn("If the SOP is `Draft` or the check fails, do not execute it", execute)

        modes = skill.split("## Select The Mode", 1)[1].split("## Create Or Update", 1)[0]
        validate = next(line for line in modes.splitlines() if "**Validate:**" in line)
        self.assertIn("read-only", validate)
        self.assertIn("#document-checks", validate)
        checks = skill.split("## Document Checks", 1)[1].split("## Execute", 1)[0]
        self.assertIn("check_sop_ready.py", checks)
        self.assertIn("--allow-draft", checks)
        self.assertIn("check_sop_links.py", checks)
        explain = modes.split("**Explain:**", 1)[1].split("**Dry-run:**", 1)[0]
        preview = modes.split("**Dry-run:**", 1)[1].split("**Execute:**", 1)[0]
        self.assertIn("unfinished `Draft`", explain)
        self.assertIn("without running its steps", explain)
        self.assertIn("authorized, non-mutating inspection", preview)
        self.assertIn("inspecting their actual behavior and permissions", preview)
        self.assertIn("Draft may be previewed but cannot authorize execution", preview)
        update = skill.split("## Create Or Update", 1)[1].split("## Execute", 1)[0]
        self.assertIn("Update an existing SOP in place, preserving unrelated content", update)

    def test_broad_review_authority_and_orchestration_invocation_are_separate(self) -> None:
        global_guidance = (REPO_ROOT / "agents" / "global-instructions.md").read_text(
            encoding="utf-8"
        )
        support_note = (REPO_ROOT / "agents" / "operating-principles.md").read_text(
            encoding="utf-8"
        )

        self.assertIn("Broad read-only review requests", global_guidance)
        self.assertIn("does not invoke `$supervise`", global_guidance)
        self.assertIn("`agents/global-instructions.md` owns global authority", support_note)
        self.assertIn("does not invoke `$supervise` by itself", support_note)


if __name__ == "__main__":
    unittest.main()
