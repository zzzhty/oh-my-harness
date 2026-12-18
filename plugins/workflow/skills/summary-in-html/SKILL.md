---
name: summary-in-html
description: Create a standalone HTML summary of supplied findings, developer reference or source-code walkthrough with step-by-step code handoffs from real entry points. Generate visual assets only when explicitly requested.
---

# Summary In HTML

Prepare one evidence-based document for the requested scope.

Choose one document type:

- `summary` (default): summarize supplied material or explain repository ownership, behavior and operations.
- `walkthrough`: follow real entry points and function handoffs so a developer can take over unfamiliar code.

Use `maintenance:doc-alignment` instead when the task is to find stale or contradictory documentation.

## Workflow

Fix the scope, document type and output path. Read `references/scope_contract.md` for ambiguous repository boundaries.

Resolve each local source, output, asset and link target (including symlinks) against its authorized location before first access, including visual preparation and checker reads. Skip uncertain inputs and stop writes to unsafe destinations.

## Common Evidence Inventory

When `summary` is limited to supplied findings, use only that material and skip repository discovery. Never expand the scope to fill a chapter.

For repository summaries and `walkthrough`, read sources without changing them. Never inventory private records. Before collection, narrow `--scope` to authorized files or directories that exclude private material, including filenames and metadata. If no safe scope is available, report the gap and stop collection. Write the inventory JSON only to the authorized artifact location. The collector skips descendant symbolic links and junctions. It runs `git status` only when the selected scope includes the entire Git worktree. For a partial inventory, keep the available revision and report `git.dirty` as unknown (`null`). Do not expand the scope to obtain this status.

```bash
sh "<harness-root>/.omh-runtime/run.sh" workflow "<skill-folder>/scripts/collect_summary_inputs.py" --root <repo-root> --scope <scope-path> --out <artifact>.inputs.json
```

Inspect candidate evidence from source, README/AGENTS files, package configuration, tests, scripts, and nearby docs. Record only the files and source-of-truth status needed to support the requested scope; mode-specific authoring determines later inspection.

## Document-Type Routing

- For every `summary`, preserve uncertainties. For repository work, read `references/chapter_contract.md` and choose only supported chapters.
- For supplied findings, group the situation, decision and next action in ordinary sections. Omit `source_root` and use safe labels in `evidence[].path`. Use `href` to point to an applicable SOP or step without executing it.
- For `walkthrough`, read `references/walkthrough_contract.md`, find the real entry point, and trace the complete caller, handoff, and return route before authoring numbered handoff steps. Only this branch performs the complete route trace.

## Shared Artifact Steps

1. Read `references/artifact-schema.md`. Only when the user explicitly requests generated visuals, follow `references/visual_asset_contract.md` to prepare and inspect the files before adding their paths, alt text, and captions to `assets`. Otherwise keep the artifact text-first.
2. Keep private details out of the JSON, HTML, evidence links and assets. Write the JSON beside the target and render it.

```bash
sh "<harness-root>/.omh-runtime/run.sh" workflow "<skill-folder>/scripts/render_summary_html.py" --input <summary>.json --out <summary>.html
```

3. Confirm each requested visual appears in the rendered HTML with its alt text and caption. Run the checker and fix failures before completion. Re-render and recheck after any input change.

```bash
sh "<harness-root>/.omh-runtime/run.sh" workflow "<skill-folder>/scripts/check_summary_html.py" <summary>.html
```

## Completion

Report the scope, document type, HTML path, supporting assets, evidence paths or commands, validation result, and blind spots.

The result is standalone, source-grounded, and useful without remote fonts or scripts. Reader progress controls are navigation, not verification evidence. Preserve existing artifacts unless replacement was requested; otherwise choose a more specific or versioned filename.

## Runtime

Invoke Python helpers using the owner-installed `<harness-root>/.omh-runtime/run.sh`
(`sh ...` on POSIX) or `run.ps1` (`& ...` on Windows), then group `workflow`,
script and arguments. Locate `.omh-runtime` beside the skills root or above its
native plugin cache; read its persisted group binding. An absolute `OMH_PYTHON`
overrides it only with a validated venv; an invalid override fails closed.
Unprepared groups require the installation owner to prepare them. Helper
execution never creates a venv or installs dependencies.
