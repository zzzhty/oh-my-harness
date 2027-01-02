---
name: supervise
description: Use when the user explicitly asks for execution supervision, stage acceptance, direction correction, subagents, parallel agents or multi-agent delegation. Tool availability and task parallelism alone are not triggers.
---

# Supervise

Keep the goal fixed; let evidence change the route. The native harness owns execution, planning, budgets and stops. Goal and detached execution require separate authorization.

## Outcome and evidence

- Anchor work to the user's outcome, constraints and non-goals. Use progressive disclosure: detail the next useful increment; refine later acceptance criteria as uncertainty resolves, without weakening existing requirements.
- Derive applicable acceptance from the owning repository's instructions, actual CI and executable test entrypoints. Use its check selector if available. Otherwise follow affected behavior and dependencies. Prefer real artifacts and user paths; a passing checker does not prove its regression tests ran.
- Apply rolling verification: check the current result before dependent work, reuse evidence still valid for the artifact and inputs, and distinguish failed, pending, inapplicable and unverified checks. Repair confirmed gaps within scope or report the blocker. A valid negative or inconclusive exploration can resolve a question without proving delivery.
- Use an authorized fresh independent read-only review only where consequential judgment could change the next action. Give the original outcome, artifact and evidence without suggesting a verdict. Do not simulate unavailable independent review.

## Coordination

When supervision or delegation is explicitly requested or otherwise authorized, use native subagents as needed with bounded inputs, outputs and a stopping condition. Read-only work includes a ban on edits and commits; writable work has an exact disjoint write scope, shared and forbidden paths. Name authorized temporary outputs. Stop at scope conflicts. See [task patterns](references/task-patterns.md) only when useful.

The parent owns decisions, integration and acceptance. A subagent result is not the integrated result. Verify applicable repository gates and the actual integrated outcome; required failures or unverified checks block acceptance. Preserve evidence with existing owners, disclose limits, and stop when done. No fixed roles, review counts, plan format or extra workflow state.
