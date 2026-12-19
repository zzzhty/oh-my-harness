---
name: test-curation
description: Audit or prune obsolete or redundant regression tests, verification steps, and checksum gates. Use when explicitly asked to simplify an existing test suite or verification flow, not for ordinary test runs or disposable cache cleanup.
---

# Test Curation

Keep the smallest set of checks that still detects the regressions the project
cares about. Keep review-only requests read-only. Edit only when the user asks
to apply the cleanup. Do not retire a supported contract, relax a required gate,
or change product behavior to make pruning possible.

1. **Establish the contract.** Scope the pass to the requested surface. Read the
   current support policy, public entry points, CI and release gates, and any
   repository-local verification instructions. Use history to explain a check
   when needed, not as proof that it is still required. Record baseline results
   for the affected checks; name any platform or path you cannot run.
2. **Decide what each check proves.** For each candidate, name the contract,
   entry point, and failure it can detect. Keep unique assertions for supported
   platforms, authorization, rejection, migration and recovery. The same
   covered lines, similar fixtures, or a long green run do not prove redundancy.
   Preserve uncertain cases and say what evidence is missing.
3. **Prune or merge at the owning entry point.** Retire a probe only when its
   temporary purpose has ended or its contract is demonstrably retired and no
   consumer still needs it. Merge overlapping setup or parameterize scenarios
   without collapsing distinct assertions or useful failure messages. If one
   check replaces another, identify the survivor and the failure it still
   catches. Remove newly orphaned fixtures or workflow references. For
   checksums, digests, or pinned revisions, read
   [Artifact identity checks](references/artifact-identity.md) before deciding
   two checks overlap.
4. **Verify the reduced set.** Run affected checks at their real entry points,
   then run the existing gates for the changed surface. For materially important
   coverage transferred to another check, use an existing failing fixture or
   an isolated negative control to show the survivor catches the intended fault.
   A failure at an unrelated guard is not proof. Keep a check when its required
   replacement cannot be verified. Do not run destructive or live rollout paths
   merely to gather evidence.

Report what stayed, merged or retired, why, the checks run and any gaps. Put the
rationale in the existing change record, not a new permanent test ledger.
Use the repo's existing CI, runbook or verification skill for local commands.
Use `create-verification-skill` only when a project-local verification entry
point is explicitly requested; use `housekeeping` for disposable files.
