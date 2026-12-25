# Maintenance skills

Maintain project assets and agent guidance. Choose the workflow that fits the task.

## Project maintenance

- [`minimality`](skills/minimality/SKILL.md) checks whether a change needs to connect to existing code, data or execution paths, even within one component. See [when to audit or skip](skills/minimality/SKILL.md#choose-the-scope).
- `doc-alignment`: audit and align current guidance; inventory and curate project archives, including ADRs, within the requested scope.
- `housekeeping`: inventory and remove disposable workspace artifacts; leave project archives out of its inventory.
- [`prune-checks`](skills/prune-checks/SKILL.md): simplify tests, CI, PR and release checks without weakening acceptance.
- [`lessons`](skills/lessons/SKILL.md) extracts reusable judgments from work experience or lessons from repository mistakes on explicit request. Use `workflow:sop` for repeatable procedures. Requested HTML uses the `summary` format.

## Agent maintenance

- `compress-skill`: reduce instruction size while preserving required behavior.
- `writing-for-agents`: author and review agent guidance.
- `optimize-prompt`: evaluate and improve agent behavior.
- `retro`: explicitly requested session retrospective.

Managed refresh replaces unchanged files owned by OMH and
stops on edited managed files. Update external callers or manual installations
separately; OMH does not rewrite project instructions or native sessions. To
roll back a managed installation, refresh from the previous compatible source
after reviewing the plan.

The audit and validation helpers belong to their consuming skills. Installing
skills through the standalone distributor needs no Python on `PATH`, and
preparing a runtime never enables hooks.

`doc-alignment` owns `skills/doc-alignment/scripts/audit_docs.py`, its sibling
`doc_alignment/` modules and `config/repos.example.json`. Resolve that skill's
directory before running `sh "$omh_runtime" maintenance scripts/audit_docs.py`, with
the owner-installed `.omh-runtime` launcher bound to the prepared `maintenance`
interpreter. Set an explicit `--state-dir` or `DOC_ALIGNMENT_STATE_DIR` outside the
audited repository.
The helper retains fresh audit/report generation, configured profiles and commit
thresholds while target repositories stay read-only. See its `references/doc-audit.md`.

Use `maintenance:writing-for-agents` for authoring or revising agent guidance. The maintenance skills retain their separate permission boundaries.
