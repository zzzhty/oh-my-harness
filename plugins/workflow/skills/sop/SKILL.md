---
name: sop
description: Create or revise a reusable Standard Operating Procedure (SOP) for a stable workflow, or validate, explain, dry-run, or execute an existing SOP.
---

# SOP

If the work needs a brief checkpoint to continue across turns, suggest `long-running-task` and wait for explicit user confirmation before switching. Direct execution is the default. Use the host's native `/goal` only if the user explicitly selects it and the host supports it.

## Suitability

Leave unresolved operational decisions, such as holiday staffing, with the responsible process owner. Identify the decision needed before proceeding with dependent steps. Use `prompt-strategy-loop` only for redesigning or evaluating prompt or agent behavior.

An SOP is ready to author when its trigger, inputs, permissions, steps, outputs, validation, and stop conditions are known. State the execution mode in a short Execution Harness section. Add orchestration, isolation, connector permissions, independent verification, escalation, and writeback only when the procedure uses them; manual procedures need no `Not applicable` inventory.

## Select The Mode

Match the latest request to the existing procedure before taking action.

- **Create / update:** follow Create Or Update. Authoring does not execute the procedure.
- **Validate:** run the [document checks](#document-checks) and report results and gaps. Validation alone is read-only. Do not edit the SOP, rehearse or execute its steps, or repair failures.
- **Explain:** read and explain the procedure, including an unfinished `Draft`, and identify gaps without running its steps. `Ready` is not required for explanation.
- **Dry-run:** preview steps and expected outputs using only authorized, non-mutating inspection. Treat commands named `--dry-run` as safe only after inspecting their actual behavior and permissions. Do not perform destructive, publishing, or other real procedure effects. Report what remains unverified. A Draft may be previewed but cannot authorize execution.
- **Execute:** follow Execute, including its `Ready` gate. If a mixed request moves from another mode into execution, apply that gate before any procedure action.

## Create Or Update

1. Read and apply [SOP maintenance](references/maintenance.md) before writing. Check current sources, classify the procedure, and identify its owner.
2. Update an existing SOP in place, preserving unrelated content. For a new SOP, copy `templates/sop_template.md` into the owning directory. Use `docs/sop/<sop-slug>.md` only if no owner exists. Keep the normal path clear without exploratory reading. Name required authoritative inputs and link branch-specific details where needed.
3. Review and prune the draft using the maintenance guidance. Keep execution rules, evidence links, permissions, and recovery conditions current.
4. Validate the final candidate with the [document checks](#document-checks) and the smallest tests that directly depend on changed content. Check the normal path, affected branches and their references, and evidence traceability. Reuse valid review and checks for the same final state. If later edits change rules, record ownership, evidence meaning, or reader dependencies, re-review and revalidate only the affected scope.

## Document Checks

Check structure and links independently. When references move, check the edited files as well as the entry SOP. Verify affected anchors and each reference's role separately; a passing path check does not verify either. Use `--allow-draft` only to check the structure of a `Draft`. Omit it when checking readiness for execution. Report the declared status separately from the check results. A passing Draft remains non-executable.

```bash
sh "<harness-root>/.omh-runtime/run.sh" workflow "<skill-folder>/scripts/check_sop_ready.py" [--allow-draft] <sop-file>
sh "<harness-root>/.omh-runtime/run.sh" workflow "<skill-folder>/scripts/check_sop_links.py" <sop-root-or-file>
```

## Execute

1. Read the entry SOP, available inputs, and current authorization. Open only the operative references required for the selected branch, before its dependent step. If a required reference is missing or its applicability is unclear, stop the dependent step. Open historical evidence only when needed to verify or reuse it.
2. Before the first action, run `check_sop_ready.py <sop-file>` without `--allow-draft` and confirm the top-level status is `Ready`. If the SOP is `Draft` or the check fails, do not execute it. Report the blocker. Follow Create Or Update only if edits are authorized.
3. Follow the declared steps and permissions in order, using only available inputs. Keep report-only procedures non-mutating and treat a missing required input as a stop.
4. Honor user stops, explicit termination, safety, permission boundaries and missing required inputs immediately. For a recoverable validation failure, pause dependent steps and preserve evidence. If authorized diagnosis, repair, or continuation is needed, read [Recovery And Continuation](references/recovery.md) before proceeding. The owning SOP's recovery and retry limits govern; a Draft or report-only SOP gains no mutation authority from this reference. Independent authorized work may continue where dependencies allow.
5. Report outputs, commands, changed files or artifacts, validation, blockers, and residual risk.

## Completion

A reusable SOP has eight core sections: Trigger, Inputs, Execution Harness, Allowed Actions, Steps, Validation, Output Contract, and Stop Conditions. Each step names its action and expected output; add local failure handling or completion criteria only when the shared stop and validation rules are insufficient. Recovery is optional: when used, declare its shared or step-local path, any retry limit and required revalidation; an explicitly terminating procedure may stop directly. Summary, preconditions, separate working directory, forbidden actions, update rules, and reuse prompt are optional. The checker accepts only `Ready` by default; `--allow-draft` validates a non-executable `Draft`. Passing a check never grants additional action permissions.

## Runtime

Invoke Python helpers using the owner-installed `<harness-root>/.omh-runtime/run.sh`
(`sh ...` on POSIX) or `run.ps1` (`& ...` on Windows), then group `workflow`,
script and arguments. Locate `.omh-runtime` beside the skills root or above its
native plugin cache; read its persisted group binding. An absolute `OMH_PYTHON`
overrides it only with a validated venv; an invalid override fails closed.
Unprepared groups require the installation owner to prepare them. Helper
execution never creates a venv or installs dependencies.
