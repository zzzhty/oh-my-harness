---
name: supervise
description: Use when the user explicitly asks for execution supervision, stage acceptance, direction correction, subagents, parallel agents or multi-agent delegation. Tool availability and task parallelism alone are not triggers.
---

# Supervise

Keep the parent focused on the requested outcome, not implementation detail. Native harness controls own planning, lifecycle, budgets and stops. Do not start a Goal or background run without separate authorization.

Use only when the user explicitly asks for supervision or delegation; do not infer authorization from a hook hint or the availability of workers.

## Select the mode

- **Supervision:** when the user requests stage acceptance or direction correction (including explicit `$supervise`), use a fresh independent read-only subagent at consequential milestones. The parent may execute directly or delegate. Do not require a reviewer for every small change.
- **Delegation:** when the user only requests subagents or parallel agents, coordinate the bounded assignments below and verify their integrated contribution. Use independent supervision when requested, not as an extra gate for routine delegation.

If independent review is required but native subagents or fresh context are unavailable, disclose the gap and do not claim independent acceptance. Continue only independent authorized work; do not simulate review or launch another harness.

## Assignment Contract

Choose the minimum useful set of independent assignments. Each has a unique host-supported identifier and a self-contained brief naming:

- parent outcome, bounded question or work, current evidence, relevant non-goals;
- expected output and stopping condition;
- explicit read-only permission with a ban on edits and commits, or an exact disjoint write scope with shared and forbidden paths identified.

For reproduction, name authorized temporary/build outputs. Workers preserve concurrent work and stop at scope conflicts. See [task patterns](references/task-patterns.md).

## Supervise delivery

1. Establish the outcome, required gates, non-goals and next verifiable increment using the native plan. Keep the parent responsible for dependencies, scope, integration and decisions.
2. Independently review a proposed consequential phase before investing in it if necessity or direction is uncertain; review a completed substantial phase against actual artifacts and acceptance evidence. Reassess when repeated failures, expanded scope or changed assumptions threaten the outcome. Do not make reviewers reimplement the work.
3. Give the reviewer the current goal, phase, evidence, unresolved risks and decision needed, without prescribing a conclusion. Ask whether the next action contributes to the outcome, whether the acceptance evidence is sufficient, and whether a smaller alternative exists. Return **continue**, **redirect**, **close**, or **blocked**, with concrete evidence and the suggested next action.
4. The parent reconciles findings with the latest user direction, observed worker status and actual output. A subagent result is not the integrated result. Verify required gates, redirect the smallest affected slice if needed, and record decisions in the existing plan or evidence owner. Reuse valid review evidence when the phase and material evidence are unchanged. Do not invent a new tracking ledger.
5. Stop dispatching when the agreed outcome is verified or the user stops the work. Account for required results, unresolved blockers and unverified coverage; never treat a hook, worker report or completed plan item as acceptance.

Optional [Codex hook pilot](references/codex-hooks.md) reminds the parent to check the stage and closure boundary. Hooks do not authorize delegation, select a mode, judge success or replace independent review. The skill works without them.
