# Subagent Orchestration Follow-Up

`agents/global-instructions.md` owns global delegation authority and failure consequences, root `AGENTS.md` owns repository-local routing, `agents/operating-principles.md` maps Codex support paths and assignment permissions, and `workflow:supervise` owns outcome supervision and bounded assignments. This note tracks only evidence-driven improvements to this workflow.

## Future Scope

- Compare the skill with and without the optional Codex advisory hook in isolated sessions; measure actual corrective decisions, redundant reviews and missed acceptance. No automatic hook installation until improvement is established.
- Collect real read-only review runs for broad PR, branch, architecture, skill, prompt, docs, and contract tasks; use the evidence to refine recipes only when a repeated failure or friction pattern exists.
- Decide whether repeated validated assignment prompts require custom-agent TOML, and document model, sandbox, availability/fallback behavior, write-conflict handling, sync validation, rollback, and parent integration before adding any preset.
- Mine Superpowers only for targeted workflow ideas such as staged implementer, specification review, and quality review, while preserving `workflow` as the owner and avoiding duplicate orchestration layers.
- Keep parent ownership of outcome, dependencies, write-scope decisions, integration, validation, and user-facing conclusions. Evaluate supervision against observed drift before adding orchestration mechanisms.

## Non-Goals

- Importing Superpowers wholesale.
- Adding custom-agent TOML before `task_name` assignments plus prompt-declared permissions prove insufficient in repeated real runs.
- Expanding read-only review authorization into implicit mutation.
- Reopening the S1 instruction ownership or entry-interface design without regression evidence.
