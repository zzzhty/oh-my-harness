---
status: accepted
---

# One Python runtime contract and recoverable projection

The [distributor](0004-sole-standalone-distribution.md) owns projection. One [provider](../../plugins/workflow/scripts/omh_runtime.py) prepares, validates and runs Python helpers independently of target ownership. This keeps runtime checks consistent across integrations.

## Runtime protocol 1

`prepare` and `verify` take one JSON argument after `--request`. Exit 0 requires inspecting stdout for `ok` or `error` with `code` and `message`. Usage and transport failures are separate. See the [request and launcher contract](../../README.md#python-helpers).

[Seed](0010-venv-seeding-strategy.md) managed environments at their final paths. Resume only recognized partial environments at their recorded paths. Protect user files by refusing unsafe writes through links. Leave unrelated directories intact. Validate external venvs without modifying them. Installed launchers sanitize Python settings, forward arguments and preserve exit status. Missing preparation or an invalid `OMH_PYTHON` fails without installation or fallback.

## Persistent execution and transactions

The manager home owns one successful installation configuration (bootstrap Python, runtime deployment root, optional external venv and offline policy). Reuse it on refresh and managed update; explicit options replace saved choices after success. Runtime state records prepared environments, not intended options. Existing homes adopt consistent recorded choices; do not infer a past offline policy. Unsupported source downgrades refuse before checkout. See [Python helpers](../../README.md#python-helpers).

One physical target has one owner. `.omh-owner.lock` serializes writes and `.omh-owner.json` binds the target to its manager home. Preserve unrelated files and reject collisions or drift unless the operator passes `--force` for those conflicting managed paths. [Handoff](../../README.md#migrating-a-previously-managed-installation) requires recovery and uninstall by the current owner.

Journal files, bindings and receipt together because readers can see partial writes. Rollback checks recorded file states and refuses conflicting edits. Once committed, recovery finishes cleanup without undoing subsequent edits. Failed preparation preserves valid bindings. Uninstall leaves managed and external environments intact.
