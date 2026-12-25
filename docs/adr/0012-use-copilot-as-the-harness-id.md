---
status: accepted
---

# Use one Copilot target for all accepted IDs

The [OMH ID](0013-resolve-harness-ids.md) for GitHub Copilot is `copilot`. The CLI and `OMH_HARNESS` also accept `copilot-cli`, `vscode` and `copilot-desktop`. All select the same skills and instructions without separate profile writers.

[Copilot paths](../../README.md#standalone-installation) default to `~/.copilot`. An absolute `COPILOT_HOME` replaces the root. Reject relative roots and parent traversal. Project `copilot-instructions.md` beside `skills/` or the `--skills-root` override. [Collision checks](0005-standalone-instruction-projection.md) apply without a separate shadow filename.
