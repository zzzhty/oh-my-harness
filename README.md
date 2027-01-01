# Oh My Harness

Oh My Harness (OMH) installs and manages agent skills and shared instructions
for Codex by default. Browse skills, preview file changes and check each
installation for drift from one CLI. [Other harnesses](#optional-harnesses) are opt-in.

[Install](#standalone-installation) · [Inspect](#inspect-skills-and-changes) · [Update](#managed-updates) · [Recover](#recovery-and-conflicts) · [Develop](#working-from-source) · [Release notes](docs/releases/0.1.0.md)

## What's included

The [default collection](content-manifest.json) contains 30 skills.

| Package | Skills | Examples |
| --- | ---: | --- |
| [Maintenance](plugins/maintenance/README.md) | 9 | Maintain project assets, verification and agent guidance. |
| [Workflow](plugins/workflow/README.md) | 6 | Supervise subagents, coordinate delivery and write operating procedures. |
| [Engineering](plugins/engineering/README.md) | 15 | Explore problems, design, implement and verify software. |

The [global instructions](agents/global-instructions.md#minimality) call for a
[minimality review](plugins/maintenance/skills/minimality/SKILL.md) before
connecting new work to existing code, data or execution paths. A small,
low-risk experiment can skip the review if it answers a bounded question and
can be undone independently. Assess larger or uncertain changes even in isolation.

Use native harness execution for sustained work. [Execution focus](agents/global-instructions.md#execution-focus) guides scope and progress in both direct and delegated work. Use [supervise](plugins/workflow/skills/supervise/SKILL.md) for explicitly requested independent planning, progress monitoring and stage acceptance or delegated work. Native Goals, background work and delegation each require separate authorization ([ADR 0011](docs/adr/0011-use-native-goals-for-long-running-tasks.md)).

## Standalone installation

Install Git, curl and Python 3.11 or newer. The installer uses
[`python -m omh`](docs/adr/0004-sole-standalone-distribution.md) to install
the collection and [global instructions](agents/global-instructions.md).
It leaves client settings and shell startup files alone by default.

A fresh install defaults to **Codex only**. It places skills in
`~/.codex/skills` and global instructions in `~/.codex/AGENTS.md`.
Both examples explicitly select Codex so a previously set `OMH_HARNESS`
cannot add other targets.

### POSIX

```sh
curl -fsSL https://raw.githubusercontent.com/zzzhty/oh-my-harness/main/install.sh | \
  OMH_HARNESS=codex sh
"$HOME/.local/bin/omh" status
```

To opt into [PATH setup](#posix-launcher), replace the final `sh` on the
installer line with `sh -s -- --add-to-path zsh` or `sh -s -- --add-to-path bash`.

### Windows

Use Windows PowerShell 5.1 or PowerShell 7. For PowerShell 7, use `pwsh`
in place of `powershell` below.

```powershell
$env:OMH_HARNESS = 'codex'
$installer = Join-Path $env:TEMP 'omh-install.ps1'
Invoke-RestMethod https://raw.githubusercontent.com/zzzhty/oh-my-harness/main/install.ps1 -OutFile $installer
powershell -NoProfile -ExecutionPolicy Bypass -File $installer
& "$HOME\.local\bin\omh.cmd" status
```

These download commands use the published GitHub repository. To test an
unpublished checkout, use the [local CLI](#working-from-source).

The stable installer checks the release tag against its `omh-<tag>.ref`
asset, puts the managed checkout in `~/.oh-my-harness/repo` and verifies
the selected targets. The selected release must include the current bootstrap
entrypoint; until such a release is published, use development installation.
Check that each target is clean, then confirm skill discovery in your client. On Windows, add the launcher directory to your user PATH to run the examples below as `omh`, or invoke the command by its absolute path.

### Optional harnesses

Codex is the default. To choose targets on first install, set `OMH_HARNESS`
to a comma-separated list. Include `codex` to install Codex alongside other
harnesses. Managed updates refresh the targets registered in that home.

The **OMH ID** is the identifier OMH stores in `targets.json` and reports in
`omh status`. The CLI and installer accept IDs from either column. Every ID
in a row selects [the same target](docs/adr/0013-resolve-harness-ids.md)
for a given skills root.

| Harness | OMH ID | Also accepted | Default skills directory | Instructions |
| --- | --- | --- | --- | --- |
| Codex (default) | `codex` | — | `~/.codex/skills` | `AGENTS.md` |
| Claude Code | `claude` | `claude-code` | `~/.claude/skills` | `CLAUDE.md` |
| Grok Build | `grok` | — | `~/.grok/skills` | `AGENTS.md` |
| [GitHub Copilot](docs/adr/0012-use-copilot-as-the-harness-id.md) | `copilot` | `copilot-cli`, `vscode`, `copilot-desktop` | `~/.copilot/skills` | `copilot-instructions.md` |
| [Pi](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/configuration.md) | `pi` | `pi-agent` | `~/.pi/agent/skills` | `AGENTS.md` |
| [OpenCode](https://opencode.ai/docs/skills/) | `opencode` | — | `~/.config/opencode/skills` | [`AGENTS.md`](https://opencode.ai/docs/instructions/) |
| [Google Antigravity](https://antigravity.google/docs/skills/) | `antigravity` | — | `~/.gemini/config/skills` | [`GEMINI.md`](https://antigravity.google/docs/rules/) |

An absolute `COPILOT_HOME` replaces `~/.copilot`. An absolute
`PI_CODING_AGENT_DIR` replaces `~/.pi/agent`. Antigravity uses its global
config directory. OpenCode uses the absolute `OPENCODE_CONFIG_DIR` if set,
otherwise `$XDG_CONFIG_HOME/opencode` if set, otherwise `~/.config/opencode`
(on Windows, relative to the user profile instead of the Unix home). OMH
leaves OpenCode configuration, credentials, agents, sessions, and other skills
in place. OpenCode V2 natively reads the existing `disable-model-invocation`
flag and supports explicit `@skill-id` loading. A project or explicitly
configured skill with the same ID can override the global copy; OMH does not
change those sources or the user's native permission policy. Use a fresh
OpenCode session to verify the installed catalog and effective instructions.

```sh
omh install opencode
omh status opencode
omh refresh opencode
omh uninstall opencode
```

To install OpenCode directly from the development branch, bootstrap with
`OMH_HARNESS=opencode` and `--dev` (`-Dev` on Windows).

Use `--skills-root /absolute/path/skills` for a custom target. The
[instructions file](docs/adr/0005-standalone-instruction-projection.md)
sits beside that directory. The Codex support note stays in the repository.

## Inspect skills and changes

```sh
omh list
omh list minimality
omh status
omh plan --operation refresh --harness codex
```

| Command | What to look for |
| --- | --- |
| `list` | The source catalog by package. Use `maintenance:minimality` to qualify a skill name. |
| `status` | Manager and source versions, update mode, managed commit and live target health. |
| `plan` | Proposed additions, updates and removals by skill, instructions, shared files, runtime and receipt. Choose `install` (default), `refresh` or `uninstall` with `--operation`. |

All three commands are read-only. They never prepare environments or run pip.
Use `omh <command> --help` for command-specific options.

### Reading status

`status` checks the targets in `targets.json` and probes the default roots.
The [live receipt](docs/adr/0007-status-surface-and-target-index.md) establishes
ownership. A checkout version alone cannot identify which release installed a skill.

| Indicator | Meaning | Next step |
| --- | --- | --- |
| ✓ | Installed and clean | No action needed. |
| ! | Drift or a foreign, other-home or missing receipt | Check the owner and inspect the plan before writing. |
| ✗ | Interrupted transaction | Run the recovery command shown for that target. |

Use `--harness codex` to filter by harness or `--skills-root` for an exact
target. A clean overview exits 0, including an empty unfiltered overview.
An unmatched harness filter or a target needing attention exits 1.

### Apply changes to one target

```sh
omh plan --operation refresh --harness codex
omh refresh --harness codex
omh status --harness codex
```

`refresh` applies the selected checkout, restores missing files and can
install an absent target. To remove a target, preview with
`omh plan --operation uninstall --harness codex`, then run
`omh uninstall --harness codex`. Repeat any custom `--skills-root` on both
commands. Uninstall removes owned skills and instructions, leaving unrelated
files, the launcher and Python environments in place.

`install`, `refresh`, `plan` and `update` accept `--force` to overwrite
conflicting unowned files, locally drifted managed files, and shadowing
instruction files at paths OMH needs to write. Without `--force`, those
conflicts still fail closed. `--force` never follows links, never skips
path checks, and never deletes unrelated user skills. Preview with
`omh plan --force` before writing. Install and refresh plans check the default
or recorded launcher location; repeat any custom `--bin-dir` on both commands.
Unowned launchers (including the Windows helper) remain protected even with
`--force`. The plan does not validate optional PATH changes.

## Managed updates

Run `omh update` to fetch the selected source and refresh all indexed
targets, including custom roots. Run the managed launcher outside a
developer checkout. For local changes, use [refresh from source](#working-from-source).

| Command | Source for this run | Saved mode after success |
| --- | --- | --- |
| `omh update` | Saved mode, initially the latest verified release | Unchanged |
| `omh update --to <tag>` | Specified verified release | Unchanged |
| `omh update --stable` | Latest verified release | Stable |
| `omh update --stable --to <tag>` | Specified verified release | Stable |
| `omh update --dev` | Fetched `main` commit | Development |
| `omh update --force` | Same source as the current mode | Unchanged; overwrite target conflicts |

The installer stops for local changes or extra files (including ignored
files) in the managed checkout. A malformed index or unsupported target
blocks the switch. Choose a compatible release or explicitly uninstall the
unsupported target through its owner. Reuse the original skills root.
Every supported source must include `omh/bootstrap.py`. A source without
that entrypoint is rejected before publishing or switching the checkout,
with or without `--force`.

Verification runs on each selected target after writes finish. If it fails,
the command names the affected target and exits nonzero. Completed writes
remain in place. Inspect `omh status` before retrying.

### Development updates

Development mode trusts the Git remote and follows `main` even when
`VERSION` stays the same. It uses the managed checkout's `origin` unless
`OMH_REPO` overrides it for one run. There is no release fallback.
Do not combine `--dev` with `--to`.

For a fresh development install, use an empty OMH home and a trusted checkout.
Run `./install.sh --dev` or
`powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Dev`.
Leave `OMH_VERSION` and `OMH_REF_URL` unset.

On POSIX, fix preflight errors and retry. If installation stopped after
writes began, follow the printed recovery commands for each unfinished
target, including any requested PATH setup on the last target. Then select
development mode. With a nonempty index, `omh update --dev` alone refreshes
only indexed targets.

## POSIX launcher

`install` and `refresh` write an `omh` launcher in `~/.local/bin` or the
absolute directory selected with `--bin-dir`. If the current `PATH` does
not select it, the command reports the problem on stderr. The bootstrap
prints this hint once across multiple targets. If another `omh` takes
precedence, check the selected path with `command -v omh` and adjust your
PATH order. OMH leaves existing user entries in their original order.
With `--json`, inspect `launcher.path`, `launcher.onPath` and, when another
executable wins, `launcher.shadowedBy`.

For an installed Codex target, choose **one** command for your shell.

```sh
"$HOME/.local/bin/omh" refresh codex --add-to-path bash
# Or, for Zsh:
"$HOME/.local/bin/omh" refresh codex --add-to-path zsh
```

`sh install.sh --dev --add-to-path zsh` also works for a fresh development
install. Bash uses `~/.bashrc`.
Zsh uses `~/.zshrc` unless an exported `ZDOTDIR` points to an existing
absolute directory, in which case OMH uses `$ZDOTDIR/.zshrc`.

Explicit setup refuses linked startup files and files owned by another user.
An existing correct OMH entry needs no write, even in a read-only file.
If an existing file needs a change but cannot be opened for writing, the
installer stops before committing target changes.
The launcher directory must belong to you or root and must exclude group
and other writes. Its ancestors must also be trusted. A sticky ancestor such
as `/tmp` may contain a private installation. OMH leaves existing permissions
alone. Choose a private `--bin-dir` if the requested directory is unsafe.

The guarded shell block uses `$HOME` for paths inside the user home and an
absolute path for directories outside it. Changing directories replaces intact
OMH entries with one block; matching entries and user-edited code are
preserved. Open a new interactive shell to apply the change. JSON reports `launcher.startupFile`, `launcher.appended` and
`launcher.pathAction` (`appended`, `updated` or `unchanged`). `onPath`
describes the installing process.

The launcher points to the installing checkout and interpreter. OMH refuses
to overwrite an unowned command. Target uninstall leaves the launcher.
`omh self uninstall` removes only the owned launcher and its record.
Remove the block headed `# oh-my-harness` manually if no other tool
needs that directory ([ADR 0006](docs/adr/0006-standalone-launcher-shim.md)).

## Windows launcher

`install` and `refresh` create `omh.cmd` and its adjacent
`omh-launcher.ps1` in `%USERPROFILE%\.local\bin`, or the absolute
directory selected with `--bin-dir`. Windows refreshes reuse the recorded directory; to relocate it, uninstall the owned launcher first. The command works from PowerShell
and Command Prompt; it uses the selected interpreter and checkout, not the
current directory or a Python on PATH. For example:

```powershell
& "$HOME\.local\bin\omh.cmd" status
```

For development installs of the current source, use the installer with `-Dev`.
By default OMH reports a missing or shadowed PATH entry without modifying
Windows user or system environment settings. Opt in explicitly:

```powershell
& "$HOME\.local\bin\omh.cmd" refresh codex --add-to-path user
# Fresh development installation:
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Dev -AddToPath
```

Choose a trusted local launcher directory. This appends it to the current user's registered Path,
preserving existing entries, expandable references and order. It does not
rewrite the machine PATH, PowerShell profiles or the current process PATH.
Open a new terminal; if an application has not refreshed its environment,
restart it or sign out and back in. Check with `Get-Command omh` or `where.exe omh`.
Existing command shadowing is reported, not automatically reordered.
JSON reports `launcher.pathScope`, `launcher.pathAction` and
`launcher.environmentNotified` for an explicit setup. `onPath` and
`shadowedBy` describe the current process's executable search, not aliases.

Target uninstall leaves both launcher files. `omh self uninstall` removes
only the owned command, companion and receipt. Unowned files are refused;
the user PATH entry is left intact.

## Recovery and conflicts

OMH records managed paths, file digests and the target owner in
`.omh-owner.json`. The shared `.omh-owner.lock` serializes writes.
A refresh preserves unrelated files and empty directories. OMH refuses
to overwrite unowned files, replace edited managed files or install
instructions alongside a shadowing file such as `AGENTS.override.md`.
Pass `--force` on `plan`, `install`, `refresh` or `update` to replace those
conflicting paths. Other owner, recovery, receipt and path errors still stop.

### Interrupted writes

Failed writes roll back through a journal. After an interruption, run
`omh status` and follow the recovery command for the affected target.
For example, use `omh recover --harness codex` for the default Codex target.
Repeat the original `--home` and `--skills-root` overrides. Recovery defaults
to Codex. Rollback stops on conflicting edits. Once a write is committed,
recovery finishes cleanup and preserves later changes.

### Migrating a previously managed installation

Before switching managers, complete recovery and uninstall through the owner
of the existing installation. Check for remaining receipts and native plugin
configuration. The standalone installer rejects unresolved ownership conflicts
with `HARNESS_OWNER_CONFLICT`. See [ADR 0003](docs/adr/0003-independent-distribution-and-shared-runtime.md).

### Error reference

| Code | What to check |
| --- | --- |
| `HARNESS_OWNER_CONFLICT` | Another owner's receipt or native plugin configuration referencing `oh-my-harness`. Complete the handoff first. |
| `HARNESS_CONFLICT` | Unowned launcher: preserve it and resolve the conflict explicitly. For conflicting target files, edited managed content or shadowing instructions, inspect `plan --force` before retrying with `--force`. |
| `HARNESS_RECOVERY_REQUIRED` / `HARNESS_RECOVERY_CONFLICT` | Pending journal or edits blocking rollback. Preserve your edits before resolving the conflict. |
| `HARNESS_RUNTIME_*` | Runtime lock, environment specification or missing offline wheels. |
| `OMH_CONTENT_INVALID` / `OMH_FILE_INVALID` | Source manifest, package, skill, file type or size limits. |
| `OMH_RECEIPT_INVALID` / `OMH_PATH_INVALID` | Receipt, journal, path format or overlapping manager and target directories. |
| `OMH_SOURCE_NOT_MANAGED` | Run updates from the managed clone. Use refresh for a developer checkout. |
| `OMH_STATE_CHANGED` | Recheck the plan because files changed before the write. |
| `OMH_ENVIRONMENT_INVALID` / `OMH_INVALID` | Check the reported environment, input or state error. |

## CLI output

Commands default to human-readable output. Where supported, `--json`
writes results to stdout. Runtime errors emit a JSON error with `code`
and `message` on stderr and exit 1. Usage errors print help on stderr
and exit 2. Interactive preparation progress goes to stderr.

| Command | JSON fields |
| --- | --- |
| `list` | `packages[].skills[]` contains `name`, `directory` and `description`. An unknown skill exits 1. |
| `status` | `managerVersion` and `source.version` come from each checkout's `VERSION`, or are null if absent. `targets[].skills` counts owned entries, including missing files. Drift is reported separately. |
| `plan` | `changes` lists paths. `summary` groups file counts by `kind` and `name` with `add`, `update` and `remove`. It excludes contents and journal payloads. |

## Python helpers

### Prepare an environment

Run `omh prepare` to prepare runtimes without installing skills. Install and
refresh can also prepare them. Preparation never invokes skills or enables hooks.

| Option | Purpose |
| --- | --- |
| `--home` | Manager state, defaulting to `~/.oh-my-harness`. The installer accepts `OMH_HOME`. |
| `--deployment-root` | Override runtime storage independently of skill targets. Managed environments normally live under `<home>/runtimes/<group>/<identity>`. |
| `--python` | Select the bootstrap interpreter. Otherwise OMH uses `OMH_PYTHON` if set, then saved Python, then the interpreter running the CLI. |
| `--external-venv` | Reuse an environment read-only. Its Python version, imports and locked dependencies must satisfy every selected group. |

Successful install, refresh and prepare save the manager home's Python,
runtime deployment root, external venv (if selected), and offline policy in
`<home>/install-config.json`. All targets managed by that home use these
choices on their next refresh. The launcher location is retained separately
in `shim.json`; target roots stay in `targets.json`. Ordinary managed updates
reuse these settings. Explicit flags override the saved values;
`OMH_PYTHON` is an explicit interpreter override when no `--python` is given.
Use `--managed-venv` to switch back from external environments and `--online`
to allow runtime dependency downloads again. `omh status --json` reports
`installConfig` (null for an installation without saved choices yet).

Existing homes adopt their consistent interpreter and runtime choices from
existing records on the next successful operation; past offline policy is
not recoverable. Missing or invalid saved environments fail rather than
falling back. Updating to a source that cannot read the saved configuration
is refused before switching the checkout.

Use absolute paths for overrides. OMH does not search project environments
or PATH. Explicit preparation can resume an interrupted OMH-owned environment
in place. It preserves unknown incompatible directories and reuses valid
environments. Helpers never repair environments.

OMH creates environments at their final paths. It first tries private copies
of the interpreter, then verifies symlinks in place if the copy fails
([ADR 0010](docs/adr/0010-venv-seeding-strategy.md)). Both bundled groups use
only the standard library and run without pip. Offline preparation of a group
with dependencies requires hash-matching wheels in `<home>/cache/wheels`.

### Run a helper

The [runtime provider](plugins/workflow/scripts/omh_runtime.py) prepares and
validates environments and starts helpers. The CLI owns installation receipts.

The installer persists `.omh-runtime` beside the skill root. Both launchers read
that stable binding:

```sh
sh /absolute/harness/.omh-runtime/run.sh workflow /absolute/skill/scripts/check_sop_ready.py /absolute/sop.md
```

On Windows, use `& 'C:\absolute\harness\.omh-runtime\run.ps1' workflow ...`.
PowerShell entry points emit their redirected diagnostics as UTF-8 without changing the caller's console code page.
Arguments are forwarded as argv, including spaces and empty values. Neither a
new agent session nor helper execution needs the original checkout or an install
process's environment. An explicit absolute `OMH_PYTHON` overrides the bound venv
for that invocation. Invalid overrides fail; validation never falls back or
installs dependencies. The runtime isolates Python-specific environment settings.
Each consuming skill documents its group and its own output/permission boundary.

### Runtime protocol

For `prepare` and `verify`, inspect the JSON response on **stdout**. Both
`{"ok": ...}` and `{"error": {"code": ..., "message": ...}}` return **exit 0** ([ADR 0003](docs/adr/0003-independent-distribution-and-shared-runtime.md)).
`run` preserves the helper's own exit status and stdout as the caller's
result; its startup failures print the `{"error": ...}` envelope to **stderr**
with exit 1. Unknown or missing protocol arguments are usage errors (exit 2).
The standalone `omh` CLI keeps its separate contract: `--json` results on
stdout, error envelopes on stderr with exit 1.

## Working from source

From a checkout, use Python 3.11 or newer. The distributor uses only the
standard library. Start with a read-only preview.

```sh
python3 -B -m omh list
python3 -B -m omh plan --harness codex
```

To install from this checkout, run `python3 -B -m omh install --harness codex --offline`.
Apply local edits with `python3 -B -m omh refresh --harness codex`.
The launcher points to the installing checkout and interpreter on both platforms.

Use `--source /absolute/path` to select a different content checkout.
Both `--source` and `--home` can appear before or after the command
([CLI grammar](docs/adr/0008-standalone-cli-grammar-and-readable-output.md)).

## Command reference

| Command | Scope |
| --- | --- |
| `omh list [SKILL]` | Read the source skill catalog. |
| `omh status [HARNESS]` | Inspect installed harness targets. |
| `omh plan [HARNESS]` | Preview install, refresh or uninstall. |
| `omh prepare` | Prepare shared Python runtimes only. |
| `omh install [HARNESS]` | Install a harness target. |
| `omh refresh [HARNESS]` | Refresh a target from the current source. |
| `omh update` | Update the managed source and installed targets. |
| `omh uninstall HARNESS` | Remove one harness target. |
| `omh recover [HARNESS]` | Recover an interrupted target transaction. |
| `omh git-hook install/status/uninstall` | Manage optional Git hooks in one repository. |
| `omh self uninstall` | Remove only the OMH command launcher. |

Global `--source` and `--home` override the source checkout and manager
state directory. Use `--json` on commands that expose machine output;
use `omh <command> --help` for its supported options. Harness options
(`--harness`, `--skills-root`) do not apply to Git hooks, which use
`--repo` and otherwise select the current working tree.

## Optional Git attribution hooks

The [hooks](hooks/) are distributed with the OMH source checkout and
installed explicitly per Git repository; default harness installation does
not enable them. After updating OMH, run these commands in the target
repository (Linux, macOS, or Git for Windows):

```sh
omh git-hook status
omh git-hook install
omh git-hook status --json
omh git-hook uninstall
```

Use `--repo /absolute/path/to/repository` to select a different checkout.
Install copies the two executable scripts into Git's common hooks directory
and records their ownership. Linked worktrees share that directory.
Re-running install refreshes only intact or missing owned hooks from the
current OMH source. It refuses an effective custom `core.hooksPath` or
unowned/modified hook files; it does not change Git configuration or use
`--force`. Uninstall removes only receipt-owned intact or missing hooks;
other hooks and sample files remain. Installed copies keep working if OMH
itself is updated or its launcher is removed. Update them explicitly with
`omh git-hook install`.

- `commit-msg` rejects a `Co-authored-by:` line, case-insensitively, without
  rewriting the commit message.
- `pre-push` inspects every commit newly reachable from the pushed branch or
  tag relative to the destination's advertised branch/tag history. It rejects
  co-author trailers and author emails other than the effective
  `git config user.email`. An existing owner alias with that email is allowed;
  a GitHub-generated committer is not rejected.
- A first push to an empty remote checks the entire introduced history.
  Existing remote history is not rewritten or rechecked; pushing new upstream
  commits from a fork can legitimately be rejected, so do not enable this
  strict policy on repositories where external authors are expected.
- These are local safeguards, not server-side enforcement. Git's
  `--no-verify`, cloud agents and GitHub web/API commits can bypass them.
  Git invokes the installed scripts without Python.

## Versions and validation

[VERSION](VERSION) identifies the source release. See the
[0.1.0 release notes](docs/releases/0.1.0.md) and [architecture decisions](docs/adr/README.md).

### Validate changes

Use an isolated developer environment with `python -m pip install -r requirements.txt`.
Run the owning suites and architecture checks.

```sh
python -B -m unittest discover -s tests -p 'test_*.py'
python -B -m unittest discover -s plugins/maintenance/tests -p 'test_*.py'
python -B -m unittest discover -s plugins/workflow/tests -p 'test_*.py'
python scripts/check_architecture.py
```

[AGENTS.md](AGENTS.md) lists the rules. Do not raise
`scripts/architecture_baseline.json` to admit violations.

### Generate and verify packages

Edit `plugins/*/skills/*/SKILL.md` and the resources they own.
After all packaged edits and owning tests, run
`python scripts/update_plugin_generations.py` once. For a release, add
`--release-version <version>` to that invocation. It synchronizes `VERSION`,
`content-manifest.json`, plugin versions and the distribution ledger using
[`sha256-canonical-plugin-tree-v1`](docs/adr/0001-use-content-derived-plugin-distribution-identities.md).

```sh
python scripts/check_plugin_generations.py
python scripts/check_standalone_distribution.py
```

The standalone check exercises planning, installation, status, installed
helpers, repeat refresh and uninstall in an isolated home. CI covers Linux,
macOS and Windows on Python 3.11 and 3.12. Native client discovery and model
behavior require separate validation.

### Publish a release

Tag the source commit. Publish `omh-<tag>.ref` as a one-line release asset
containing the commit SHA from `git rev-parse <tag>^{}`. Never reuse a
published tag for different bytes. The [stable installer](docs/adr/0009-bootstrap-installer-script.md)
checks the tag against this asset. For local sources, set `OMH_REPO`,
`OMH_VERSION` and `OMH_REF_URL` to the repository, tag and matching ref file.
Publishing leaves existing installations unchanged.
