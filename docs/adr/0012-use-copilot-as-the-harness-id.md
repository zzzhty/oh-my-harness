---
status: accepted
---

# Use one Copilot projection for all accepted source names

Persist `copilot` so CLI and `OMH_HARNESS` aliases (`copilot-cli`, `vscode`, `copilot-desktop`) share one target. Normalize legacy entries in memory and write the canonical ID on the next relevant mutation. No separate profile writers are supported.

[Copilot paths](../../README.md#standalone-installation) default to `~/.copilot`. An absolute `COPILOT_HOME` replaces the root. Reject relative roots and parent traversal. Project `copilot-instructions.md` beside `skills/` or the `--skills-root` override. [Collision checks](0005-standalone-instruction-projection.md) apply without a separate shadow filename.
