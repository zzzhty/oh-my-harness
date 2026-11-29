---
status: accepted
---

# ADR 0041: Use copilot as the harness id

The persisted Copilot id is `copilot`. Copilot CLI, VS Code, and Copilot Desktop
are sources that select that one projection. [ADR 0040](0040-add-copilot-cli-harness.md)
added the target under the id `copilot-cli`. [ADR 0023](0023-use-full-canonical-harness-names.md)
and [ADR 0020](0020-distinguish-vscode-from-copilot-cli.md) recorded the earlier
full-name and separate-client decisions. Those records stay as written. This
decision changes the current distributor id and its input aliases.

## Identity inventory

| Surface | Classification and treatment |
| --- | --- |
| `HARNESS_ROOTS`, `INSTRUCTIONS`, and `--harness` choices | Current public identity: replace the key `copilot-cli` with `copilot` in one change. `omp` and `gemini` stay non-canonical. |
| `omh.parameters.ALIASES` | Current input vocabulary: `claude` → `claude-code`; `copilot-cli`, `vscode`, and `copilot-desktop` → `copilot`. Help and the uninstall requirement are generated from this map plus `HARNESS_ROOTS`. |
| `targets.json` `harness` field | Persisted user state: readers resolve aliases in memory. The next install, refresh, or uninstall writes `copilot`. There is no separate migration command. Receipts do not store the harness id. |
| `install.sh`, `install.ps1`, and `canonical_harness` in `manager/src/content.rs` | Current consumers: the same map. Rust cannot import Python; its match is the tested copy. |
| `COPILOT_HOME`, `.copilot`, and `copilot-instructions.md` | External product contracts: unchanged. Every alias uses one root. |
| ADRs 0015, 0018, 0020, 0023, 0040, and the 2026-08-22 survey | Historical evidence: unchanged, apart from the naming pointer on 0040. |

## Decision

- The persisted id is `copilot`. `omh install vscode`, `omh install copilot-cli`,
  and `omh install copilot-desktop` resolve to it before choices are checked and
  before `targets.json` is written. `claude` still resolves to `claude-code`.
- Aliases are not choices. An unknown spelling still fails as a usage error.
  A stored `copilot-cli` id is read as `copilot` and is rewritten on the next
  mutating command for that home.
- There is still one projection. Skills go to `${COPILOT_HOME:-~/.copilot}/skills`
  and global instructions go to `copilot-instructions.md` in that root, as
  [ADR 0040](0040-add-copilot-cli-harness.md) specified. An absolute
  `COPILOT_HOME` replaces the whole root. These aliases do not add a VS Code
  profile writer, a Copilot Desktop root, or a shadow file.
- Bootstrap `OMH_HARNESS` accepts each alias and the canonical id. The Rust
  content checkout passes `copilot` to Python.

## Verification

Python tests install each spelling, read a legacy `copilot-cli` index entry as
`copilot`, and check that help text comes from the alias map.
`scripts/check_standalone_distribution.py` installs `vscode` and removes
`copilot-desktop`. The architecture check allows a canonical id of `copilot`
and still rejects `omp` and `gemini`.
