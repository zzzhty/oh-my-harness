---
status: accepted
---

# Standalone launcher shim

POSIX and Windows users can run `omh` without changing directories. See [launcher setup](../../README.md#standalone-installation).

## What the shim is

On POSIX the `/bin/sh` launcher replaces `PYTHONPATH` with the installing checkout and executes the recorded absolute interpreter with `-B -m omh "$@"`. On Windows an ASCII `omh.cmd` forwards to its adjacent UTF-8-BOM PowerShell helper, which binds the recorded interpreter and source using native argument quoting. Pinning both avoids Python PATH lookup and fallback. [Managed update](0009-bootstrap-installer-script.md) refreshes the pointer. The shim owns no update policy.

## Lifecycle and conflicts

- Install and refresh preflight the destination before projection, then write the executable and `<home>/shim.json` after commit. Ownership requires the platform-specific marker on line two: `# oh-my-harness standalone launcher v1` for shell and PowerShell, or `rem oh-my-harness standalone launcher v1` for CMD. Preflight checks both Windows files. An unowned launcher raises `HARNESS_CONFLICT` and stays intact.
- The installer checks which executable PATH selects and offers a hint by default. Only an explicit `--add-to-path bash` or `--add-to-path zsh` authorizes setting a trusted launcher directory in the selected startup file. Update only intact OMH entries, preserve user edits and report command shadowing. Windows also offers a hint by default. Explicit `--add-to-path user` (bootstrap `-AddToPath`) appends the recorded launcher directory to the user Path registry value, preserving its type, unexpanded references and order. It checks representability and access before writes; no machine PATH, process PATH or shell profile change. Read back the current value before appending and notify Windows after a write. Status reports executable resolution from the process PATH, independently of persistence. The PATH entry stays outside target ownership and uninstall because it can serve other tools. See [PATH setup](../../README.md#posix-launcher).
- Target uninstall leaves the launcher. `self uninstall` removes only the owned launcher, its Windows companion when applicable, and its record, preserving targets and runtimes. Repeating it reports no command.
- Prepare, plan and status leave the bin directory untouched. Install and refresh plans use the same launcher ownership preflight (default, recorded or explicit `--bin-dir`). `--force` never overrides launcher ownership.
