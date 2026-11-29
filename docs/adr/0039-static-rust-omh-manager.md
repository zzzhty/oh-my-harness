---
status: accepted
---

# ADR 0039: Retain the Rust omh manager as an alternative

`manager/` stays in the repository as a buildable alternative. The operating
path is unchanged. `install.sh` and `install.ps1` bootstrap the host, and the
daily command remains the POSIX shell shim that executes `python -B -m omh`.
This record does not publish the binary and does not migrate an installed shim.

The design record is [the Rust manager design](../design/rust-omh-manager.md).
The program does not restore the retired export and import core from
[ADR 0031](0031-sole-standalone-distribution.md).

## Decision

- Projection, receipts, journals, and runtime protocol 1 stay in Python.
- The Rust program can pin one base interpreter, check out content, and replace
  its own binary when someone builds it and runs `omh self install`. Bootstrap
  does not download or install that binary.
- `cargo test --manifest-path manager/Cargo.toml` keeps the alternative
  compiling. The Python suites remain the projection oracle.

## Not adopted

Using the binary as the installed command would be a later decision. Until
then, [ADR 0031](0031-sole-standalone-distribution.md),
[ADR 0033](0033-standalone-launcher-shim.md), and
[ADR 0035](0035-standalone-cli-grammar-and-readable-output.md) stay in force
for the host path.
