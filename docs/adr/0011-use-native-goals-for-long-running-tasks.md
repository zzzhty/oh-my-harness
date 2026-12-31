# ADR 0011: Use native execution and supervise outcomes

Status: Accepted.

## Decision

The harness owns planning, Goal lifecycle, background execution, scheduling, state, budgets and stops. OMH supplies [execution focus and host evidence rules](../../agents/global-instructions.md#execution-focus) across ordinary and sustained work. The dedicated long-task wrapper is retired. Direct execution remains the default; native Goal, detached background work and delegation require their respective authorization. Plans and checkpoints are evidence, not execution authority.

[Subagent supervision](../../plugins/workflow/skills/orchestrate-subagents/SKILL.md) owns bounded assignments and parent integration, not scheduling or a second plan. [Prompt optimization](../../plugins/maintenance/skills/optimize-prompt/SKILL.md) remains a separate evidence-based method for reusable strategy changes.

## Compatibility

[Migration and rollback](../../plugins/workflow/README.md#long-task-migration) distinguish managed files from manually installed copies. Upgrades leave project documents and native Goal state untouched and transfer no authority. Preserve the original ADR identifier; earlier decisions remain in Git.
