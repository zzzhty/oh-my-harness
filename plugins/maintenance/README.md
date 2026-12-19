# Maintenance skills

This plugin provides five distinct interactive workflows:

- `doc-alignment`: audit and align current guidance; inventory and curate project archives, including ADRs, within the requested scope.
- `housekeeping`: inventory and remove disposable workspace artifacts; leave project archives out of its inventory.
- [`test-curation`](skills/test-curation/SKILL.md): prune obsolete or redundant regression checks while preserving supported contracts and artifact verification boundaries.
- `skill-compressor`: reduce instruction size while preserving required behavior.
- [`lessons`](skills/lessons/SKILL.md) extracts reusable judgments from work experience or lessons from repository mistakes on explicit request. Use `workflow:sop` for repeatable procedures. Requested HTML uses the `summary` format.

Use `maintenance:lessons` in place of `maintenance:repo-lessons` or the earlier `maintenance:repo-lessons-lint`.
There is no alias. Managed refresh replaces unchanged files owned by OMH and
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
audited repository; there is no automatic discovery or migration of Watcher state.
The helper retains fresh audit/report generation, configured profiles and commit
thresholds while target repositories stay read-only. See its `references/doc-audit.md`.

OMH 1.1.0 removes `skill-maintainer` and its exclusive historical evidence and
proposal pipeline. Use the existing `mattpocock-skills:writing-for-agents` skill
for authoring or revising agent guidance. Its behavior and invocation policy are
unchanged. The maintenance skills retain their separate permission boundaries.
