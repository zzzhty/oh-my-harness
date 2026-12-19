---
name: verification-curation
description: Simplify existing acceptance checks across regression tests, CI, pull requests, release gates, or other workflows. Use when explicitly asked to audit or prune verification steps, even a single hash check. Exclude routine checks and disposable file cleanup.
---

# Verification Curation

Ask: **If this step disappears, can we still make the same acceptance
decision from equally reliable evidence before the same action?** Keep the
smallest flow that meets the current acceptance contract. Do not change the
acceptance criteria, weaken required gates, or treat checks as authorization.

For review only, assess steps 1–3 using existing evidence without making
changes. Reply with recommendations, supporting evidence and gaps, then stop.
Apply changes and run step 4 only when asked to apply the cleanup.

1. **Establish the current contract.** Scope the pass. Identify what is being
   accepted, by whom or by which gate, and which evidence is required. Read
   the owning tests, CI or PR rules, release policy, and workflow entry points.
   Trace which jobs or people consume each result. Reuse valid baseline
   results. When applying changes, run only missing or invalidated baseline
   checks where safe and authorized. Mark uncovered paths as unverified.
2. **Test removal.** For hashes, checksums, pinned revisions, or exact-content
   snapshots and goldens, first use [Artifact identity checks](references/artifact-identity.md)
   to decide whether the content must match and whether the mechanism is needed.
   For each candidate, name the failure it detects and who or what it can
   stop. Would removing it let a wrong change pass, hide missing evidence,
   or move detection past merge, publication, or another irreversible action?
   Keep checks with a distinct input, supported platform,
   artifact, trigger, owner, failure signal, or authority boundary when that
   difference matters. Similar output, identical line coverage, and prior
   green runs do not prove equivalence. If you cannot tell, keep the step.
3. **Consolidate only equivalent checks.** Retire a check whose purpose ended
   and whose consumers no longer depend on it. Otherwise share setup or
   implementation, or reuse one authoritative result if it still applies to
   the same candidate (including the merge result where required), relevant
   inputs and environment, and required decision point. Retain independent
   reviews, approval, and recovery checks that serve a different purpose.
4. **Verify the surviving workflow.** Confirm required checks still run on
   the right triggers and their results reach every gate that needs them.
   Exercise the real entry points in isolation. Confirm a valid candidate
   passes and each negative case fails for the intended reason. Include a
   representative invalid candidate and cover every distinct failure mode
   transferred to a surviving check. Confirm missing or stale required
   evidence cannot count as success.
   Do not merge, publish, or change live protection settings to prove it.
   If a required replacement cannot be verified, keep the old check.

For example, two CI jobs that repeat the same lint check on the same
candidate may share a result if all consumers still receive it before merge.
A lint job and a human approval are not substitutes. POSIX and PowerShell
installer tests may share fixtures but still need their own entry points when
both are supported.

Report which checks you kept, merged, replaced or retired, which check now
owns the evidence, and any gaps. Update the existing PR or work record only
when authorized. Do not create a new ledger. Use repository-local CI,
runbooks, or verification skills for exact commands. Use `housekeeping`
for disposable files.
