---
status: accepted
---

# Venv seeding strategy

Relocated CPython builds can lose access to the standard library when copied. Both [bootstrap scripts](0009-bootstrap-installer-script.md) and [runtime preparation](0003-independent-distribution-and-shared-runtime.md) probe a venv in place, trying `--copies` first. On failure, runtime preparation removes the seeded executables and bootstrap clears its probe directory. Both retry with `--symlinks`. If both fail, report the process diagnostics.

Record the verified strategy as `seed` in `.omh-runtime.json`. Symlinks depend on the base interpreter. If it disappears, verification or preparation must diagnose the failure and request a usable interpreter.
