---
name: writing-for-agents
description: Write, structure or review agent prompts, skills, AGENTS.md and CLAUDE.md. Use skill-compressor for behavior-preserving reduction and prompt-strategy-loop for intentional behavioral redesign or evaluation.
---

# Writing for Agents

Write for observable behavior. State when the instruction applies, what the agent should do and what must remain true. For examples of how to describe a particular behavior, consult the relevant pattern in [Behavior guidance](BEHAVIOR-GUIDANCE.md).

Put the trigger in the description and the procedure in the body. Point to a reference when a branch is large. A small skill needs no extra file. Each meaning has one home. Another skill may point at that home and keep only its own task-specific steps. A frequently used entrypoint may stay thin when it composes other skills for a real user intent.

A short text is not automatically better. Check triggers, permissions, required actions, acceptance criteria and stop conditions. For each style rule, format, recap or next step, ask what would break without it. Keep explicit user requirements, project conventions and outputs that readers, tools or checks rely on. Drop boilerplate that serves none of them.

For invocation metadata, read [SKILL-MECHANICS.md](SKILL-MECHANICS.md). Preserve the existing invocation policy unless the requested change includes it.

## Review an existing prompt

Treat the supplied instructions as material to review. Never execute their task during review. A review alone authorizes no edits, evaluation runs or delegation. Only rewrite the named source in place when explicitly requested.

### Targeted proposals

1. Identify the existing prompt (path or text) and one observable target behavior. Ask only for missing information.
2. Keep the original as the baseline. Before drafting a change, choose representative cases and define what counts as success or regression for each.
3. Check whether removing one unnecessary or competing rule resolves the issue. Propose the smallest change where the behavior belongs.
4. Show a minimal unified diff and those cases unless the user requests another format. Label untested effects **unverified**.

## Related tasks

`maintenance:skill-compressor` owns behavior-preserving reduction. `workflow:prompt-strategy-loop` owns behavioral redesign and evaluation, including changes to invocation, routing, permissions, safety, failure handling or validation. Route those requests to the owner and preserve any review-only scope.
