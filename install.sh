#!/bin/sh
# OMH bootstrap installer (ADR 0009). POSIX sh.
#
#   curl -fsSL https://raw.githubusercontent.com/zzzhty/oh-my-harness/main/install.sh | sh
#   sh install.sh [--dev] [--force] [--add-to-path bash|zsh]
#
# Environment:
#   OMH_VERSION   tag to install or upgrade to (default: latest release)
#   OMH_HARNESS   comma-separated harness list for a fresh bootstrap (default: codex)
#   OMH_HOME      manager home (default: ~/.oh-my-harness); the clone lands at <home>/repo
#   OMH_REPO      repository URL or local path (managed dev updates default to origin; otherwise the GitHub repository)
#   OMH_REF_URL   verification asset URL or local file path (default: the release's omh-<tag>.ref asset)
#   OMH_PYTHON    absolute bootstrap interpreter override
#
# The script acquires and verifies the source tree, then delegates every
# target mutation to the standalone CLI. Fresh dev installs save mode after verification.
set -eu

REPO_DEFAULT='https://github.com/zzzhty/oh-my-harness'
REPO="${OMH_REPO:-$REPO_DEFAULT}"
HOME_DIR="${OMH_HOME:-$HOME/.oh-my-harness}"
CLONE="$HOME_DIR/repo"

die() { echo "install.sh: $1" >&2; exit 1; }
log() { echo "install.sh: $1" >&2; }

fresh_dev=0
force=0
path_shell=
[ "${_OMH_FORCE:-}" = 1 ] && force=1
while [ "$#" -gt 0 ]; do
    case "$1" in
        --dev) [ "$fresh_dev" = 0 ] || die 'duplicate --dev'; fresh_dev=1 ;;
        --force) force=1 ;;
        --add-to-path)
            [ -z "$path_shell" ] || die 'choose only one startup file'
            case "${2:-}" in
                bash|zsh) path_shell=$2; shift ;;
                *) die '--add-to-path requires bash or zsh' ;;
            esac ;;
        *) die 'usage: install.sh [--dev] [--force] [--add-to-path bash|zsh]' ;;
    esac
    shift
done
if [ "$fresh_dev" = 1 ]; then
    [ -z "${OMH_VERSION:-}${OMH_REF_URL:-}${_OMH_UPDATE_DEV:-}" ] \
        || die '--dev cannot be combined with release pins or an internal update'
    [ ! -e "$CLONE" ] && [ ! -L "$CLONE" ] \
        || die "$CLONE already exists; for a managed installation use the managed CLI; if the first install failed, follow its recovery instructions"
    [ ! -e "$HOME_DIR/update-mode" ] && [ ! -L "$HOME_DIR/update-mode" ] \
        || die "$HOME_DIR/update-mode already exists; use a fresh OMH home"
fi

command -v git >/dev/null 2>&1 || die 'git is required'
command -v curl >/dev/null 2>&1 || die 'curl is required'

require_clean_tree() {
    # checkout can retain edits at the same tag (or non-conflicting edits at a
    # different tag). Ignored files can also enter the distributor's file walk.
    dirty=$(git -C "$CLONE" status --porcelain --untracked-files=all --ignored) \
        || die "cannot inspect $CLONE; leaving the checkout unchanged"
    [ -z "$dirty" ] || die "$CLONE has local changes or untracked files (including ignored files); preserve or move them outside the clone before retrying"
}
# Refuse before fetching or running any code from an existing managed clone.
if [ -d "$CLONE/.git" ]; then require_clean_tree; fi

# --- interpreter: >= 3.11 and able to seed a usable venv --------------------
# Same strategy selection as the runtime (ADR 0010): private copies first,
# symlinked seeding as the verified fallback for relocated builds (uv-managed
# CPython). Never a silently broken environment.
python="${OMH_PYTHON:-python3}"
"$python" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' \
    || die "$python is older than Python 3.11"
probe=$(mktemp -d) || die 'mktemp failed'
stage_dir=
preview_dir=
trap 'rm -rf "$probe"; if [ -n "$stage_dir" ]; then rm -rf "$stage_dir"; fi; if [ -n "$preview_dir" ]; then rm -rf "$preview_dir"; fi' EXIT INT TERM
seed=0
for strategy in --copies --symlinks; do
    rm -rf "$probe/venv"
    if "$python" -I -B -m venv "$strategy" --without-pip "$probe/venv" 2>"$probe/err" \
            && "$probe/venv/bin/python" -c 'import json' >/dev/null 2>&1; then
        seed=1
        break
    fi
done
[ "$seed" = 1 ] || {
    tail -n 5 "$probe/err" >&2 2>/dev/null || true
    die "$python cannot seed a usable venv (private copies and symlinks both failed); set OMH_PYTHON to a standard interpreter"
}
python=$(command -v "$python") || die "cannot resolve an absolute path for $python"

# Public --dev is for a fresh install. The managed CLI owns update mode changes.
if [ "$fresh_dev" = 1 ]; then
    mode=bootstrap
    tag=main
    mkdir -p "$HOME_DIR"
    stage_dir=$(mktemp -d "$HOME_DIR/.repo.clone.XXXXXXXX") || die 'cannot stage development checkout'
    staging="$stage_dir/repo"
    if ! git clone --quiet --no-checkout --no-tags --single-branch --branch main -- "$REPO" "$staging" ||
       ! pinned=$(git -C "$staging" rev-parse --verify 'refs/remotes/origin/main^{commit}') ||
       ! git -C "$staging" checkout --quiet --detach "$pinned"; then
        die 'could not acquire refs/heads/main'
    fi
    log "development: main at $pinned"
elif [ "${_OMH_UPDATE_DEV:-}" = 1 ]; then
    [ -d "$CLONE/.git" ] || die 'development updates require a managed checkout'
    mode=upgrade
    tag=main
    if [ -z "${OMH_REPO:-}" ]; then
        REPO=$(git -C "$CLONE" remote get-url origin) || die 'development update requires origin or OMH_REPO'
        [ -n "$REPO" ] || die 'development update requires origin or OMH_REPO'
    fi
    git -C "$CLONE" fetch --no-tags --no-write-fetch-head -- "$REPO" +refs/heads/main:refs/omh/update-main || die 'main fetch failed'
    pinned=$(git -C "$CLONE" rev-parse --verify 'refs/omh/update-main^{commit}') || die 'main commit not found'
    log "development: main at $pinned"
else
    # --- release ----------------------------------------------------------------
    tag="${OMH_VERSION:-}"
    api=${REPO#https://github.com/}
    if [ -z "$tag" ]; then
        [ "$REPO" != "$api" ] || die 'OMH_VERSION is required when OMH_REPO is not a GitHub URL'
        tag=$(curl -fsSL "https://api.github.com/repos/$api/releases/latest" \
            | sed -n 's/.*"tag_name":[[:space:]]*"\([^"]*\)".*/\1/p' | head -n 1)
        [ -n "$tag" ] || die 'could not resolve the latest release tag'
    fi
    log "release: $tag"

    # --- verification: pin the tag to the release ref asset ---------------------
    ref_url="${OMH_REF_URL:-}"
    if [ -z "$ref_url" ]; then
        [ "$REPO" != "$api" ] || die 'OMH_REF_URL is required when OMH_REPO is not a GitHub URL'
        ref_url="https://github.com/$api/releases/download/$tag/omh-$tag.ref"
    fi
    case "$ref_url" in
        *://*) pinned=$(curl -fsSL "$ref_url") || die "ref asset not found: $ref_url" ;;
        *) [ -f "$ref_url" ] || die "ref asset not found: $ref_url"; pinned=$(cat "$ref_url") ;;
    esac
    pinned=$(printf '%s' "$pinned" | tr -d '[:space:]')
    [ "${#pinned}" -ge 40 ] || die "the ref asset does not hold a commit SHA: $ref_url"
    # Peeled (^{}) advertisement exists for annotated tags only; a lightweight
    # tag's plain ref already points at the commit. Both yield a commit SHA.
    resolved=$(git ls-remote "$REPO" "refs/tags/$tag^{}" | awk '{print $1}')
    [ -n "$resolved" ] || resolved=$(git ls-remote "$REPO" "refs/tags/$tag" | awk '{print $1}')
    [ -n "$resolved" ] || die "tag $tag was not found in $REPO"
    [ "$resolved" = "$pinned" ] || die "tag $tag resolves to $resolved but the release pins $pinned"

    # --- acquire: bootstrap clone or in-place upgrade ---------------------------
    mode=upgrade
    if [ -e "$CLONE" ] && [ ! -d "$CLONE/.git" ]; then
        die "$CLONE exists and is not a git clone"
    fi
    if [ -d "$CLONE/.git" ]; then
        log "upgrading $CLONE"
        git -C "$CLONE" fetch --tags --force origin || die 'git fetch failed'
    else
        mode=bootstrap
        log "cloning $REPO into $CLONE"
        mkdir -p "$HOME_DIR"
        stage_dir=$(mktemp -d "$HOME_DIR/.repo.clone.XXXXXXXX") || die 'cannot stage checkout'
        staging="$stage_dir/repo"
        git -c advice.detachedHead=false clone --quiet --branch "$tag" "$REPO" "$staging" \
            || die 'git clone failed'
        got=$(git -C "$staging" rev-parse HEAD)
        if [ "$got" != "$pinned" ]; then
            die "clone HEAD $got does not match the pinned $pinned"
        fi
    fi
fi
# --- preflight the pinned tree, then switch and delegate --------------------
# Preserve full target identities; native argument arrays keep each path intact.
lifecycle_root="$CLONE"
if [ -n "$stage_dir" ]; then lifecycle_root="$stage_dir/repo"; fi
if [ "$mode" = upgrade ]; then
    preview_dir=$(mktemp -d) || die 'cannot stage destination preview'
    "$python" -I -B -c 'import io, subprocess, sys, zipfile
git_exe, clone, pinned, preview = sys.argv[1:]
archive = subprocess.check_output([git_exe, "-C", clone, "archive", "--format=zip", pinned])
zipfile.ZipFile(io.BytesIO(archive)).extractall(preview)
' "$(command -v git)" "$CLONE" "$pinned" "$preview_dir" || die 'cannot preview the pinned tree'
    lifecycle_root="$preview_dir"
fi
force_args=
[ "$force" = 1 ] && force_args=--force
[ -f "$lifecycle_root/omh/bootstrap.py" ] || die 'selected source lacks omh/bootstrap.py; choose a supported source'
"$python" -I -B -c 'import runpy, sys
sys.path.insert(0, sys.argv[1])
sys.argv = ["omh.bootstrap", *sys.argv[2:]]
runpy.run_module("omh.bootstrap", run_name="__main__")
' "$lifecycle_root" \
        --git "$(command -v git)" --clone "$CLONE" --destination "$CLONE" \
        --home "$HOME_DIR" --mode "$mode" --harness-list "${OMH_HARNESS:-codex}" \
        --tag "$tag" --pinned "$pinned" --fresh-dev "$fresh_dev" \
        --path "$path_shell" --stage-dir "$stage_dir" $force_args \
        || die 'target lifecycle failed'

log "done: $tag at $CLONE"
