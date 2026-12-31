---
name: orchestrate-subagents
description: Use when the user explicitly asks for `$orchestrate-subagents`, subagents, parallel agents, or multi-agent delegation; tool availability and task parallelism alone are not triggers.
---

# Orchestrate Subagents

Use only when the user explicitly asks for this skill, subagents, parallel agents, or multi-agent delegation. Tool availability and task parallelism alone are not triggers.

## Assignment Contract

Choose the minimum useful set of independent assignments. Each assignment uses a unique identifier (such as a host-supported `task_name`) and a self-contained assignment prompt naming:

- the outcome it contributes to, bounded task, relevant context and evidence;
- expected output and stopping condition;
- explicit read-only permission with a ban on edits and commits, or an exact disjoint write scope with shared and forbidden paths identified.

Use natural prose or a short structure as needed; these facts matter, not a fixed prompt shape. For reproduction commands, name any authorized temporary/build outputs even when source is read-only. Implementation assignments preserve concurrent work and stop before edits outside their owned paths.

## Supervise delivery

1. Establish the parent outcome, required gates, non-goals and shared artifacts. Use the applicable row of [task patterns](references/task-patterns.md) to choose independently verifiable slices. Prefer the host's native controls; no fixed number of branches or reviewers is required.
2. Keep the parent focused on goals, dependencies, acceptance and the next useful slice. Let workers own implementation choices within their brief; inspect details when needed to resolve a consequential decision, integration risk or blocker. Do not duplicate their work or turn each local suggestion into a new assignment.
3. At returned results, meaningful checkpoints or changed scope, reconcile native worker status and actual output against the parent outcome. Wait for required results before integrating. A subagent result is not the integrated result. Verify scope and behavior, then integrate or redirect within authorization. If progress stalls, revisit the shared premise or decomposition rather than repeating the same brief. Do not bypass a failing required gate.
4. Account for every selected assignment and keep write scopes disjoint. Stop dispatching when the agreed outcome is verified; report any unresolved blocker or unverified coverage.
