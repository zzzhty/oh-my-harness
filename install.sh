#!/bin/sh
# OMH bootstrap installer (ADR 0009). POSIX sh.
#
#   curl -fsSL https://raw.githubusercontent.com/zzzhty/oh-my-harness/main/install.sh | sh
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
case "$#:${1:-}" in
    0:) ;;
    1:--dev) fresh_dev=1 ;;
    *) die 'usage: install.sh [--dev]' ;;
esac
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
trap 'rm -rf "$probe"' EXIT INT TERM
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
    staging=$(mktemp -d "$HOME_DIR/.repo.clone.XXXXXXXX") || die 'cannot stage development checkout'
    if ! git clone --quiet --no-checkout --no-tags --single-branch --branch main -- "$REPO" "$staging" ||
       ! pinned=$(git -C "$staging" rev-parse --verify 'refs/remotes/origin/main^{commit}') ||
       ! git -C "$staging" checkout --quiet --detach "$pinned"; then
        rm -rf "$staging"
        die 'could not acquire refs/heads/main'
    fi
    # Rename directly so a concurrent checkout cannot turn the move into a nested copy.
    "$python" -I -B -c 'import os, sys; os.rename(sys.argv[1], sys.argv[2])' "$staging" "$CLONE" \
        || { rm -rf "$staging"; die 'could not move development checkout into place'; }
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
        staging="$HOME_DIR/.repo.clone.$$"
        rm -rf "$staging"
        mkdir -p "$HOME_DIR"
        git -c advice.detachedHead=false clone --quiet --branch "$tag" "$REPO" "$staging" \
            || { rm -rf "$staging"; die 'git clone failed'; }
        got=$(git -C "$staging" rev-parse HEAD)
        if [ "$got" != "$pinned" ]; then
            rm -rf "$staging"
            die "clone HEAD $got does not match the pinned $pinned"
        fi
        mv "$staging" "$CLONE"
    fi
fi
# --- preflight the pinned tree, then switch and delegate --------------------
# Preserve full target identities; native argument arrays keep each path intact.
"$python" -I -B - "$(command -v git)" "$CLONE" "$HOME_DIR" "$mode" "${OMH_HARNESS:-codex}" "$tag" "$pinned" "$fresh_dev" <<'PYEOF' || die 'target lifecycle failed'
import io
import json
import os
import shlex
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

sys.stderr.reconfigure(encoding='utf-8')
git_exe, clone, home, mode, harness_list, tag, pinned, fresh_dev = sys.argv[1:]


def git(*args):
    result = subprocess.run([git_exe, '-C', clone, *args], stdout=subprocess.PIPE)
    if result.returncode:
        sys.exit(f'git {args[0]} failed for source {tag}')
    return result.stdout


def require_clean_tree():
    if git('status', '--porcelain', '--untracked-files=all', '--ignored'):
        sys.exit(f'{clone} has local changes or untracked files (including ignored files); '
                 'preserve or move them outside the clone before retrying')


fresh_dev = fresh_dev == '1'
development = fresh_dev or os.environ.get('_OMH_UPDATE_DEV') == '1'
if not development:
    tag_commit = git('rev-parse', '--verify', f'refs/tags/{tag}^{{commit}}').decode('ascii').strip()
    if tag_commit != pinned:
        sys.exit(f'fetched tag {tag} resolves to {tag_commit} but the release pins {pinned}; '
                 'leaving the checkout unchanged')
index = Path(home) / 'targets.json'
try:
    targets = json.loads(index.read_bytes()) if mode == 'upgrade' and index.exists() else {}
    if not isinstance(targets, dict):
        raise ValueError('expected an object')
    selected = []
    for entry in targets.values():
        if (not isinstance(entry, dict)
                or not isinstance(entry.get('harness'), str) or not entry['harness']
                or not isinstance(entry.get('skillsRoot'), str) or not entry['skillsRoot']
                or not Path(entry['skillsRoot']).is_absolute()):
            raise ValueError('expected harness and absolute skillsRoot for every target')
        selected.append((entry['harness'], entry['skillsRoot']))
except (OSError, ValueError) as error:
    sys.exit(f'cannot read target index {index}: {error}')
if not selected:
    selected = [(harness, None) for harness in harness_list.split(',') if harness]
if not selected:
    sys.exit('no OMH targets selected')
def resolve_targets(source):
    # Import from the selected commit, including before the helpers split out.
    sys.path.insert(0, source)
    from omh.standalone import HARNESS_ROOTS
    try:
        from omh.parameters import harness_name
    except ModuleNotFoundError as error:
        if error.name != 'omh.parameters':
            raise
        def harness_name(value):
            return value
    try:
        from omh.harness import default_skills
    except ModuleNotFoundError as error:
        if error.name != 'omh.harness':
            raise
        def default_skills(harness, roots):
            return Path.home() / roots[harness] / 'skills'

    normalized = [(harness_name(name), root) for name, root in selected]
    unsupported = sorted({name for name, _ in normalized if name not in HARNESS_ROOTS})
    if unsupported:
        source_label = 'development commit' if development else 'release'
        message = f'{source_label} {tag} does not support OMH harness(es): {", ".join(unsupported)}'
        if mode == 'upgrade':
            message += ('; leaving the checkout and installed targets unchanged. '
                        'Choose a compatible release or explicitly uninstall the unsupported '
                        'targets with the current OMH CLI before retrying.')
        sys.exit(message)
    return [(name, root if root is not None else str(default_skills(name, HARNESS_ROOTS)))
            for name, root in normalized]


require_clean_tree()
if mode == 'upgrade':
    # Preview the pinned tree without switching HEAD or running any target commands.
    # A ZIP archive needs no separate Git checkout, hooks or platform tar utility.
    with tempfile.TemporaryDirectory(prefix='omh-release-preview-') as preview:
        with zipfile.ZipFile(io.BytesIO(git('archive', '--format=zip', pinned))) as archive:
            archive.extractall(preview)
        commands = resolve_targets(preview)

    require_clean_tree()
    checkout = ['-c', 'advice.detachedHead=false']
    if os.name == 'nt':
        checkout.extend(['-c', 'core.autocrlf=false'])
    git(*checkout, 'checkout', '--quiet', '--detach', pinned)
    require_clean_tree()
else:
    commands = resolve_targets(clone)

if fresh_dev:
    from omh.standalone import rt, update
    state = rt.safe_path(Path(home) / update.MODE_FILE)
    if state.exists():
        sys.exit(f'{state} already exists; use a fresh OMH home')

got = git('rev-parse', 'HEAD').decode('ascii').strip()
if got != pinned:
    sys.exit(f'checkout HEAD {got} does not match the pinned {pinned}')

verb = 'install' if mode == 'bootstrap' else 'refresh'
cli = [sys.executable, '-B', '-m', 'omh']
def show_dev_recovery(pending):
    if not fresh_dev:
        return

    def command_line(args):
        if os.name == 'nt':
            return '& ' + ' '.join("'" + arg.replace("'", "''") + "'" for arg in args)
        return shlex.join(args)

    print('Development install incomplete. Existing target writes were not rolled back.', file=sys.stderr)
    print('Resolve the error above, then run these commands in order. Stop if a command fails:', file=sys.stderr)
    cd = 'Set-Location -LiteralPath ' if os.name == 'nt' else 'cd '
    print('  ' + cd + command_line([clone]).removeprefix('& '), file=sys.stderr)
    for harness, skills_root in pending:
        print('  ' + command_line(cli + ['install', '--home', home, '--harness', harness,
              '--skills-root', skills_root, '--python', sys.executable]), file=sys.stderr)
    print('  ' + command_line(cli + ['update', '--dev', '--home', home]), file=sys.stderr)


for position, (harness, skills_root) in enumerate(commands):
    print(f'{verb} target: {harness} at {skills_root}', file=sys.stderr)
    result = subprocess.run(cli + [verb, '--home', home, '--harness', harness,
        '--skills-root', skills_root, '--python', sys.executable], cwd=clone)
    if result.returncode:
        show_dev_recovery(commands[position:])
        sys.exit(f'{verb} failed for {harness} at {skills_root}')
print('Target writes completed; verifying selected targets.', file=sys.stderr)
failed_targets = []
for harness, skills_root in commands:
    result = subprocess.run(cli + ['status', '--home', home, '--harness', harness,
        '--skills-root', skills_root], cwd=clone)
    if result.returncode:
        print(f'verification failed for {harness} at {skills_root}', file=sys.stderr)
        failed_targets.append((harness, skills_root))
if failed_targets:
    show_dev_recovery(failed_targets)
    sys.exit('Target writes are not rolled back; inspect the reported target status.')
if fresh_dev:
    rt.atomic(state, b'dev\n')
PYEOF

log "done: $tag at $CLONE"
