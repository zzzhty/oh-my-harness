# Workflow

Organize task execution, coordination, reusable procedures and delivery independently of engineering methods.

## Skills

- `skill-guide`: explicitly choose the smallest useful available skill, or none, after reading that skill's instructions. It does not run the chosen skill. Navigation boundaries adapted from Matt Pocock's `ask-matt` are attributed in [skills/skill-guide/NOTICE.md](skills/skill-guide/NOTICE.md).
- `long-running-task`: explicit long-task workflow with direct execution by default, a brief checkpoint and verification. Native Goal and host-native background are independent opt-ins; subagent orchestration is composed only on request. See [usage and status](skills/long-running-task/SKILL.md).
- `orchestrate-subagents`: user-requested subagent orchestration using bounded `task_name` assignments, stop conditions, and mutually exclusive write scopes. Parallelism alone is not a trigger.
- `sop`: standard operating procedures for repeatable manual, agent-executed, or automated workflows with eight core sections: trigger, inputs, execution harness, allowed actions, steps, validation, output contract, and stop conditions. Declared authorized recovery pauses dependent steps until unchanged validation passes; explicit termination, safety and permission stops take priority. Recovery is optional; add further detail only when used.
- `summary-in-html`: standalone HTML summaries (`summary`) of supplied findings or repository evidence and entry-first source-code walkthroughs (`walkthrough`). Generate image assets only on request.

- `triage`: move issues and external PRs through explicit triage states.
- `handoff`: compact authorized session evidence for another session.

## Long task migration

See [ADR 0011](../../docs/adr/0011-use-native-goals-for-long-running-tasks.md) for the current decision.

- Invoke `$long-running-task` to work directly. To use a durable native Goal, explicitly select Goal mode in that same request or use the host’s `/goal` control and tell the skill to use the existing Goal. If the host only allows manual control, invoke it yourself; the skill does not activate `/goal` automatically.
- Existing project plans and native Goal state stay intact. They are not automatically converted or treated as execution authority.
- For an OMH-managed target, preview `omh plan --operation refresh` and then use the normal managed refresh for the selected source. It prunes unchanged OMH-owned files outside the selected composition and stops on edited owned files. Manually installed copies and user files outside the receipt are not removed; inspect them separately if duplicate skills appear.
- For rollback, refresh from the previous compatible source through the same owner, after reviewing the plan. Neither refresh nor rollback updates, resumes, or clears a native Goal.

## Helper runtime

`sop` and `summary-in-html` use the `workflow` Python group.
Invoke their helpers through the owner-installed `.omh-runtime/run.sh` (POSIX)
or `run.ps1` (Windows), with the group followed by script path and argv. OMH owns
`scripts/omh_runtime.py` for environment preparation, validation and startup;
the standalone distributor is its only caller and records the target bindings.
Bindings persist across sessions. An explicit absolute `OMH_PYTHON` selects a
validated venv and invalid overrides fail without fallback.
