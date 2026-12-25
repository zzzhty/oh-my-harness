---
status: accepted
---

# Keep status read-only and verify indexed targets

[Status](../../README.md#standalone-installation) reads `targets.json` and probes default roots for unindexed installations. Only live receipts establish ownership, drift and recovery needs. Status and plan never repair state.

Install and refresh register target identity, harness and absolute `skillsRoot`. Uninstall removes the entry. Managed updates use this index to reach multiple custom roots per harness and reject unreadable or malformed indexes.

Keep [inspection](../../README.md#inspect-skills-and-changes) views separate.
`list` follows the selected source's package and directory discovery. `status`
reports checkout versions separately from the skills owned by each receipt.
`plan` groups the same file decisions used for projection. None requires a
second inventory or an installed release inferred from the current checkout.
