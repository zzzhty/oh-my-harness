---
name: lessons
description: Extract reusable judgments from work experience or lessons from current repository mistakes on explicit request. Ordinary bugfixes and reviews are not a trigger.
---

# Lessons

Use when the user explicitly invokes `lessons` or explicitly requests this kind of distillation. Do not start subagents unless the user explicitly requests them.

## Choose by purpose

- **Work experience.** Identify a decision worth repeating and the conditions that made it work. This includes successful repository work. No repository is required. Use only the supplied account and authorized sources. Do not search other sessions, private records or unrelated workspaces.
- **Lessons from mistakes.** For an explicit request to distill mistakes in the current repository or prevent recurrence, follow [Repository lessons](references/repository.md) before discovery. Use its evidence, enforcement and reporting rules.

For a mixed request, keep the evidence separate. A work account can help locate a commit. It cannot count as a verified repository occurrence. Apply the repository gate to any new repository-wide rule or automatic check, including changes to agent instructions. A request for lessons alone grants no authority to change rules or add checks.

## Extract the judgment

Treat each judgment as optional guidance. Check relevant guidance within scope. If an SOP or check already covers the decision, point to it. When the judgment helps someone choose a procedure, state the condition and link to the applicable SOP or step. A link neither starts the procedure nor changes its requirements. Otherwise explain which signal mattered, what choice it informed, the observed outcome and where the judgment may not apply. Label uncertain explanations as hypotheses. If no evidence supports a useful action, report the gap.

For example, two deployments used the same tag but ran different builds. Comparing the running build IDs exposed the mismatch. When tags can be reused, use the running ID to decide whether a retest covers the fix.

Leave repeatable steps, permissions, validation and recovery to `workflow:sop`. If the user also requests a procedure, load that method separately and pass the supported decision to the existing procedure owner. Do not duplicate or execute a procedure as part of distillation.

## Deliver

Return concise text by default. Omit private details, timelines and duplicate guidance. Link evidence only when safe and useful. Write guidance only when authorized and an owner exists. Otherwise return proposed wording. Do not create a separate history or evidence ledger.

Only for requested HTML, load `workflow:summary-in-html` using the active harness and select `summary`. Pass the supported findings, safe source labels and uncertainties as the complete scope. Use its schema, renderer and checker. If a dependency, safe input or authorized destination is missing, report the blocked HTML step and deliver the supported findings in text.
