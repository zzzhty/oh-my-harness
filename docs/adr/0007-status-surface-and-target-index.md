---
status: accepted
---

# Keep status read-only and verify indexed targets

[Status](../../README.md#standalone-installation) reads `targets.json` and probes legacy default roots. Only live receipts establish ownership, drift and recovery needs. Status and plan never repair state.

Install and refresh register target identity, harness and absolute `skillsRoot`. Uninstall removes the entry. Managed updates use this index to reach multiple custom roots per harness and reject unreadable or malformed indexes.
