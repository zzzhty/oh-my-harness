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
totals are not billing measurements. These comparisons predate the revised
evidence-driven, rolling-verification wording; see the field observation below.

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

## NMD Field Observation

On 2027-01-01, an isolated Linux native Codex 0.180.0 run (GPT-6.3 Astra,
medium reasoning, standard tier) used explicit `$supervise` from
`3f467c2961ecd34f281ba5153862d71e4eb48b5f` (skill content verified
byte-for-byte) to redesign the NMD interface against public visual
references. The task preserved the existing framework, functional and
permission boundaries, and original behavioral acceptance. It ran for
approximately 490 seconds with two distinct completed native subagents
using fresh context. The [resulting NMD PR](https://github.com/zzzhty/network-monitor-and-diagnostics/pull/1)
contains the candidate and verification summary.

Before refining subsequent pages, the first visual review flagged a green
proxy icon alongside an explicitly failed path. The parent made the icon
state-dependent and rechecked the failed-state rendering; the final
screenshot shows a neutral blue icon and an explicit failure badge.
A second independent review flagged selected-node color deviation and
narrow-width wrapping; the parent corrected these and repeated the rendered
comparison. Final browser and Rust dry-run verification passed, with 47
synthetic screenshots across themes, pages and widths showing no horizontal
overflow. Native Tauri window rendering was not tested.

This is an uncontrolled field observation of the revised workflow: it
shows artifact-based stage decisions and consequential corrections in
native Codex, not a measured improvement over the earlier workflow.
The exact reviewer brief wording was not independently inspected. The
earlier NMD styling pass had a different objective and is not a control.
A matched comparison remains necessary for claims about relative quality,
drift prevention, elapsed time or cost.

## NMD Matched Task Comparison and Check Selection

A second native Codex run used OMH main `160457c` instead of the revised
bundle at `3f467c2`, from the same NMD base and reference images, model,
reasoning/tier, time limit and strong task brief. Both were sequential
single runs; the old bundle was not explicitly invoked with supervise.
Both produced independently reviewed UI candidates and passed browser
and isolated Rust serving checks. The prior bundle took 772 seconds
with three reviewers; the revised bundle took 490 seconds with two.
The prior bundle passed all 15 architecture regression tests, while the
revised bundle passed 14. The existing workflow already required the
missing regression test, independently of the direct architecture
checker. The prior bundle also caught a delayed configuration read
overwriting an unsaved edit; its regression failed against the revised
candidate. The revised candidate is smaller and closer to the reference
single-column list, but the prior candidate is closer to the reference
overview composition. Neither run establishes a causal advantage.

Borrow the separation of repository-owned check selection and exact
evidence identity from [Cookout's check contract](https://github.com/mattpocock/cookout/blob/e0e2e22a/AGENTS.md).
Do not import its check planner or delivery automation. Make the
applicable project checks and pending checks explicit in supervision;
reuse evidence only when applicable to the artifact and inputs.

A small native paired probe on 2027-01-01 compared the previous and
amended supervise instructions with identical global instructions,
fresh contexts, model, fixtures and task brief. In the first case the
checker itself passed but its negative control failed, and a native
release check was CI-only. Both arms executed and identified the failed
regression, blocked acceptance, and reported the CI-only check pending.
In the second case a documentation-only change had a verified runtime
receipt; both arms ran the docs check, checked the three recorded input
hashes and reused the runtime pass without rerunning it. Each used one
fresh independent review. Both passed both frozen decision criteria;
no incremental benefit was demonstrated in this small probe. Retain
the explicit contract wording as a localized clarification of the
observed NMD gap, not a claim of improved model behavior. No new
runner, persistent record format, required hashes or mandatory review
phase is introduced.

## Condensed Workflow Comparison

On 2027-01-02, two sequential isolated native Codex runs compared OMH
main `160457c` with the condensed bundle at `7b73520`. Both used
NMD PR head `814c450`, the same Chinese UI simplification brief,
public visual references, task budget, Astra medium/standard and
separate fresh contexts. Neither run showed evidence of loading
supervise or delegating implementation/review; each used the native
approval guardian. This compares bundles, not a single skill.

| Common acceptance evidence | Original | Condensed |
| --- | ---: | ---: |
| Desktop visible non-whitespace text reduction | 39.6% | 39.4% |
| 360px visible non-whitespace text reduction | 39.1% | 43.4% |
| Model execution elapsed (approx.) | 671 s | 559 s |
| Total tokens, including cache and guardian | 6,257,351 | 4,594,820 |
| Independent capture scenarios without horizontal overflow | 47/47 | 47/47 |

Both passed their updated browser regressions, Svelte check/build,
architecture checks and 15 architecture regression tests, whitespace,
and the independent Rust loopback byte comparison against the actual
checkout assets. The unchanged baseline browser suite stopped at
changed automatic-selection presentation assertions in both arms;
equivalent assertions and interactions were checked in the candidates.
Native desktop and live network behavior were not exercised. The
[NMD integration PR](https://github.com/zzzhty/network-monitor-and-diagnostics/pull/1)
retains B's unknown-state semantics and combines A's failure reason
labels and collapsible monitoring gaps. This single paired observation
shows no clear bundle regression on the task; it does not attribute
token savings or quality to supervise itself.

## Catalog simplification

Apply the same outcome-and-evidence principle to the remaining skill
entries: remove duplicated guidance, explanatory repetition and
unnecessary prescribed mechanics while keeping the existing invocation,
authorization, failure, verification and output contracts. Prefer
existing executable entry points and reference owners over new
frameworks, artifacts or steps. Keep already-concise skills unchanged.
No skill identity, plugin classification, runtime helper, global
instruction or test gate is changed by this pass. Static checks verify
the repository and distribution contracts, not behavioral equivalence
across models or future tasks.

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

## Global guidance compression

The subsequent pass compresses always-loaded global instructions and the
longer triage, verification-skill generation and minimality entries.
Preserve the existing global and skill ownership, invocation metadata,
authorization, check and failure contracts, command examples and
reference paths. No new runtime, check or required workflow. This is
a source-level reduction, not a new native model comparison.

## Catalog consolidation

The user identified two rarely used entries and two overlapping pairs.
Retire blast-radius (retain optional actual-interface impact evidence in
code-review) and triage (no dedicated issue-state framework); combine
reframe/sharpen into explicit-only refine-prompt and grill-with-docs into
grilling with documentation only on request. 30 → 26 entries; three
packages remain. Current inventory, native metadata, documentation and
distribution checks follow the new identities; historical upstream
review records remain unchanged. Managed refresh removes unchanged
obsolete owned files; modified or unmanaged files are protected.
No aliases, tracker writes or installed-environment changes.
