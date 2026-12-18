---
name: doc-alignment
description: Audit or align documentation, scripts, skills, runbooks, operational entry points, and planning trees against repository source of truth; review and curate project archives and ADRs while preserving required evidence. Keep review-only and scheduled audits non-mutating.
---

# Doc Alignment

Keep current guidance, names, references, ownership, navigation, and validation aligned with the current source of truth. Historical material may preserve prior terms, but it must not remain active guidance.

## Contract

1. Identify current truth before proposing or making changes: root instructions, current overview and architecture docs, active plans, runtime guides, scripts, package commands, CI, configs, tests, or explicitly supplied audit reports.
2. Use the current task and accepted constraints to determine mode and scope. New messages refine that task unless they explicitly pause, replace, or redirect it; do not import unrelated older goals.
3. Keep current guidance separate from history. Preserve real compatibility identifiers and historical terms only where their role is explicit.
4. In implementation mode, update every active path people or tools follow, including hidden configuration, resolved repository skill roots, wrappers, package commands, indexes, READMEs, and runbooks.
5. In report-only and scheduled modes, inventory drift, collect evidence, propose bounded fixes; target repositories remain read-only. The only permitted writes are doc-alignment report or audit checkpoint state allowed by the selected branch under an explicit `--state-dir` / `$DOC_ALIGNMENT_STATE_DIR` or output path.
6. Treat broken links, stale paths, inconsistent names, failed audit commands, and failed validation as first-class failures in every mode. Only implementation mode repairs root causes; report-only and scheduled modes record the exact breakpoint and recommendation.

## Mode

For review, audit, analysis, comparison, assessment, report-only or scheduled scans, or explicit no-edit language, select report-only or scheduled mode and run only non-mutating commands against target repositories.

Use implementation mode when the user asks to align, update, reorganize, prune, rename, fix, or otherwise make changes. Apply the smallest sufficient edits in the owning files and validate them.

## Workflow

1. Freeze the target, mode, current authority, active-versus-history boundary, and write scope.
2. For a configured, scheduled, commit-dependent, or one-repository documentation audit, read `references/doc-audit.md` and complete that branch.
3. Inventory current entry points and disputed names, paths, commands, links, ownership, and validation claims. For script or entry-point naming, documentation-tree placement, planning/TODO navigation, agent skills, classification, severity, reporting, or validation selection, read `references/alignment-reference.md` and apply every matching section.
4. For an explicit request to audit, prune, or reorganize architecture decision records (ADRs) or their active navigation, read [ADR curation](references/adr-curation.md). For an accepted decision replacement being written, use the [scoped deletion checks](references/adr-curation.md#before-deletion). Only an explicit request to consolidate related decisions opens the [ADR consolidation branch](references/adr-curation.md#explicit-consolidation). Routine audits do not open the entire ADR history.
5. For a request to review, create, or prune project archives, own the inventory and disposition under [closure and retention](references/alignment-reference.md#closure-and-retention). Take the scoped request directly, not a prior housekeeping inventory. Apply the current mode and authorization.
6. Classify drift against current truth, then apply the selected mode's write boundary and report or repair requirements above.
7. When the request includes reviewing or refining active prose, apply [technical prose alignment](references/alignment-reference.md#technical-prose-alignment) after checking facts against the owning sources. A scheduled audit does not start a prose sweep unless its scope includes one.
8. Complete any missing required checks and reuse valid results under the global verification policy; re-run only invalidated checks or explicit fresh-run requirements. Report exact failures and partial checks without presenting them as full validation.

## Completion

Report the mode, scope, current truth, entry points reviewed, evidence, changed or proposed semantics, moved or preserved history, validation commands and results, unresolved conflicts, and preserved legacy identifiers.

Report-only completion requires the scoped inventory, evidence-backed findings, recommendations, and disclosed coverage gaps; unresolved target drift does not prevent completing the audit. Leave target repositories unchanged. Implementation completes when the affected guidance is aligned and its required checks pass.

## Runtime

Python helpers use the owner-installed `<harness-root>/.omh-runtime/run.sh`
on POSIX (`sh ...`) or `run.ps1` on Windows (`& ...`), followed by the declared
group (`maintenance`), script path and arguments. Locate `.omh-runtime` beside the harness
skills root (or above its native plugin cache); read its group binding when
resolving the harness root. The owner persists the interpreter there. An explicit
absolute `OMH_PYTHON` selects a validated venv for this invocation; an invalid
override stops execution. If unprepared, ask the installation owner to prepare
the group. Running a helper never creates an environment or installs packages.
