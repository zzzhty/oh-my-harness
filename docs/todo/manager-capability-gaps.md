# Manager capability gaps

The remaining work is proposed. Start with update visibility. The current
[launcher](../../README.md#posix-launcher) supports opt-in PATH setup.
[Inspection](../../README.md#inspect-skills-and-changes) covers the source
catalog, receipt-based status and grouped plans for a local checkout.

Keep one [distributor](../adr/0004-sole-standalone-distribution.md), one
projection and one recoverable receipt per target. Preserve the full default
composition for existing installations. Record decisions that change ownership
or compatibility before implementing the corresponding write paths.

## Update visibility

1. Define `omh outdated` separately for stable and development mode. Compare
   the managed commit with the verified release tag and pin in stable mode, or
   the configured remote's main commit in development mode. A version number
   can stay unchanged across development updates. Distinguish an unavailable
   remote or unverifiable pin from an up-to-date checkout.
2. Preview `omh update --dry-run` using the candidate source and every indexed
   target. Reuse the [planner](../../omh/projection.py) and its summary. Report
   incompatible harnesses, conflicts and unavailable prerequisites. A check
   against the current checkout alone cannot preview a remote update.
3. Verify both modes, offline errors and multiple custom roots. Keep the
   managed checkout, saved mode, target files, receipts and runtime state
   unchanged. Use isolated temporary storage if candidate inspection needs it.

## Selection and activation

- Decide how to express inclusion and exclusion per target, including two
  targets of the same harness. Make installation and enable/disable use one
  selection. Preserve it across refresh and update.
- Resolve required dependencies before applying the selection. For example,
  global guidance calls `minimality`, and `grilling` uses `domain-modeling` when documenting confirmed decisions. Show dependencies or reject an incompatible selection
  before mutation. Keep [managed instructions](../adr/0005-standalone-instruction-projection.md)
  intact and protect local edits.
- Preview removal of owned skill files and the remaining support/runtime
  needs. Verify re-enabling, drift refusal, recovery and unchanged defaults.
  A host may still discover unrelated, user-owned skills.

## Lifecycle and recovery

- Design rollback around [update modes](../adr/0009-bootstrap-installer-script.md)
  and the last successfully verified state. A stable tag can use `--to`.
  A development commit requires a separate trusted source decision. Exercise
  failure after one target commits, interrupted recovery and a later user
  edit. A single previous commit cannot describe a partially updated home.
- Evaluate multi-harness CLI installation using the bootstrap target selection
  rules. Require explicit reporting of completed and pending targets.
- Evaluate a Windows launcher separately from the [POSIX shim](../adr/0006-standalone-launcher-shim.md).
  Defer destructive purge until ownership and recovery are established for
  active targets, journals, edited checkouts and external environments.

## Scope and references

Project-level scope, a third-party marketplace, new harnesses, a second
instructions file and context telemetry remain outside this plan. Host
activation and context costs vary. Use the following as design references.

- [Claude Code plugin management](https://code.claude.com/docs/en/plugins/install.md)
  and [context costs](https://code.claude.com/docs/en/plugins/overview.md)
- [Copilot plugins](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference)
  and [skill activation](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills)
- [rustup profiles](https://rust-lang.github.io/rustup/concepts/profiles.html)
  and [installation](https://rust-lang.github.io/rustup/installation/index.html)

Evaluate each harness against its documented discovery paths and verify native discovery separately from successful projection.

Move accepted behavior into its guide and tests. Retire this note from the
active index once all remaining proposals are implemented, rejected or
transferred to a named follow-up.
