# Workflow

Organize task execution, coordination, reusable procedures and delivery independently of engineering methods.

## Skills

- `skill-guide`: explicitly choose the smallest useful available skill, or none, after reading that skill's instructions. It does not run the chosen skill. Navigation boundaries adapted from Matt Pocock's `ask-matt` are attributed in [skills/skill-guide/NOTICE.md](skills/skill-guide/NOTICE.md).
- `supervise`: evidence-driven increments, rolling acceptance and independent direction review; also coordinates explicitly requested subagents with bounded assignments and disjoint write scopes.
- `sop`: standard operating procedures for repeatable manual, agent-executed, or automated workflows with eight core sections: trigger, inputs, execution harness, allowed actions, steps, validation, output contract, and stop conditions. Declared authorized recovery pauses dependent steps until unchanged validation passes; explicit termination, safety and permission stops take priority. Recovery is optional; add further detail only when used.
- `summary-in-html`: standalone HTML summaries (`summary`) of supplied findings or repository evidence and entry-first source-code walkthroughs (`walkthrough`). Generate image assets only on request.

- `handoff`: compact authorized session evidence for another session.

## Long task migration

See [ADR 0011](../../docs/adr/0011-use-native-goals-for-long-running-tasks.md) for the current decision.

- The former `long-running-task` and `orchestrate-subagents` entrypoints are retired in favor of native execution and `supervise`. Ordinary execution judgment stays in the [global instructions](../../agents/global-instructions.md#execution-focus); no compatibility aliases are installed. Update external skill references explicitly.
- Existing project plans and native Goal state stay intact. They are not automatically converted or treated as execution authority.
- For an OMH-managed target, preview `omh plan --operation refresh` and then use the normal managed refresh for the selected source. It prunes unchanged OMH-owned files outside the selected composition and stops on edited owned files. Manually installed copies and user files outside the receipt are not removed; inspect them separately if duplicate skills appear.
- For rollback, refresh from the previous compatible source through the same owner, after reviewing the plan. Neither refresh nor rollback updates, resumes, or clears a native Goal.

Supervision does not require an agent hook or a plan-tool event. See the [native comparison](../../docs/todo/subagent-orchestration-follow-up.md#native-comparison) for the evidence and limits.

## Helper runtime

`sop` and `summary-in-html` use the `workflow` Python group.
Invoke their helpers through the owner-installed `.omh-runtime/run.sh` (POSIX)
or `run.ps1` (Windows), with the group followed by script path and argv. OMH owns
`scripts/omh_runtime.py` for environment preparation, validation and startup;
the standalone distributor is its only caller and records the target bindings.
Bindings persist across sessions. An explicit absolute `OMH_PYTHON` selects a
validated venv and invalid overrides fail without fallback.

## Catalog consolidation

`reframe` and `sharpen` are replaced by `engineering:refine-prompt`.
Use `engineering:grilling` for discussion and request documentation when needed.
Explicit change-impact analysis belongs to `engineering:code-review`;
`blast-radius` and tracker-specific `triage` are retired. No aliases are
installed. Apply the managed refresh/rollback procedure above; update external
references deliberately. No tracker labels, issues, or project plans are changed.
