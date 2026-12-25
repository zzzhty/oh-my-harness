---
status: accepted
---

# Use one OMH ID per harness

A harness can have several accepted input IDs. Storing the caller's spelling
would make status and update selection depend on how a target was installed.
Use the [OMH ID](../../CONTEXT.md#harness-distribution) for the target index
and command output. This choice concerns OMH alone.

The [harness maps](../../omh/standalone.py) define OMH IDs. Resolve positional
arguments, `--harness` and `OMH_HARNESS` through the same
[input mapping](../../omh/parameters.py) before validating the selection.
The [Also accepted column](../../README.md#optional-harnesses) lists additional
inputs. For example, `claude-code` selects `claude`.

Bootstrap handles each OMH ID and skills root pair once. Distinct custom roots
remain independent. Reading the [target index](0007-status-surface-and-target-index.md)
never writes it. The selected source must support every requested target before
a managed update switches the checkout.
