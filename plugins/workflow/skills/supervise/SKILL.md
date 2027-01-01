---
name: supervise
description: Use when the user explicitly asks for execution supervision, stage acceptance, direction correction, subagents, parallel agents or multi-agent delegation. Tool availability and task parallelism alone are not triggers.
---

# Supervise

Keep the parent focused on the requested outcome, not implementation detail. Native harness controls own the execution plan, lifecycle, budgets and stops. Do not start a Goal or background run without separate authorization.

Use only when the user explicitly asks for supervision or delegation; do not infer authorization from task length or the availability of workers.

## Select the mode

- **Supervision:** when the user requests stage acceptance or direction correction (including explicit `$supervise`), advance through verifiable increments. Use fresh independent read-only subagents where judgment could change a consequential decision or acceptance outcome. The parent may execute directly or delegate; do not require fixed roles or reviewers for every edit.
- **Delegation:** when the user only requests subagents or parallel agents, coordinate the bounded assignments below and verify their integrated contribution. Use independent supervision when requested, not as an extra gate for routine delegation.

If required independent review cannot run with native subagents or fresh context, disclose the missing coverage and do not claim independent acceptance. Continue only independent authorized work; do not simulate review or launch another harness.

## Assignment Contract

Choose the minimum useful set of independent assignments. Each has a unique host-supported identifier and a self-contained brief naming:

- parent outcome, bounded question or work, current evidence, relevant non-goals;
- expected output and stopping condition;
- explicit read-only permission with a ban on edits and commits, or an exact disjoint write scope with shared and forbidden paths identified.

For reproduction, name authorized temporary/build outputs. Workers preserve concurrent work and stop at scope conflicts. See [task patterns](references/task-patterns.md).

## Core principles

- **Progressive disclosure:** keep the overall outcome, known constraints, dependencies and consequential unknowns visible. Detail only the current decision and next useful increment; defer implementation detail for later stages until relevant evidence exists. Do not hide known risks or invent certainty.
- **Rolling verification:** establish observable criteria for the current increment before work, check its actual artifact or evidence before dependent work, and refine unresolved future criteria as learning progresses. Preserve agreed requirements, reuse still-valid evidence and verify the integrated outcome at closure.

## Supervise delivery

1. **Define.** Anchor the work to the requested outcome and non-goals. Identify the next independently verifiable increment, its dependencies, permitted scope, intended artifact or evidence, and acceptance method. Prefer the smallest increment that advances the goal or resolves a consequential unknown. Establish observable criteria and any needed baseline or verification driver before the affected work. Derive applicable checks from the owning repository’s instructions, actual CI steps and test entrypoints, including checks of the checkers; task examples are not an exhaustive acceptance contract. For exploration, fix the decision to inform, smallest credible evidence and stopping bound before probing.
2. **Execute.** Work within that increment. Use the existing native plan, specification and evidence owners. For continuation across contexts, keep the goal, non-goals, current increment, agreed criteria, evidence and next action or blocker inspectable. Share the same criteria and artifact references with implementers and reviewers. Do not require new files, fixed roles, continuous polling or plan-tool calls.
3. **Verify.** Check the actual delivered artifact or observation against the agreed criteria. Prefer existing executable checks and behavior-level evidence to self-reports, plan completion or proxy checks. Use the repository’s check selector when available; otherwise select by changed behavior and its dependencies. Distinguish fresh results, evidence still valid for the actual artifact and inputs, inapplicable checks with reasons, and pending or unverified checks (including CI-only checks). A green checker is not proof its regression suite ran; a green branch is not proof of a changed tree. A valid negative exploration result can rule out a choice; a valid inconclusive result can complete the probe without justifying a dependent commitment. Distinguish both from an incomplete or invalid probe. Record what the evidence supports, not what was hoped for.
4. **Decide.** Advance dependent work only when the required evidence supports it. At consequential phase decisions, stage acceptance gaps, scope changes or stalled progress, examine the premise and use a fresh independent read-only review when it could change the decision or acceptance outcome. Do not substitute a worker who implemented the artifact for an independent reviewer. Provide the original outcome, exact artifact/revision, evidence, applicable criteria and unresolved question without suggesting a verdict. Ask whether a smaller next action is sufficient. Distinguish required gaps from optional improvements; do not expand scope for the latter. The parent decides **continue**, **redirect**, **close**, or **blocked**, and integrates the smallest affected correction. A subagent result is not the integrated result.
5. **Reassess and close.** Refine unresolved future criteria from findings, preserving the agreed goal and established requirements. Do not relax criteria to declare success; record the reason for justified changes under current authority, communicate updated criteria to affected participants, and revalidate affected evidence only. Reuse valid results; turn recurring, mechanically detectable failures into proportionate checks when warranted and authorized. Stop on verified overall delivery or the user's stop. Verify the integrated outcome against the applicable repository contract, not merely the sum of completed stages. A required failed or unverified check blocks acceptance of that outcome; disclose the remaining checks without claiming a pass. Do not rerun unaffected or equivalent checks solely for ceremony.
