---
status: accepted
---

# Use command-scoped flags and separate output channels

Reject irrelevant flags before locking, preparing runtimes or writing targets. Only `--source` and `--home` are shared across command positions. See [command help and usage](../../README.md#standalone-installation).

Keep human summaries separate from machine output (`--json`). Suppress default-Codex hints under `--json`. Standalone errors emit JSON on stderr and exit 1. Usage errors exit 2. [Runtime protocol 1](0003-independent-distribution-and-shared-runtime.md#runtime-protocol-1) has separate response rules.
