# SOP maintenance

Apply these steps only when creating or updating an SOP.

## Establish the procedure

Check current instructions, README, runbook, scripts, automation state, prior SOP and relevant failures. Identify the owning runbook, operations, workflow, plugin documentation or SOP directory. Classify the procedure as manual, agent-executed, automated, report-only, validation, maintenance/release or incident/failure.

Replace placeholders. Mark unverified commands as expected. Include the working location with inputs when commands depend on it. An optional reuse prompt should link to the contract.

When behavior changes, update affected triggers, inputs, steps, validation, failure and stop conditions, and execution harness together. For continuation, specify which evidence remains valid, what invalidates it, who decides and where to resume once prerequisites hold. Use `prompt-strategy-loop` for evidence-based review of prompts, rubrics, permissions, automation triggers or verification rules.

## Design the reading path

- **Entry SOP:** keep the default route and step action/expected result, plus the conditions for choosing another route. Keep decision-critical inputs, authorization, validation, evidence reuse and invalidation, recovery entry points and stops visible. A reader should know what to do next or why to stop without searching for rules. Name and link required authoritative inputs, such as the current operating limit, where used. State when to stop if the input is unavailable; do not duplicate a value owned elsewhere. Do not replace a required section or step with a bare link.
- **Active references:** put branch-only command variants, environment matrices, fixture details or extended recovery instructions in their existing canonical sources. If none exists and the material warrants a split, use a narrowly scoped companion in the owning directory. At the step or decision, say when to read it, what it owns and, when needed, where to resume. Link directly to the relevant section. Do not make the default path traverse a chain of references or copy the canonical details back into the entry SOP. Small procedures can stay in one file.
- **Evidence:** link the authoritative record or artifact only where needed to verify or reuse a result. Report results as the procedure requires; write them back only when the workflow calls for it and the destination is authorized. Do not append them to the entry SOP, its active references, or a closed record. Historical records are not instructions.

For a release-validation SOP, the entry might say: “Identify the candidate and authorized scope. Validate affected checks, then report and stop. Full validation and publication each need their own authorization.” Put links at the decisions that use them:

| When | Open the owning reference for |
| --- | --- |
| Selecting affected checks | Incremental validation: change-to-check mapping and focused commands. |
| Counting a previous result | Evidence reuse: required identity matches and invalidation rules. |
| Full validation was explicitly authorized | Full validation: profiles, isolation and runner details. |
| A required check failed and recovery is authorized | Recovery: bounded retry or rollback, readback and the resume point. |
| Validation passed and handoff was requested | Release handoff: accepted artifacts and readback; no implicit permission to publish. |

These are lookup points, not five required files or five steps to run. Keep checks that choose a route or prohibit an action at the decision itself.

## Separate instructions from evidence

Keep the conditions and actions the next executor needs. For a repeatable mistake, capture its trigger, mistaken assumption, corrective action and a link to evidence or an automated check. Point to an existing SOP or test if it already teaches the action. An optional judgment may point to this SOP or a specific step. Keep the normal path's required conditions and actions, plus branch selection and guardrails, in the entry SOP. Following a link never authorizes execution. Suggest `maintenance:lessons` only for requested distillation or deeper analysis of repository mistakes. Never invoke it implicitly.

Link one-run facts to their source. Cite a fixed Git commit and path for implementation, and the retained readback or receipt for runtime or external facts. A validation record can list the object, result, scope and evidence link. Reuse existing locations without requiring a new lesson file, log or archive.

For example, if a running image differed from the updated configuration, instruct the executor to compare the running image ID with the candidate manifest before retesting and stop on mismatch. Link the original runs. A previous restart grants no permission to restart.

## Review and prune

Review a new draft in full. For updates, review changed and adjacent rules, affected commands, writeback destinations and references.

If authorized and supported, ask one read-only subagent in a fresh context to review the goal, candidate or diff, governing rules, execution entry points, and validation and archive locations. Withhold proposed deletions and conclusions. Allow inspection of sources, references and tests. Forbid writes and SOP execution. If delegation or isolation is unavailable, review directly to the same standard and disclose the actual mode and coverage.

- Check what removing each passage could change for the next executor. Preserve necessary triggers, inputs, artifacts, order, permissions, compatibility, evidence reuse and invalidation, validation, recovery and stops. Retain exact gates and build identities that distinguish same-version artifacts. Age, versions and hashes alone never justify removal.
- Walk the default path from the entry SOP and its named inputs. Walk each materially changed branch with its named references, including changes to routing, authorization, stops, evidence, or return points. Sample only equivalent variants and report what was not verified. Check that each link leads to an active instruction, a current writeback destination, or historical evidence as intended. Resolve affected anchors and inbound consumers before moving material.
- Check claims about current work, next steps and permissions. Split mixed passages by sentence. Link historical records for completed or superseded plans, stale queues, consumed grants, retired commands and task-only checkpoints. Preserve the original target and scope of spent grants as history. For a closed destination, point new results to the current task record and link the old result. This grants no writeback permission.
- Return only actionable findings with location, proposed disposition, reason, existing destination and rule to retain. Flag missing evidence and keep uncertain material. Report no findings briefly.

The main agent verifies findings and makes only authorized edits. Link existing authoritative records. Before moving unique material, check inbound links, anchors and any scripts or tests that read its path, heading or content. Preserve live entry points and constraints. Secure unique evidence with an authorized owner before pruning or leave it in place and report the blocker. Keep review sections and ledgers out of the business SOP.
