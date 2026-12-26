# Oh My Harness Repository Instructions

## Authority Map

- This file owns only repository-local routing and deltas. `agents/global-instructions.md` owns global behavior for all selected harnesses.
- `content-manifest.json` defines exports, compositions and runtime requirements. The [Python distributor](README.md#standalone-installation) owns target projection. The [runtime contract](README.md#python-helpers) governs bindings.
- `plugins/*/skills/*/SKILL.md` is the canonical skill catalog. Plugin manifests, marketplace state, generated metadata, caches and harness directories are projections.
- `README.md` owns release, migration and validation. Consult the [ADR index](docs/adr/README.md) for current decisions. Read only relevant records; use Git for replaced decisions when needed.

## Conditional Guidance

- Before committing or pushing changes to this repository, follow the commit attribution rule in [global instructions](agents/global-instructions.md). Never add a `Co-authored-by` trailer, even with the configured address.
- Before renaming, replacing or migrating repository-owned identifiers, paths, fields, events, skills or instruction identities, read `docs/agents/internal-identifier-evolution.md` and classify every scoped match before editing.
- Follow [upstream selection rules](docs/upstream/mattpocock/AGENTS.md) when editing Matt-derived skills in any functional package.

## Documentation version labels

Update living OMH documents in place. Keep descriptive filenames and headings free of draft counters (`revision 3`, `revision+3`, `rev-3`, `v3`). Cite iterations by commit, PR or date and releases by actual tag. See [lint scope and exclusions](scripts/version_label_rules.py). Public, persisted and upstream identities are outside this rule.

Only for a genuine external version or explicitly maintained compatibility edition, end the heading with `<!-- doc-version-label: allow v3; name the external contract or maintained edition -->`. This exempts only the named heading token, never drafts or filenames.

## Rules and what enforces them

After changes run `python scripts/check_architecture.py` before finishing, as CI does. Rule IDs below belong to this command. Errors exit 1. Length warnings are nonfatal. Never raise `scripts/architecture_baseline.json` to admit violations.

| Rule | Enforced by |
| --- | --- |
| Explicit UTF-8 for Python text (`encoding="utf-8"`) and PowerShell `Get-Content`. Respect per-file baseline counts. | `text-io-utf8` |
| Reconfigure stdout and stderr to UTF-8 in `omh.standalone.main` and `audit_docs.main` | `cli-stdout-utf8` |
| Python files warn above 500 lines, fail above 1000. Baselined files cannot grow. Put new behavior in new modules. | `file-length` |
| Closed commands use `parse_args`. Only `omh_runtime.main` may use `parse_known_args`. | `closed-argv` |
| Match `HARNESS_ROOTS`, `INSTRUCTIONS` and `--harness` choices in `omh/standalone.py`. Use one [OMH ID](docs/adr/0013-resolve-harness-ids.md) per harness. Exclude `omp` and `gemini` from OMH IDs. | `harness-identity` |
| `omh/` imports only the standard library. Keep developer dependencies in `requirements.txt` and `scripts/`. | `distributor-stdlib` |
| Pyflakes and Bugbear allow only exact baselined findings. | `ruff` via `ruff.toml` |
| Version labels in current Markdown filenames and headings | `doc-version-label` |
| Packaged content changes | Finish all source edits, run owning tests, then run `python scripts/update_plugin_generations.py` once. Never edit generations manually. |
| Verify a single current plugin identity after generation | `python scripts/check_plugin_generations.py` |
| Whitespace | `git diff --check` |
| Behavior | `unittest` suites in `README.md` |
