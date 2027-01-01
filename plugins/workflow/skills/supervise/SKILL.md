---
name: supervise
description: Use when the user explicitly asks for execution supervision, stage acceptance, direction correction, subagents, parallel agents or multi-agent delegation. Tool availability and task parallelism alone are not triggers.
---

# Supervise

Keep the parent focused on the requested outcome, not implementation detail. Native harness controls own the execution plan, lifecycle, budgets and stops. Do not start a Goal or background run without separate authorization.

Use only when the user explicitly asks for supervision or delegation; do not infer authorization from task length or the availability of workers.

## Select the mode

- **Supervision:** when the user requests stage acceptance or direction correction (including explicit `$supervise`), separate planning, progress monitoring and acceptance using independent native subagents. The parent may execute directly or delegate. Apply the roles at meaningful stages, not every small change.
- **Delegation:** when the user only requests subagents or parallel agents, coordinate the bounded assignments below and verify their integrated contribution. Use independent supervision when requested, not as an extra gate for routine delegation.

If required independent roles cannot run with native subagents or fresh context, disclose the missing role coverage and do not claim independent acceptance. Continue only independent authorized work; do not simulate review or launch another harness.

## Assignment Contract

Choose the minimum useful set of independent assignments. Each has a unique host-supported identifier and a self-contained brief naming:

- parent outcome, bounded question or work, current evidence, relevant non-goals;
- expected output and stopping condition;
- explicit read-only permission with a ban on edits and commits, or an exact disjoint write scope with shared and forbidden paths identified.

For reproduction, name authorized temporary/build outputs. Workers preserve concurrent work and stop at scope conflicts. See [task patterns](references/task-patterns.md).

## Supervision Roles

Instantiate these roles as distinct native subagents using self-contained briefs, not fixed custom-agent presets or the parent's own role-play. Keep supervision separate from implementation; all three assignments are read-only and propose record updates for the parent to integrate. Use fresh independent contexts rather than relabeling an implementation worker. Roles can be invoked on demand; they need not stay resident.

| Role | Responsibility | Output |
| --- | --- | --- |
| Planner | Translate the user's outcome and non-goals into meaningful stages, dependencies and the next verifiable increment. Challenge unnecessary stages and replan when evidence or direction changes. | Stage plan, proposed scope changes and next step. |
| Monitor | Compare actual artifacts, observed status and evidence with the current plan and outcome. Detect drift, blockers, repeated failure and unnecessary detail; recommend a smaller next action when appropriate. | Progress delta, evidence references and any recommended redirection. |
| Verifier | Independently establish or review observable acceptance criteria before work; later inspect the exact delivered artifact against the agreed criteria. Do not implement the work or rely on the worker's verdict. | Criteria before execution; pass, fail or unverified with evidence afterward. |

Reuse the existing native plan, specification and evidence owners. For work spanning contexts, make the goal, non-goals, stage plan, acceptance criteria, current state/evidence and next step or blocker inspectable by all roles. They may share one record or existing documents (such as PLAN, ACCEPTANCE and PROGRESS); do not require three files, parallel ledgers or a new state system. The parent keeps the authoritative records current and resolves conflicting proposals.

## Supervise delivery

1. Have the Planner propose meaningful stages; the parent reconciles them with current user direction and native planning. Have the Verifier independently review or establish each stage's observable acceptance criteria before dependent work begins. Freeze the agreed criteria and give the implementer, Monitor and Verifier the same references. Reuse sufficient existing criteria instead of inventing new gates.
2. Execute the agreed increment. At meaningful checkpoints or when scope, assumptions or repeated failures threaten the outcome, obtain the Monitor's independent progress assessment from actual evidence. Do not require continuous polling, reviewers for routine edits or plan-tool calls merely to trigger supervision.
3. At a substantive stage boundary, obtain the Verifier's independent judgment against the frozen criteria, with the exact artifact/revision and relevant evidence. Check delivered behavior and realistic boundary cases, not plan completion or worker claims. Distinguish missing required acceptance from optional robustness improvements; do not expand scope for the latter. Do not lower criteria after implementation to claim success. If criteria genuinely need revision, record the reason and authorized change, tell the affected roles, and revalidate only affected evidence.
4. The parent reconciles findings and determines **continue**, **redirect**, **close**, or **blocked**. A subagent result is not the integrated result. Redirect the smallest affected slice, and ask the Planner to revise remaining stages when necessary. Keep the roles independent: the Monitor cannot approve acceptance, the Verifier cannot silently change scope, and no implementer validates its own work as independent acceptance. Reuse valid evidence for unchanged criteria and artifacts; invoke fresh independent contexts when material decisions or coverage require them, not on a fixed dispatch quota.
5. Stop dispatching when the agreed outcome is verified or the user stops the work. Account for required results, unresolved blockers and unverified coverage; never treat a worker report or completed plan item as acceptance. Report any unverified required result as such.
