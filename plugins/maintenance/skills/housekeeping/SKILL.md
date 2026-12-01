---
name: housekeeping
description: Remove inventoried disposable artifacts after migration, validation, audit, or other bounded workspace work while preserving user work, durable state, and semantic guidance.
---

# Housekeeping

Use this skill for bounded implementation-mode removal of physical disposable artifacts. Use `doc-alignment` to audit or repair semantic guidance.

## Core Contract

Delete only artifacts whose ownership and disposability are established by inspection. Preserve everything else unless the user approves the exact path or class.

Classify candidates into three groups:

1. **Disposable generated artifacts** — ignored Python/test caches, OS/editor noise, files under known temporary/cache roots, and confirmed superseded local plugin cache versions. These may be removed after inventory.
2. **Protected or approval-required state** — tracked or untracked source-looking files, local/private configuration, databases, reports, audit/runtime state, dependency installs, build/deploy output, migrations, and unknown binaries. Preserve and report these unless explicitly authorized.
3. **Semantic guidance and project archives** — README, AGENTS, runbook, skill, TODO, index, or retained history. Keep it unchanged in this workflow. Route requested prose or archive review and changes to `doc-alignment` before inventorying those objects. Do not scan archives, classify redundancy, or propose pruning candidates here.

For mixed requests, continue the physical cleanup and route the documentation or archive scope to `doc-alignment` in the same task, with the existing authorization and mode. Physical cleanup alone does not trigger a documentation pass.

## Workflow

1. Read current truth: root instructions, relevant cleanup guidance, `.gitignore`, manifests, hook configuration, and artifact ownership rules.
2. Inventory the target. Use the default `git` target kind for a worktree; set `HOUSEKEEPING_TARGET_KIND=cache` only for an already identified non-Git cache root. Git inventory failures remain failures, not evidence of a non-Git target. Supply the known project archive roots (one absolute directory per line, using its repository spelling) in `HOUSEKEEPING_ARCHIVE_ROOTS`. Use repository instructions or an existing scope decision, not directory names or a fresh archive scan. If archive ownership is uncertain, narrow the target to a known disposable scope. The executable block below is for POSIX Bash; on Windows, use native PowerShell commands with the same absolute-path, read-only, exclusion, and symlink-boundary gates:

```bash
set -euo pipefail
: "${HOUSEKEEPING_TARGET:?set HOUSEKEEPING_TARGET to an absolute bounded path}"
housekeeping_target=$HOUSEKEEPING_TARGET
[[ "$housekeeping_target" == /* && -d "$housekeeping_target" ]] || {
  printf 'invalid housekeeping target: %s\n' "$housekeeping_target" >&2
  exit 2
}
housekeeping_target=$(cd -P -- "$housekeeping_target" && pwd -P)
inventory_paths=(.)
prune_paths=(-name .git -o -name node_modules -o -name .venv)
relative_within() {
  local child=$1 root=$2
  relative=
  until [[ "$child" -ef "$root" ]]; do
    [[ "$child" != / ]] || return 1
    relative="${child##*/}${relative:+/$relative}"
    child="${child%/*}"
    child=${child:-/}
  done
}
while IFS= read -r archive; do
  [[ -n "$archive" ]] || continue
  [[ "$archive" == /* && -d "$archive" ]] || {
    printf 'invalid project archive root: %s\n' "$archive" >&2
    exit 2
  }
  archive=$(cd -P -- "$archive" && pwd -P)
  if relative_within "$housekeeping_target" "$archive"; then
    printf 'archive target belongs to doc-alignment: %s\n' "$housekeeping_target" >&2
    exit 2
  fi
  if relative_within "$archive" "$housekeeping_target"; then
    inventory_paths+=(":(exclude,literal)$relative")
    prune_paths+=(-o -samefile "$archive")
  fi
done <<< "${HOUSEKEEPING_ARCHIVE_ROOTS:-}"
case "${HOUSEKEEPING_TARGET_KIND:-git}" in
  git)
    git --no-optional-locks -C "$housekeeping_target" status --short -- "${inventory_paths[@]}"
    git --no-optional-locks -C "$housekeeping_target" status --ignored --short -- "${inventory_paths[@]}"
    ;;
  cache) ;;
  *) printf 'unknown housekeeping target kind\n' >&2; exit 2 ;;
esac
find "$housekeeping_target" \
  \( -type d \( "${prune_paths[@]}" \) -prune \) -o \
  \( -type d \( -name __pycache__ -o -name .pytest_cache \) -print \)
```

3. Record the classification and reason for each candidate class.
4. Remove disposable artifacts with exact paths or tightly bounded patterns. Keep protected state and semantic guidance untouched; identify required approval or the `doc-alignment` handoff.
5. Re-run the relevant physical inventory. Use the owning validator only when the artifact-producing configuration or script changed.
6. When an artifact-producing configuration, script, tool, or hook recreates disposable noise, repair that production behavior only when the user's mutation scope explicitly includes it; this is code/config behavior, not semantic-guidance alignment. Otherwise report the recreating command and blocker.

## Completion

Report what was removed, preserved, or handed to `doc-alignment`, the evidence supporting each classification, validation results, and unresolved approval-required state. Cleanup is complete only when the targeted physical noise is gone without losing user work, durable state, semantic guidance, or historical evidence.
