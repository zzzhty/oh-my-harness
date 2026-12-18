# ADR 0011: Use native Goals for long-running tasks

Status: Accepted.

## Decision

Use [`long-running-task`](../../plugins/workflow/skills/long-running-task/SKILL.md) only on request. Default to direct work with a short checkpoint and verifiable outcome. A native Goal requires explicit selection. The host alone owns continuation, budgets, state and stops. Background execution and delegation each require separate authorization.

Plans convey context only. Status requests leave work unchanged, though the host may continue an active Goal independently. Current permissions and host denials always apply.

## Compatibility

[Migration and rollback](../../plugins/workflow/README.md#long-task-migration) distinguish managed files from manual copies of the retired staged workflow. Upgrades leave project documents and native Goal state untouched and transfer no authority.
