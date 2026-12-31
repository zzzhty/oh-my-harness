# ADR 0011: Use native execution and supervise outcomes

Status: Accepted.

## Decision

The harness owns planning, Goal lifecycle, background execution, scheduling, state, budgets and stops. OMH supplies [execution focus and host evidence rules](../../agents/global-instructions.md#execution-focus) across ordinary and sustained work. The dedicated long-task wrapper is retired. Direct execution remains the default; native Goal, detached background work and delegation require their respective authorization. Plans and checkpoints are evidence, not execution authority.

[Supervise](../../plugins/workflow/skills/supervise/SKILL.md) consolidates the previous long-task and orchestration entrypoints into stage acceptance, independent direction review and bounded assignments. The parent owns integration; the skill does not schedule work or maintain a second plan. The optional [Codex pilot](../../plugins/workflow/skills/supervise/references/codex-hooks.md) provides advisory reminders only and is not registered by default. [Prompt optimization](../../plugins/maintenance/skills/optimize-prompt/SKILL.md) remains a separate evidence-based method for reusable strategy changes.

## Compatibility

[Migration and rollback](../../plugins/workflow/README.md#long-task-migration) distinguish managed files from manually installed copies. Upgrades leave project documents and native Goal state untouched and transfer no authority. Preserve the original ADR identifier; earlier decisions remain in Git.
