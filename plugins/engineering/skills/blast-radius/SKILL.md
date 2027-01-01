---
name: blast-radius
description: Find what a change can break outside the diff, name the one fact its safety depends on, and prove that fact by running real code. Use only when the user explicitly invokes blast-radius or explicitly asks for the blast radius of a change or what that change could break. Ordinary review is not a trigger.
---

# Blast Radius

Use only when the user explicitly invokes `blast-radius` or asks what a change could break. Unlike `engineering:code-review`, trace consequences outside the diff. Load `engineering:research` only for a necessary primary source unavailable in the checkout; report gaps if unavailable. No extra reviewers unless requested.

## Prove the fact

Read the diff, relevant commits and supplied or locally available reviews using existing version-control tools. Find the one fact safety depends on. Trace beyond symbol search: pinned dependency source/local patches, timing and teardown, wire/DB formats, feature flags, indirect consumers and failure paths. Keep only plausible consequential risks supported by `file:line`.

Seek the strongest economical evidence:

- **Said.** Assertion, unproven.
- **Cited.** Opened repository or dependency source.
- **Walked.** Traced the failure path.
- **Ran.** A script/test runs the real code and fails if the fact is wrong.
- **Reproduced.** Observed in the running app.

Prove the key fact with a small executable check of the actual shipped interface when possible. Record command/output or mark unproven and explain the blocker. Respect the authorized write scope.

## Report

- **What it does.** Include consequences not obvious in the diff.
- **The key fact.** Evidence level and command/output or why unproven.
- **Risks.** Trigger, consequence, location, likelihood/impact, and detecting check.
- **Cleared.** Checks and evidence, including a supported negative finding.

Cite sources you opened; redact secrets and private data.
