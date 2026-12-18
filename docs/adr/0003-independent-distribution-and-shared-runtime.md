---
status: accepted
---

# One Python runtime contract and recoverable projection

The [distributor](0004-sole-standalone-distribution.md) owns projection. One [provider](../../plugins/workflow/scripts/omh_runtime.py) prepares, validates and runs Python helpers independently of target ownership. This keeps runtime checks consistent across integrations.

## Runtime protocol 1

`prepare` and `verify` take one JSON argument after `--request`. Exit 0 requires inspecting stdout for `ok` or `error` with `code` and `message`. Usage and transport failures are separate. See the [request and launcher contract](../../README.md#python-helpers).

[Seed](0010-venv-seeding-strategy.md) managed environments at their final paths. Resume only recognized partial environments. Validate external venvs without modifying them. Installed launchers sanitize Python settings, forward arguments and preserve exit status. Missing preparation or an invalid `OMH_PYTHON` fails without installation or fallback.

## Persistent execution and transactions

One physical target has one owner. `.omh-owner.lock` serializes writes and `.omh-owner.json` binds the target to its manager home. Preserve unrelated files and reject collisions or drift. [Handoff](../../README.md#migrating-a-previously-managed-installation) requires recovery and uninstall by the current owner.

Journal files, bindings and receipt together because readers can see partial writes. Recovery checks before-images and refuses conflicting edits. Failed preparation preserves valid bindings. Uninstall leaves managed and external environments intact.
