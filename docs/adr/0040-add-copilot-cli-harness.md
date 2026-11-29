---
status: accepted
---

# ADR 0040: Add the Copilot CLI harness

> Naming update: [ADR 0041](0041-use-copilot-as-the-harness-id.md) supersedes the
> persisted id below. The canonical id is `copilot`. `copilot-cli`, `vscode`, and
> `copilot-desktop` are input aliases. The root and instruction filename in this
> record stay in force.

The standalone distributor gains one harness, `copilot-cli`, for GitHub Copilot
CLI. [ADR 0023](0023-use-full-canonical-harness-names.md) already fixed that
full name. [ADR 0020](0020-distinguish-vscode-from-copilot-cli.md) keeps VS Code
as a separate client. This decision adds the current distributor target. It does
not add `vscode`, and it does not rewrite those records.

## Decision

- The persisted id is `copilot-cli`. The input alias `copilot` resolves before
  choices are checked, in the same place as `claude` → `claude-code`.
  `targets.json` stores `copilot-cli`. The short name is not a `HARNESS_ROOTS` key.
- The default config root is an absolute `COPILOT_HOME` when that variable is
  set, otherwise `~/.copilot`. `COPILOT_HOME` is the whole root: the distributor
  does not append `.copilot`. A relative path or a `..` segment fails with
  `HARNESS_RUNTIME_SPEC`. `--skills-root` still overrides the skills directory.
- Skills project to `<root>/skills`. `agents/global-instructions.md` projects to
  `<root>/copilot-instructions.md` as an owned file. This extends the filename
  list in [ADR 0032](0032-standalone-instruction-projection.md). There is no
  shadow file at this root. An existing unowned `copilot-instructions.md`
  fails with `HARNESS_CONFLICT`.
- Bootstrap `OMH_HARNESS` accepts the alias and the canonical id. The Rust
  manager's content checkout uses the same root rule when it synthesizes a
  skills path, and it passes `copilot-cli` to Python.

## Verification

Python tests cover the alias, both roots, the instruction filename, and the
unowned-file conflict. `scripts/check_standalone_distribution.py` installs and
removes the target. The architecture check still rejects a canonical id of
`copilot`.
