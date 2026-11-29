---
status: accepted
---

# ADR 0039: Retire the unpublished Rust omh manager

Use only the Python distribution path. `install.sh` and `install.ps1`
continue to bootstrap and verify the tagged source. POSIX uses the
Python launcher shim; Windows invokes `python -B -m omh`.

The Rust alternative added a separate launcher, interpreter pin, and update
lifecycle while still delegating projection, receipts, journals, and recovery
to Python. It never replaced bootstrap and no Rust manager binary was released.
Remove the implementation, its dedicated CI job, and the Python code that
recognized its launcher record. Do not add a migration path.

[ADR 0031](0031-sole-standalone-distribution.md) and
[ADR 0033](0033-standalone-launcher-shim.md) describe the supported path.
The [1.5.0 release record](../releases/1.5.0.md#what-changed) preserves the
initial source landing, and Git retains the old design.
