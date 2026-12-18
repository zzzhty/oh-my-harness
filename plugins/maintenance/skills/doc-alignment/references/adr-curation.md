# ADR Curation

`mattpocock-skills:domain-modeling` owns writing and replacing ADRs. This reference checks whether a scoped alignment or accepted replacement can safely remove an old record. An audit is read-only; neither a drift finding nor a request to summarize a decision grants authority to delete a file.

## Classify decisions, not filenames

Start from current entry points and the requested decisions. Use accepted decisions, governing docs, code, tests, and supported release obligations. Code shows observed behavior, not approval. Keep proposed or disputed choices out of current guidance, and keep unresolved constraints visible.

- **Current:** keep it reachable from the relevant owner.
- **Superseded or retired:** verify the replacement or retirement. No current-tree history is required for a fully replaced record when removal is authorized and the checks below pass.
- **Mixed or unverified:** do not remove the file while it still holds an unreplaced decision or unresolved evidence. Align only confirmed parts.

Routine alignment is not a scan of historical ADRs. In report-only mode, return the scoped findings, proposed dispositions, and any blockers. Do not edit target files.

## Keep ADR identifiers stable

For numbered ADRs, the number identifies a decision, not its position in the index. When editing the same decision, keep its identifier and path. When retiring it, leave the gap: do not renumber or reuse identifiers. Give a new decision the next number after the highest assigned in the current numbering sequence in retained Git history, not the highest still visible in the index. If the repository explicitly migrated to a new sequence, distinguish older identifiers by their pinned baseline. When a historical reference is needed, cite the fixed commit and original path.

For repositories without numbered ADRs, keep the existing naming scheme and never reassign an old identifier to a different decision.

## Before deletion

1. Confirm that the repository allows removal, the change is authorized, and every decision in the record is replaced or retired. Keep the record when the evidence is unclear.
2. Move any still-needed compatibility, migration, rollback or execution rules to the current owner. Retain unique required runtime evidence at its authorized, accessible destination; a source commit does not establish a runtime result. Verify the original ADR can be recovered at its path in a retained, reader-accessible pre-deletion commit.
3. Update current navigation and inbound references; check links, published paths, anchors, and direct readers such as scripts and tests. If a real dependency cannot be migrated, keep its required content or, where sufficient and allowed, a minimal compatibility pointer. Do not keep a pointer or make an archive just to record history.
4. Verify one current task reaches the governing rule without old text, and verify any required evidence and the original ADR are retrievable. Check the affected links and consumers. No new history ledger or repository-wide cleanup.

## Explicit consolidation

When explicitly asked to reconcile related decisions, propose or write one current decision line for the confirmed parts, using the existing lead ADR or one successor. State conflicts rather than silently resolving them. A request to consolidate does not itself authorize deleting prior records; apply the same checks above to any removal in scope.
