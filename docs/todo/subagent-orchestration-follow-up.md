# Subagent Orchestration Follow-Up

`agents/global-instructions.md` owns global delegation authority and failure consequences, root `AGENTS.md` owns repository-local routing, `agents/operating-principles.md` maps Codex support paths and assignment permissions, and `workflow:supervise` owns outcome supervision and bounded assignments. This note tracks only evidence-driven improvements to this workflow.

## Native Comparison

On 2026-12-31, two isolated comparisons ran on Linux with native Codex 0.180.0,
GPT-6.3 Astra (medium reasoning, standard tier), fixed starting revisions,
equivalent fresh workspaces, identical task requirements and tools, and two
runs per arm, ordered A1/B1/C1/C2/B2/A2. A used the candidate global
instructions alone; B added explicit `$supervise`; C added the same skill
and the opt-in advisory hook from PR #2 at
`5878a1600b5cb91e3aac5acfe8fe00d52dde0194`.
The short task repaired a course-index regression. The longer task delivered
six lessons plus an offline TypeScript CLI, navigation, quizzes, exercises,
documentation and behavior checks. No production changes were made.

The longer task had a frozen independent acceptance oracle (content and
navigation, published/draft isolation, CLI success and rejection cases,
Node tests, browser checks, build and strict TypeScript checks).
A separate seventh-lesson probe measured extensibility without changing
the original acceptance criteria.

| Long-task result | A: global only | B: supervise | C: supervise + hook |
| --- | ---: | ---: | ---: |
| Original independent acceptance | 2/2 | 2/2 | 2/2 |
| Additional lesson probe | 1/2 | 2/2 | 1/2 |
| Mean root elapsed time (s) | 300 | 295 | 272 |
| Mean total tokens, including cached input and children | 685,556 | 1,349,427 | 1,431,103 |
| Mean uncached input tokens | 38,676 | 86,855 | 95,674 |
| Mean child count | 0 | 3 | 3.5 |
| Runs with model-visible stage hook hints | n/a | n/a | 0/2 |

All six short-task runs also passed the independent oracle; the hook
emitted no model-visible stage hints in either short or long comparison.
Native hook activation and Stop were observed, but no session invoked
`update_plan`, the stage hook's required event.

Reviewers found concrete acceptance gaps: a fixed browser-navigation
assumption that failed when extending a course (B2), malformed UTF-8
silently accepted by a CLI (C1, a supplementary input case), and a missing
compiler setup step in the learner instructions (C2). Parents corrected
these findings. No major architecture drift was observed in any arm;
the experiment establishes examples of useful acceptance review, not
proof that supervision prevents drift or reduces elapsed time.
The sample is small, the extensions were supplementary, and token
totals are not billing measurements. The evidence-driven, rolling-acceptance
wording has not itself been subjected to another native model trial.

**Decision:** retain selective, explicitly requested supervision.
Advance by evidence from verifiable increments, with current criteria
agreed before work and future criteria refined when exploration reveals
new information. The workflow draws on pstack's
[figure-it-out](https://github.com/cursor/plugins/blob/main/pstack/skills/figure-it-out/SKILL.md)
and [incremental verification](https://github.com/cursor/plugins/blob/main/pstack/skills/poteto-mode/playbooks/multi-phase-plan.md)
ideas; this is a design refinement, not a result established by the
comparison. Fixed role assignments have no demonstrated advantage here.
Do not review every incremental edit or require a fixed quota of
reviewers. Keep native controls responsible for
execution. Withdraw the event-dependent hook prototype: it had no
observed incremental benefit, and forcing plan-tool calls would add a
workflow obligation unrelated to the goal. No agent hook is installed.
This does not change the independent Git attribution hooks.

## Future Scope

- Evaluate evidence-driven increments against the previous selective-review baseline: missing artifacts despite green tests block dependent work; repeated failures prompt premise checks; optional findings do not expand scope; unaffected evidence is reused; consequential judgments receive independent review. For uncertain goals, distinguish valid positive, negative and inconclusive probes from incomplete evidence, and check that final acceptance covers the integrated outcome. Measure overhead before expanding invocation or adding automation. Revisit hooks only with a reliable event and demonstrated added value.
- Collect real read-only review runs for broad PR, branch, architecture, skill, prompt, docs, and contract tasks; use the evidence to refine recipes only when a repeated failure or friction pattern exists.
- Decide whether repeated validated assignment prompts require custom-agent TOML, and document model, sandbox, availability/fallback behavior, write-conflict handling, sync validation, rollback, and parent integration before adding any preset.
- Mine Superpowers only for targeted workflow ideas such as staged implementer, specification review, and quality review, while preserving `workflow` as the owner and avoiding duplicate orchestration layers.
- Keep parent ownership of outcome, dependencies, write-scope decisions, integration, validation, and user-facing conclusions. Evaluate supervision against observed drift before adding orchestration mechanisms.

## Non-Goals

- Importing Superpowers wholesale.
- Adding custom-agent TOML before `task_name` assignments plus prompt-declared permissions prove insufficient in repeated real runs.
- Expanding read-only review authorization into implicit mutation.
- Reopening the S1 instruction ownership or entry-interface design without regression evidence.
