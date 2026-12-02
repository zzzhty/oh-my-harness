# Changelog

## Unreleased

- Route archive inventory, disposition, and authorized pruning directly to doc-alignment. Housekeeping still inventories and removes disposable workspace artifacts, but does not scan project archives.

## 1.6.0 — 2026-11-30

- Support installer upgrades and rollbacks across historical Python package layouts. Check every indexed target against the pinned destination before switching; stop without changing the current checkout or installation if the destination does not support a target.

- Name the Copilot harness `copilot`. `copilot-cli`, `vscode`, and `copilot-desktop` are input aliases for that one target. Skills project to `${COPILOT_HOME:-~/.copilot}/skills`, and global instructions project to `copilot-instructions.md` in that root. A stored `copilot-cli` id is read as `copilot`.
- Retire the unpublished Rust launcher alternative and its CI job ([ADR 0039](docs/adr/0039-static-rust-omh-manager.md)). Keep the Python distributor, existing bootstrap scripts, and POSIX shim.

- Rename `maintenance:repo-lessons-lint` to `maintenance:repo-lessons`. Distill what the next agent should do without creating history logs, and keep the two-occurrence evidence gate for new enforcement.

- Review and prune new or updated `workflow:sop` documents before handoff. Keep live execution rules in the SOP and route one-off evidence and obsolete plans to their existing owners.

- Close completed work without a new archive entry by default. Link retained evidence and route archive curation from housekeeping to doc-alignment without modifying archives during routine cleanup.

- In scoped closeout, inventory redundant prose and hand authorized edits from housekeeping to doc-alignment. Align active technical prose without losing execution rules or evidence.

- Add an explicit ADR consolidation branch to doc-alignment: present one current decision line without silently resolving conflicts or trimming historical records.

- Route subagent guidance through the distributed delegation policy and the installed orchestration skill instead of a retired Codex support path. Keep only open work in the TODO index.

## 1.5.0 — 2026-11-24

- Extend `doc-alignment` with scoped ADR curation: keep current constraints discoverable without reading superseded decisions by default.
- Add explicit-only `workflow:reframe` and `workflow:sharpen`, adapted from Lauren Tan’s pstack under the MIT License. The skills return a rewritten brief or prompt without executing it. The source catalog now contains 30 skills.
- `omh uninstall` removes only a harness target and leaves the `omh` command in place. `omh self uninstall` removes that owned command; harness targets and runtimes stay.

- Add the build-from-source Rust manager for managing its own binary, pinning Python and verifying tagged content before handing off to the standalone Python distributor. The existing shell and PowerShell bootstrap path remains available.
- Fix runtime argument forwarding: pass `--python` to runtime-preparing operations only and verify target status after a content update. Restore cross-platform CI coverage for package identity and isolated Windows homes.

## 1.4.0 — 2026-11-24

- Replace `long-running-goal` and its templates and checkers with the explicit `long-running-task` skill. Work directly with a brief checkpoint by default; explicitly opt into a host-native `/goal`, detached execution, or multi-agent orchestration. SOP and Prompt Strategy follow the same routing. There is no legacy alias or automatic conversion of project documents or native Goal state.
- Keep `research`, `orchestrate-subagents`, and `skill-guide` independent. Align the one-line acceptance format in `to-spec` and `triage` without sharing an installed dependency or changing their authorization boundaries.
- Keep implementation unstaged by default. Separate diagnosis or verification from application repair, redact verification evidence, and keep HITL input to hidden y/n choices with LF and CRLF support. Triage outcome approval does not authorize individual writes. Personal teaching records, local prototypes, and temporary handoffs keep distinct privacy and publication boundaries.
- Keep doc-alignment and HTML summaries inside their selected scope; normalize partial validator output on timeout, and keep housekeeping status reads from refreshing the Git index. Repository lessons still require firsthand evidence from at least two separate historical occurrences, without carrying those commit references into `AGENTS.md`. New commits use the target repository's effective `git config user.email` only, without co-author trailers.
- Honor `omh status --harness` for overviews; after writing, bootstrap installers verify each exact selected target and report failures as nonzero without undoing completed writes.

## 1.3.0 — 2026-11-19

- Load `tdd` from `implement` only when the user or agreed spec requires test-first work; ordinary implementations still verify changed behavior. Close actionable review findings before handoff.
- Remove the standalone `pr` skill. Writing a pull request description is ordinary model work, so its guide is not retained.
- Replace `mattpocock-skills:ask-matt` with explicit-only `workflow:skill-guide`. It chooses from skills the active harness already exposes, and it can recommend no skill. That step left the hub catalog at 31 skills, including 18 Matt skills.
- Remove `grill-me`. An interview uses `grilling`; a working directory does not by itself write a glossary or ADR. Fold `improve-codebase-architecture` into `codebase-design` as an explicit architecture review; loading that skill for vocabulary does not start the review. Compress `grill-with-docs`, `to-spec`, `implement`, `research`, `writing-for-agents`, and `handoff` without removing those entries. That step left the hub catalog at 29 skills: maintenance 4, workflow 9, and 16 Matt skills.
- Remove the callable `workflow:scope-discipline` skill. Its necessity gate stays a long-running-goal reference, not a user-invoked skill. Compress `orchestrate-subagents` to its assignment contract. The hub catalog is 28 skills: maintenance 4, workflow 8, and 16 Matt skills.
- Check `--harness` choices on their own, including when a short flag precedes `--harness`.

## 1.2.0 — 2026-11-14

This is the source content version after the published 1.1.1 reissue. The retracted historical 1.2.0 entry later in this file keeps its original wording.

- Add explicit-only skills `repo-lessons-lint` (maintenance), `blast-radius` and `create-verification-skill` (workflow), adapted from pstack under the MIT License, Copyright (c) 2026 Lauren Tan, each with a `NOTICE.md`. Fold `principle-attack-the-premise` into `mattpocock-skills:diagnosing-bugs`. The hub catalog is 32 skills.

- Add the Windows bootstrap installer `install.ps1`, the twin of `install.sh` (ADR 0036). It probes Python ≥ 3.11 (and a usable venv), verifies the release's `omh-<tag>.ref` asset, clones into the profile's `.oh-my-harness/repo`, and installs or refreshes each harness through the standalone CLI. `omh update [--to <tag>]` from that managed clone delegates to `install.ps1` via `powershell` or `pwsh`; any other checkout still fails with `OMH_SOURCE_NOT_MANAGED`. POSIX `omh update` still delegates to `install.sh`. `install.sh` joins the indexed harnesses with commas so an upgrade refreshes every one of them.
- Support relocated Python builds (uv-managed CPython) as first-class bootstrap interpreters through verification-gated seeding (ADR 0037): `prepare` seeds with `venv --copies` and probes the result, and only on failure removes the venv executables and reseeds with `--symlinks`, probing again — the winning strategy is recorded in the runtime marker and both strategies failing stays a hard error. `install.sh` and `install.ps1` mirror the same two-strategy probe, so a uv default `python3` now bootstraps directly. Symlinked runtimes depend on the base interpreter's continued existence; the next `verify`/`prepare` detects uv pruning and demands a re-bootstrap.
- Add the `install.sh` bootstrap installer and split the lifecycle verbs (ADR 0036). `curl …/install.sh | sh` probes the interpreter (≥ 3.11, able to seed a usable venv), verifies the release's `omh-<tag>.ref` asset against the tag, clones into `~/.oh-my-harness/repo` and installs each requested harness; re-running it upgrades the clone in place and refreshes every indexed target. `omh update [--to <tag>]` delegates to the tree's `install.sh` from the managed clone only (elsewhere it fails with `OMH_SOURCE_NOT_MANAGED`); the target-only operation is now `omh refresh` (previous `update` semantics, any checkout), and `plan --operation` reads `install|refresh|uninstall`. The CLI still carries no git or network logic; releases upload the one-line ref asset.
- Harden the runtime protocol CLI: unknown arguments on `prepare`/`verify` and a missing `--request`/`--binding` are usage errors (exit 2) instead of surfacing as misleading `NoneType`/`KeyError` protocol failures, and every flag carries help text. `run` startup failures now print their `{"error": ...}` envelope to stderr, keeping the helper's stdout as the caller's result channel; `prepare`/`verify` envelopes and their exit-zero semantics are unchanged (ADR 0030). README documents both CLI contracts side by side.
- Give every standalone validation failure a specific error code instead of the runtime default: `OMH_CONTENT_INVALID` (malformed manifest, composition, packages, skills, or a manifest without `runtimeGroups` — previously `OMH_INVALID` via `KeyError`), `OMH_FILE_INVALID` (unusable or oversized owned files and transaction caps), `OMH_RECEIPT_INVALID` (receipt or recovery-journal validation), `OMH_PATH_INVALID` (path shape and manager/target separation), `OMH_STATE_CHANGED` (target changed between planning and writing) and `OMH_ENVIRONMENT_INVALID` (stream reconfiguration failures, previously `OMH_INVALID`). The documented `HARNESS_*` codes are unchanged; README now lists the full code table.
- Rework the CLI grammar into subcommands (ADR 0035): each command owns its flags (`omh <command> --help` lists exactly what it takes), `--source`/`--home` parse before or after the command, and flag combinations that never applied to a command (`--operation` on `status`, `--offline` on `plan`) are usage errors with exit 2 instead of being silently ignored.
- Make every command readable by default with `--json` for the machine form (ADR 0035): `plan`, `prepare`, `install`, `update`, `uninstall` and `recover` print a one-line human summary; their `--json` shapes are unchanged.
- Note the installed harnesses on stderr when a target command defaults to codex, the home indexes other harnesses, and no codex receipt exists; suppressed under `--json`.
- Report runtime errors as JSON on **stderr** (exit 1) instead of stdout, keeping stdout a parseable result stream for pipes and scripts; usage errors stay argparse text on stderr with exit 2. stdout and stderr are both reconfigured to UTF-8.
- Rework the human `omh status` layout: per-target marks `✓` clean, `!` drift or foreign/missing receipts, `✗` recovery pending with the `omh recover` command to run; healthy targets collapse to one `clean` line instead of repeating "recovery not required", and truncated drift lists point at `omh status --json`.
- Print TTY-gated runtime preparation progress (`[1/2] preparing runtime 'workflow' ...`) to stderr during `prepare`/`install`/`update`.
- Document the whole `omh` CLI surface in `--help`: user-facing description, a per-command list and exit-code semantics; every flag now states its default, absolute-path requirement and which command it applies to.
- Make the README quick start copy-runnable (`cd` into the checkout, real `python3`), document `plan --operation` and `--source`, add concrete `recover` guidance, state the `~/.local/bin` `PATH` prerequisite and multi-target shim removal, list `~/.grok` among probed status roots, and replace the nonexistent `HARNESS_RUNTIME_PROVIDER_REQUIRED` reference with the codes actually reported. Rename the leftover planning section so the file has one `Unreleased` heading.
- Add the `grok` target (Grok Build): skills project into `~/.grok/skills`, global instructions project as `~/.grok/AGENTS.md`, and sibling rule files Grok also scans (`Claude.md`, `AGENT.md`) fail closed as shadows. Status probing covers `~/.grok`.
- Quote the POSIX `omh` shim with `shlex.quote`, so a checkout path that contains quotes, `$()`, or non-ASCII characters is passed to Python literally.
- Create standard-library runtime groups with `venv --without-pip`. Groups with a hashed lock still install with pip. A failed runtime process keeps the stderr and stdout tails instead of discarding them.
- Include runtime group id and `pyvenv.cfg` version in `omh status --json`, matching the human summary (ADR 0034).
- Hold a non-blocking home lock around `targets.json` and `runtime-state.json` updates. The per-target lock stays fail-closed and does not wait.
- Bind installed helpers through one `OMH_SHARED_SCRIPTS` assignment that points at `.omh-support/<package>`.
- Reject goal-sequence links that resolve outside the sequence directory, and report documentation links that resolve outside the repository.
- Rework the status surface (ADR 0034): without `--skills-root`, `omh status` lists every installed target (home `targets.json` index plus default-root probing, receipts verified live as installed/foreign/other-home/missing), prints a human-readable summary by default and machine JSON with `--json`, and exits 0 only when all targets are clean. Text output is UTF-8 on every platform (Windows pipes previously encoded it in the ANSI codepage). Fixed the CLI program name in help output.
- Add the POSIX `omh` launcher shim (ADR 0033): `install`/`update` write a managed marker-carrying pointer script into `~/.local/bin` (absolute `--bin-dir` override), recording the installing checkout and interpreter. Static pointer only — no state, self-update or manager; unowned `omh` files fail closed with `HARNESS_CONFLICT`, `uninstall` removes an owned shim. Windows keeps the full `python -B -m omh` command.
- Restore global-instructions distribution through the standalone distributor (ADR 0032): `agents/global-instructions.md` is projected as `AGENTS.md` (codex) or `CLAUDE.md` (claude-code) beside the skills root, as an owned managed file with drift detection, journal rollback and uninstall cleanup. Unowned or user-modified instruction files and shadowing `AGENTS.override.md` fail closed with `HARNESS_CONFLICT`; older receipts gain the file on the next update. Historical basis: the v1.0.0 `0b5f4dd` machinery.
- The OMH standalone distributor (`python -m omh`) is the sole distribution channel (ADR 0031).
- CI validates the standalone path end to end through `scripts/check_standalone_distribution.py`.
- Retire the `.omh` archive/lock release path: a release is a tagged source checkout installed from a verified source tree. Published historical archives remain immutable.
- Update README, root authority map, glossary, Codex support notes and plugin READMEs to the single-distributor boundary.

## 1.2.0

> **Retracted release.** ADR 0029 records that this 1.2.0 tag, release, and assets were deleted. The bullets below are unchanged historical wording, not a current distribution channel.

- Publish versioned OMH content under a shared export/import contract.
- Retire the Python installer and automatic skill-watcher collector/hooks.
- Preserve 30 skills, four independent maintenance workflows, catalog-only runtime access, and ADR 0027 historical evidence semantics.
- Separate content declarations, immutable locks and installation receipts; imported content does not enable hooks.

## Historical planning notes (pre-rebuild)

The completed [development timeline](https://github.com/zzzhty/oh-my-harness/blob/a252da9ba6627676b6100b61f1db6dc6ea41902a/docs/todo/README.md#development-timeline) and [installer recovery handoff](https://github.com/zzzhty/oh-my-harness/blob/a252da9ba6627676b6100b61f1db6dc6ea41902a/docs/todo/installer-recovery.md#handoff) remain available in Git. They describe the pre-rebuild repository and are not current instructions or validation.

> **Not current work.** These notes are leftover planning, kept verbatim. Oh My Pi and OpenClaw are not standalone harness targets. Current distribution is `python -m omh` for `codex` and `claude-code` (ADR 0031).

- Prioritize declared, authorized SOP recovery before stopping on recoverable validation failures; keep explicit stops and report-only boundaries, and clarify that failed Goal gates pause dependent steps while authorized current-milestone repairs continue.
- Add an Oh My Pi agent distribution (`oh-my-pi`, input alias `omp`) projecting skills and a managed `AGENTS.md` into the native `~/.omp/agent` directory, sharing `PI_CODING_AGENT_DIR` with `pi-agent` under the existing shared-resource rule.
- Add an explicit OpenClaw skills-only distribution using the existing owned directory projection lifecycle, with state, profile and home overrides and isolated-home regression coverage.
- Keep public status, version, check, and doctor read-only and usable while a mutation lock is held; report degraded runtime failures without implicit repair.
- Preserve pure JSON stdout for status/version and move command/bootstrap diagnostics to stderr.
- Avoid creating or modifying manager locks during install, refresh, and remove dry-run previews.
- Cover installed launchers with isolated-home regression tests for JSON, broken runtimes, concurrent locks, and no-write previews.

## 1.0.0 — 2026-08-24

First formal release of `oh-my-harness`.

- Establish one registry-selected distribution across Codex, ZCode, Claude Code, Copilot CLI, Gemini CLI, and OpenCode.
- Provide the manager-owned `~/.oh-my-harness` installation, upgrade, recovery, launcher, and tooling-runtime contracts.
- Package the Watcher, Workflow, and unchanged Matt Pocock skill mirror through the local Codex marketplace.
- Harden interrupted-install recovery against linked manager roots, dirty or remote-drifted checkouts, and revision changes during refresh.
- Introduce content-derived plugin generations and a release-level distribution identity so equal versions cannot silently represent different plugin content.
- Make `omh` the post-bootstrap lifecycle manager with `install`, `refresh`, explicit `refresh --repair`, `remove`, and transactional `update`.
- Add rolling manager/desired/per-harness receipts, a cross-process mutation lock, update journaling and recovery, and manager repair/uninstall flows.
- Move public launchers to a manager-home bootstrap shim so tooling repair and exact checkout reconstruction remain available outside the managed repository.
