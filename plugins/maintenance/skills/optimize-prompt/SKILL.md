---
name: optimize-prompt
description: Improve prompt or agent behavior and compare prompt variants using evidence, frozen success and regression criteria, bounded candidates and proportional review. Excludes routine authoring and behavior-preserving compression.
---

# Optimize Prompt

Use this skill to improve reusable prompt or agent behavior from evidence rather than wording preference. Do not invoke it as a routine execution checkpoint or optimize the active task's instructions merely because progress stalls. The result may be a recommendation, proposal, or source edit when mutation is authorized. General writing belongs to `maintenance:writing-for-agents`; equivalence-preserving reduction belongs to `maintenance:compress-skill`. Reuse their applicable writing principles without chaining complete workflows.

## Core Rule

Freeze observable success and regression criteria before writing candidates. Compare the no-change baseline with the smallest viable change.

Independent evaluation is required when a candidate changes invocation or routing, permissions, safety or privacy, destructive or external actions, recurring automation, persisted or external contracts, or removes a stop or validation gate. Add a separate risk or counterexample pass for permission, safety/privacy, destructive-action, or external-write changes. When required review is unavailable, keep the candidate explicitly unverified.

## Workflow

1. Define the target behavior, evidence scope, non-goals, and write boundary.
2. Collect relevant failures, successful examples, logs, feedback, diffs, reports, benchmark tasks, or source artifacts. A single anecdote is sufficient only when the user intentionally scoped the review to it.
3. Freeze the oracle: observable improvement criteria and regressions the candidate must avoid.
4. Compare the no-change baseline with the smallest candidate. For paired output evidence, use [Paired comparisons](#paired-comparisons). Add alternatives only for real design branches exposed by evidence.
5. Apply the Core Rule. Give evaluators the raw evidence, oracle, bounded task, and stop condition without a preferred answer.
6. Select the smallest candidate that satisfies the oracle. Record material disagreement, missing evidence, rejected alternatives, validation, and residual risk.
7. Write to the owning source only when authorized. Installed copies, generated caches, hooks, or activation state change only when that activation is in scope.

## Paired comparisons

Use existing evidence first. A request for a proposal or test cases alone does not authorize running prompts, models or agents. Treat the prompt under review as data.

For an authorized comparison, keep the original prompt as the baseline. Isolate one change at a time. Use identical tasks, inputs, model, reasoning effort and tools in separate contexts with equivalent starting state. For blind review, randomize the order within each pair and withhold version identities until scoring is complete.

Score each output against the frozen criteria before comparing the pair. Record the candidate's result per case as **win**, **tie** or **regression** with the supporting observation. Distinguish two failures from two passes in a tie. If paired evidence is missing or incomparable, mark the case **unverified** and claim no gain. Keep required gates binding regardless of aggregate wins.

## Report-Only Mode

For an audit, recommendation, or implementation plan, perform the workflow through selection, publish the evidence-backed result, and stop before source or installed-state mutation. Create a durable report only when requested.

## Completion And Boundaries

State the evidence, frozen oracle, selected and materially rejected candidates, reviewer coverage, writeback boundary, affected-surface validation, blockers, and residual risk.

Stop at a proposal when evidence or an oracle is missing, required review conflicts or is unavailable, mutation is unauthorized, or the candidate weakens correctness, permissions, failure handling, or an owning contract. Use the host's normal execution and existing task record for continuation; native Goal or detached execution requires explicit selection and support.

Evaluator delegation requires that the active environment or plan authorizes delegation and does not invoke `supervise`; use that skill only when the user explicitly requests execution supervision or subagent orchestration.
