# OMH bootstrap installer (ADR 0009). Windows PowerShell 5.1 and PowerShell 7.
#
#   irm https://raw.githubusercontent.com/zzzhty/oh-my-harness/main/install.ps1 -OutFile $env:TEMP\omh-install.ps1
#   powershell -NoProfile -ExecutionPolicy Bypass -File $env:TEMP\omh-install.ps1
#
# Environment (the same contract as install.sh):
#   OMH_VERSION   tag to install or upgrade to (default: latest release)
#   OMH_HARNESS   comma-separated harness list for a fresh bootstrap (default: codex)
#   OMH_HOME      manager home (default: the user profile's .oh-my-harness); the clone lands at <home>/repo
#   OMH_REPO      repository URL or local path (managed dev updates default to origin; otherwise the GitHub repository)
#   OMH_REF_URL   verification asset URL or local file path (default: the release's omh-<tag>.ref asset)
#   OMH_PYTHON    absolute bootstrap interpreter override
#
# The script acquires and verifies the source tree, then delegates every
# target mutation to the standalone CLI. Fresh dev installs save mode after verification.
param([switch]$Dev)

$ErrorActionPreference = 'Stop'
# Git for Windows opens a credential prompt when a fetch cannot authenticate
# and would hang a non-interactive upgrade. Verified tags never need it.
$env:GIT_TERMINAL_PROMPT = '0'
$env:GCM_INTERACTIVE = 'Never'

trap {
    [Console]::Error.WriteLine("install.ps1: $($_.Exception.Message)")
    exit 1
}

function log([string]$Message) {
    [Console]::Error.WriteLine("install.ps1: $Message")
}
function die([string]$Message) {
    [Console]::Error.WriteLine("install.ps1: $Message")
    exit 1
}

# Same Windows argv quoting as plugins/workflow/scripts/run.ps1. Start-Process
# receives one pre-quoted string so PowerShell 5.1 does not split on spaces.
function Quote-NativeArgument([string]$value) {
    if ($null -eq $value) { $value = '' }
    return '"' + ([regex]::Replace(([regex]::Replace($value, '(\\*)"', '$1$1\"')), '(\\+)$', '$1$1')) + '"'
}

function Read-Captured([string]$Path) {
    $bytes = [System.IO.File]::ReadAllBytes($Path)
    if ($bytes.Length -eq 0) { return '' }
    if ($bytes.Length -ge 2 -and $bytes[0] -eq 255 -and $bytes[1] -eq 254) {
        return [System.Text.Encoding]::Unicode.GetString($bytes, 2, $bytes.Length - 2)
    }
    if ($bytes.Length -ge 3 -and $bytes[0] -eq 239 -and $bytes[1] -eq 187 -and $bytes[2] -eq 191) {
        $utf8 = New-Object System.Text.UTF8Encoding $false
        return $utf8.GetString($bytes, 3, $bytes.Length - 3)
    }
    # PowerShell 5.1 redirection is UTF-16 LE without a BOM: ASCII then has a
    # NUL in every other byte. UTF-8 payloads from git and Python do not.
    $sample = [Math]::Min($bytes.Length, 64)
    $nuls = 0
    for ($i = 0; $i -lt $sample; $i++) { if ($bytes[$i] -eq 0) { $nuls++ } }
    if ($nuls -gt 0 -and $nuls * 2 -ge $sample) {
        return [System.Text.Encoding]::Unicode.GetString($bytes)
    }
    $utf8 = New-Object System.Text.UTF8Encoding $false
    return $utf8.GetString($bytes)
}

function Invoke-Native {
    param(
        [Parameter(Mandatory = $true)][string]$File,
        [string[]]$ArgumentList = @(),
        [string]$WorkingDirectory
    )
    $outFile = [System.IO.Path]::GetTempFileName()
    $errFile = [System.IO.Path]::GetTempFileName()
    try {
        $params = @{
            FilePath = $File
            Wait = $true
            PassThru = $true
            RedirectStandardOutput = $outFile
            RedirectStandardError = $errFile
        }
        # Windows PowerShell 5.1 rejects -NoNewWindow together with redirection.
        if ($PSVersionTable.PSVersion.Major -ge 6) { $params.NoNewWindow = $true }
        if ($WorkingDirectory) { $params.WorkingDirectory = $WorkingDirectory }
        if (@($ArgumentList).Count -gt 0) {
            $quoted = @(foreach ($argument in @($ArgumentList)) { Quote-NativeArgument ([string]$argument) })
            $params.ArgumentList = ($quoted -join ' ')
        }
        $proc = Start-Process @params
        return [pscustomobject]@{
            Code = [int]$proc.ExitCode
            Out = (Read-Captured $outFile)
            Err = (Read-Captured $errFile)
        }
    } finally {
        Remove-Item -LiteralPath $outFile, $errFile -Force -ErrorAction SilentlyContinue
    }
}

function Resolve-CommandPath([string]$Name) {
    if (-not $Name) { return $null }
    if ([System.IO.Path]::IsPathRooted($Name)) {
        if (Test-Path -LiteralPath $Name -PathType Leaf) {
            return (Resolve-Path -LiteralPath $Name).Path
        }
        return $null
    }
    $cmd = Get-Command -Name $Name -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.CommandType -eq 'Application' -and $cmd.Source) { return $cmd.Source }
    return $null
}

function Require-Tool([string[]]$Names, [string]$Label) {
    foreach ($name in $Names) {
        $resolved = Resolve-CommandPath $name
        if ($resolved) { return $resolved }
    }
    die "$Label is required"
}

$repoDefault = 'https://github.com/zzzhty/oh-my-harness'
$repo = if ($env:OMH_REPO) { $env:OMH_REPO } else { $repoDefault }
if ($env:OMH_HOME) {
    $homeDir = $env:OMH_HOME
} elseif ($env:USERPROFILE) {
    # Python's Path.home() on Windows is USERPROFILE, not HOME.
    $homeDir = Join-Path $env:USERPROFILE '.oh-my-harness'
} elseif ($env:HOME) {
    $homeDir = Join-Path $env:HOME '.oh-my-harness'
} else {
    die 'OMH_HOME is required when USERPROFILE and HOME are unset'
}
$clone = Join-Path $homeDir 'repo'

if ($args.Count -ne 0) { die 'usage: install.ps1 [-Dev]' }
if ($Dev) {
    if ($env:OMH_VERSION -or $env:OMH_REF_URL -or $env:_OMH_UPDATE_DEV) {
        die '-Dev cannot be combined with release pins or an internal update'
    }
    if (Test-Path -LiteralPath $clone) {
        die "$clone already exists; for a managed installation use the managed CLI; if the first install failed, follow its recovery instructions"
    }
    if (Test-Path -LiteralPath (Join-Path $homeDir 'update-mode')) {
        die "$homeDir/update-mode already exists; use a fresh OMH home"
    }
}

$git = Require-Tool @('git.exe', 'git') 'git'
$curl = Require-Tool @('curl.exe', 'curl') 'curl'

function Require-CleanTree {
    # checkout can retain edits, including at the same tag. Ignored files can
    # also enter the distributor's file walk, so they are not exempt.
    $state = Invoke-Native -File $git -ArgumentList @(
        '-C', $clone, 'status', '--porcelain', '--untracked-files=all', '--ignored')
    if ($state.Err) { [Console]::Error.Write($state.Err) }
    if ($state.Code -ne 0) { die "cannot inspect $clone; leaving the checkout unchanged" }
    if ($state.Out.Trim()) {
        die "$clone has local changes or untracked files (including ignored files); preserve or move them outside the clone before retrying"
    }
}
# Refuse before fetching or running any code from an existing managed clone.
if (Test-Path -LiteralPath (Join-Path $clone '.git') -PathType Container) { Require-CleanTree }

# --- interpreter: >= 3.11 and able to seed a usable venv --------------------
# Same strategy selection as the runtime (ADR 0010): private copies first,
# symlinked seeding as the verified fallback for relocated builds (uv-managed
# CPython). Never a silently broken environment.
if ($env:OMH_PYTHON) {
    $python = Resolve-CommandPath $env:OMH_PYTHON
    if (-not $python) { die "cannot resolve an absolute path for $($env:OMH_PYTHON)" }
} else {
    $python = $null
    foreach ($name in @('python3', 'python', 'py')) {
        $python = Resolve-CommandPath $name
        if ($python) { break }
    }
    if (-not $python) { die 'Python 3.11 or newer is required' }
}
$version = Invoke-Native -File $python -ArgumentList @('-c', 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)')
if ($version.Code -ne 0) { die "$python is older than Python 3.11" }

$probe = Join-Path ([System.IO.Path]::GetTempPath()) ('omh-venv-probe-' + [guid]::NewGuid().ToString('n'))
[void][System.IO.Directory]::CreateDirectory($probe)
$seeded = $false
$venvErr = ''
$windows = [System.Environment]::OSVersion.Platform -eq [System.PlatformID]::Win32NT
try {
    foreach ($strategy in @('--copies', '--symlinks')) {
        $venv = Join-Path $probe 'venv'
        if (Test-Path -LiteralPath $venv) { Remove-Item -LiteralPath $venv -Recurse -Force }
        $result = Invoke-Native -File $python -ArgumentList @('-I', '-B', '-m', 'venv', $strategy, '--without-pip', $venv)
        if ($windows) {
            $venvPython = Join-Path (Join-Path $venv 'Scripts') 'python.exe'
        } else {
            $venvPython = Join-Path (Join-Path $venv 'bin') 'python'
        }
        $importOk = $false
        if ($result.Code -eq 0 -and (Test-Path -LiteralPath $venvPython -PathType Leaf)) {
            $import = Invoke-Native -File $venvPython -ArgumentList @('-c', 'import json')
            if ($import.Code -eq 0) { $importOk = $true }
        }
        if ($importOk) { $seeded = $true; break }
        $venvErr = [string]$result.Err
    }
} finally {
    if (Test-Path -LiteralPath $probe) {
        Remove-Item -LiteralPath $probe -Recurse -Force -ErrorAction SilentlyContinue
    }
}
if (-not $seeded) {
    if ($venvErr) {
        $lines = @($venvErr -split "`r?`n" | Where-Object { $_ -ne '' })
        $tail = @($lines | Select-Object -Last 5) -join "`n"
        if ($tail) { [Console]::Error.WriteLine($tail) }
    }
    die "$python cannot seed a usable venv (private copies and symlinks both failed); set OMH_PYTHON to a standard interpreter"
}

# Public -Dev is for a fresh install. The managed CLI owns update mode changes.
if ($Dev) {
    $mode = 'bootstrap'
    $tag = 'main'
    [void][System.IO.Directory]::CreateDirectory($homeDir)
    $staging = Join-Path $homeDir ('.repo.clone.' + [guid]::NewGuid().ToString('N'))
    try {
        $cloned = Invoke-Native -File $git -ArgumentList @('-c', 'core.autocrlf=false',
            'clone', '--quiet', '--no-checkout', '--no-tags', '--single-branch', '--branch', 'main', '--', $repo, $staging)
        if ($cloned.Err) { [Console]::Error.Write($cloned.Err) }
        if ($cloned.Code -ne 0) { throw 'could not clone the development source' }
        $head = Invoke-Native -File $git -ArgumentList @('-C', $staging, 'rev-parse', '--verify', 'refs/remotes/origin/main^{commit}')
        if ($head.Code -ne 0) { throw 'could not acquire refs/heads/main' }
        $pinned = $head.Out.Trim()
        $checkout = Invoke-Native -File $git -ArgumentList @('-C', $staging, '-c', 'core.autocrlf=false',
            'checkout', '--quiet', '--detach', $pinned)
        if ($checkout.Err) { [Console]::Error.Write($checkout.Err) }
        if ($checkout.Code -ne 0) { throw 'could not check out the development commit' }
        [System.IO.Directory]::Move($staging, $clone)
    } finally {
        if (Test-Path -LiteralPath $staging) { Remove-Item -LiteralPath $staging -Recurse -Force }
    }
    log "development: main at $pinned"
} elseif ($env:_OMH_UPDATE_DEV -eq '1') {
    if (-not (Test-Path -LiteralPath (Join-Path $clone '.git') -PathType Container)) {
        die 'development updates require a managed checkout'
    }
    $mode = 'upgrade'
    $tag = 'main'
    if (-not $env:OMH_REPO) {
        $origin = Invoke-Native -File $git -ArgumentList @('-C', $clone, 'remote', 'get-url', 'origin')
        if ($origin.Code -ne 0 -or -not $origin.Out.Trim()) {
            die 'development update requires origin or OMH_REPO'
        }
        $repo = $origin.Out.Trim()
    }
    $fetch = Invoke-Native -File $git -ArgumentList @('-C', $clone, 'fetch', '--no-tags', '--no-write-fetch-head', '--',
        $repo, '+refs/heads/main:refs/omh/update-main')
    if ($fetch.Err) { [Console]::Error.Write($fetch.Err) }
    if ($fetch.Code -ne 0) { die 'main fetch failed' }
    $head = Invoke-Native -File $git -ArgumentList @('-C', $clone, 'rev-parse', '--verify', 'refs/omh/update-main^{commit}')
    if ($head.Err) { [Console]::Error.Write($head.Err) }
    if ($head.Code -ne 0) { die 'main commit not found' }
    $pinned = $head.Out.Trim()
    log "development: main at $pinned"
} else {
    # --- release ----------------------------------------------------------------
    $prefix = 'https://github.com/'
    $api = $null
    if ($repo.StartsWith($prefix)) { $api = $repo.Substring($prefix.Length) }
    $tag = $env:OMH_VERSION
    if (-not $tag) {
        if (-not $api) { die 'OMH_VERSION is required when OMH_REPO is not a GitHub URL' }
        $latest = Invoke-Native -File $curl -ArgumentList @('-fsSL', "https://api.github.com/repos/$api/releases/latest")
        if ($latest.Err) { [Console]::Error.Write($latest.Err) }
        $tag = $null
        if ($latest.Code -eq 0 -and $latest.Out) {
            try { $tag = (ConvertFrom-Json -InputObject $latest.Out).tag_name } catch { $tag = $null }
        }
        if (-not $tag) { die 'could not resolve the latest release tag' }
    }
    log "release: $tag"

    # --- verification: pin the tag to the release ref asset ---------------------
    $refUrl = $env:OMH_REF_URL
    if (-not $refUrl) {
        if (-not $api) { die 'OMH_REF_URL is required when OMH_REPO is not a GitHub URL' }
        $refUrl = "https://github.com/$api/releases/download/$tag/omh-$tag.ref"
    }
    if ($refUrl -match '://') {
        $ref = Invoke-Native -File $curl -ArgumentList @('-fsSL', $refUrl)
        if ($ref.Err) { [Console]::Error.Write($ref.Err) }
        if ($ref.Code -ne 0) { die "ref asset not found: $refUrl" }
        $pinnedRaw = $ref.Out
    } else {
        if (-not (Test-Path -LiteralPath $refUrl -PathType Leaf)) { die "ref asset not found: $refUrl" }
        $pinnedRaw = [System.IO.File]::ReadAllText($refUrl)
    }
    $pinned = [regex]::Replace([string]$pinnedRaw, '\s', '')
    if ($pinned.Length -lt 40) { die "the ref asset does not hold a commit SHA: $refUrl" }
    # Let Git dereference the fetched object. Keep the candidate separate from
    # installed tags and HEAD until it proves the release pin.
    function Fetch-VerifiedTag([string]$Directory, [string]$Source) {
        $tagRef = 'refs/tags/' + $tag
        $candidate = 'refs/omh/candidate-' + [guid]::NewGuid().ToString('n')
        $PSNativeCommandUseErrorActionPreference = $false
        & $git check-ref-format $tagRef
        if ($LASTEXITCODE -ne 0) { throw "invalid release tag: $tag" }
        try {
            & $git -C $Directory fetch --quiet --no-tags --no-write-fetch-head -- $Source ("${tagRef}:$candidate")
            if ($LASTEXITCODE -ne 0) { throw "could not fetch tag $tag from $Source" }
            $resolved = & $git -C $Directory rev-parse --verify "${candidate}^{commit}"
            if ($LASTEXITCODE -ne 0 -or -not $resolved) { throw "tag $tag does not resolve to a commit" }
            if ($resolved -cne $pinned) { throw "tag $tag resolves to $resolved but the release pins $pinned" }
            $tagObject = & $git -C $Directory rev-parse --verify $candidate
            if ($LASTEXITCODE -ne 0 -or -not $tagObject) { throw "cannot read the verified tag $tag" }
            & $git -C $Directory update-ref $tagRef $tagObject
            if ($LASTEXITCODE -ne 0) { throw "cannot record the verified tag $tag" }
        } finally {
            & $git -C $Directory update-ref -d $candidate
            if ($LASTEXITCODE -ne 0) { throw 'could not remove the temporary release ref' }
        }
    }

    # --- acquire: bootstrap clone or in-place upgrade ---------------------------
    if ((Test-Path -LiteralPath $clone) -and -not (Test-Path -LiteralPath (Join-Path $clone '.git') -PathType Container)) {
        die "$clone exists and is not a git clone"
    }
    $mode = 'upgrade'
    if (Test-Path -LiteralPath (Join-Path $clone '.git') -PathType Container) {
        log "upgrading $clone"
        $releaseSource = if ($env:OMH_REPO) { $repo } else { 'origin' }
        Fetch-VerifiedTag $clone $releaseSource
    } else {
        $mode = 'bootstrap'
        log "cloning $repo into $clone"
        [void][System.IO.Directory]::CreateDirectory($homeDir)
        $staging = Join-Path $homeDir ('.repo.clone.' + [guid]::NewGuid().ToString('n'))
        try {
            $PSNativeCommandUseErrorActionPreference = $false
            & $git init --quiet -- $staging
            if ($LASTEXITCODE -ne 0) { throw 'could not initialize the staging repository' }
            & $git -C $staging remote add -- origin $repo
            if ($LASTEXITCODE -ne 0) { throw 'could not configure the release source' }
            Fetch-VerifiedTag $staging 'origin'
            & $git -C $staging -c core.autocrlf=false checkout --quiet --detach $pinned
            if ($LASTEXITCODE -ne 0) { throw 'could not check out the pinned release' }
            [System.IO.Directory]::Move($staging, $clone)
        } finally {
            if (Test-Path -LiteralPath $staging) { Remove-Item -LiteralPath $staging -Recurse -Force }
        }
    }
}
# --- preflight the pinned tree, then switch and delegate --------------------
# Keep the embedded Python in sync with install.sh.
$targetCode = @'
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
'@
$harnessList = if ($env:OMH_HARNESS) { $env:OMH_HARNESS } else { 'codex' }
$freshDevFlag = if ($Dev) { '1' } else { '0' }
$ran = Invoke-Native -File $python -ArgumentList @(
    '-I', '-B', '-c', $targetCode, $git, $clone, $homeDir, $mode, $harnessList, $tag, $pinned, $freshDevFlag)
if ($ran.Out) { [Console]::Out.Write($ran.Out) }
if ($ran.Err) { [Console]::Error.Write($ran.Err) }
if ($ran.Code -ne 0) { die 'target lifecycle failed' }

log "done: $tag at $clone"
exit 0
