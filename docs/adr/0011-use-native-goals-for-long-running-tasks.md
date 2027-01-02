# ADR 0011: Use native execution and supervise outcomes

Status: Accepted.

## Decision

The harness owns planning, Goal lifecycle, background execution, scheduling, state, budgets and stops. OMH supplies [execution focus and host evidence rules](../../agents/global-instructions.md#execution-focus) across ordinary and sustained work. The dedicated long-task wrapper is retired. Direct execution remains the default; native Goal, detached background work and delegation require their respective authorization. Plans and checkpoints are evidence, not execution authority.

[Supervise](../../plugins/workflow/skills/supervise/SKILL.md) consolidates the previous long-task and orchestration entrypoints into stage acceptance, independent direction review and bounded assignments. The parent applies progressive disclosure and rolling verification: detail the next useful increment, advance on actual evidence, and refine unresolved future criteria as knowledge develops. Exploration can yield negative or inconclusive evidence without authorizing dependent delivery. Use independent native subagents selectively for consequential judgments and acceptance gaps. The parent owns decisions, integration and authoritative records; the skill neither schedules work nor maintains a second plan. No fixed roles, custom-agent presets or mandatory document layout. Supervision is explicitly requested and selective; it does not depend on a native plan-tool event. The [native comparison](../todo/subagent-orchestration-follow-up.md#native-comparison) supports independent acceptance review but did not establish a benefit from the advisory hook, so no agent hook is shipped. [Prompt optimization](../../plugins/maintenance/skills/optimize-prompt/SKILL.md) remains a separate evidence-based method for reusable strategy changes.

## Compatibility

[Migration and rollback](../../plugins/workflow/README.md#long-task-migration) distinguish managed files from manually installed copies. Upgrades leave project documents and native Goal state untouched and transfer no authority. Preserve the original ADR identifier; earlier decisions remain in Git.
