---
status: accepted
---

# Standalone launcher shim

POSIX users can run `omh` without changing directories. Windows uses `python -B -m omh` from the checkout. See [launcher setup](../../README.md#standalone-installation).

## What the shim is

The `/bin/sh` launcher replaces `PYTHONPATH` with the installing checkout and executes the recorded absolute interpreter with `-B -m omh "$@"`. Pinning both avoids PATH lookup and fallback. [Managed update](0009-bootstrap-installer-script.md) refreshes the pointer. The shim owns no update policy.

## Lifecycle and conflicts

- Install and refresh preflight the destination before projection, then write the executable and `<home>/shim.json` after commit. Ownership requires `# oh-my-harness standalone launcher v1` on line two. An unowned launcher raises `HARNESS_CONFLICT` and stays intact.
- Target uninstall leaves the launcher. `self uninstall` removes only the owned launcher and its record, preserving targets and runtimes. Repeating it reports no command.
- Prepare, plan and status leave the bin directory untouched.
