# Architecture decision index

Start with [README](../../README.md) for behavior and [CONTEXT](../../CONTEXT.md)
for terminology. Use this index to find current decisions. Use Git history from this baseline onward when you need to recover a replaced decision.

## Current entry points

| Area | Operator guide | Decisions |
| --- | --- | --- |
| Projection and conflicts | [Standalone installation](../../README.md#standalone-installation) | [0004 distribution](0004-sole-standalone-distribution.md), [0005 instructions](0005-standalone-instruction-projection.md) |
| CLI | [Standalone installation](../../README.md#standalone-installation) | [0006 launcher](0006-standalone-launcher-shim.md), [0007 status](0007-status-surface-and-target-index.md), [0008 arguments](0008-standalone-cli-grammar-and-readable-output.md) |
| Release and rollback | [Versions and validation](../../README.md#versions-and-validation) | [0009 bootstrap](0009-bootstrap-installer-script.md), [0010 venv seeding](0010-venv-seeding-strategy.md) |
| Runtime and recovery | [Python helpers](../../README.md#python-helpers) | [0003 protocol](0003-independent-distribution-and-shared-runtime.md#runtime-protocol-1), [0003 transactions](0003-independent-distribution-and-shared-runtime.md#persistent-execution-and-transactions) |
| Package contents | [Versions and validation](../../README.md#versions-and-validation) | [0001 identity](0001-use-content-derived-plugin-distribution-identities.md), [0002 local selection](0002-maintain-a-local-mattpocock-selection.md) |
| Long tasks | [long-running-task](../../plugins/workflow/skills/long-running-task/SKILL.md) | [0011 native goals](0011-use-native-goals-for-long-running-tasks.md) |
| Copilot | [Standalone installation](../../README.md#standalone-installation) | [0012 harness id](0012-use-copilot-as-the-harness-id.md) |

See [owner handoff](../../README.md#migrating-a-previously-managed-installation) before switching managers and the [selection rules](../../plugins/mattpocock-skills/AGENTS.md) before importing upstream changes. Follow the supported release’s own rollback instructions.

The baseline contains ADRs `0001`–`0012`. The next new decision is `0013`.
Keep existing identifiers stable and do not reuse gaps.
