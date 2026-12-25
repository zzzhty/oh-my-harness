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
param([switch]$Dev, [switch]$AddToPath, [switch]$Force)

$ErrorActionPreference = 'Stop'
# Encode redirected diagnostics without changing the caller's console code page.
if ([Console]::IsErrorRedirected) {
    $stderr = [IO.StreamWriter]::new([Console]::OpenStandardError(), [Text.UTF8Encoding]::new($false))
    $stderr.AutoFlush = $true
    [Console]::SetError($stderr)
}
if ([Console]::IsOutputRedirected) {
    $stdout = [IO.StreamWriter]::new([Console]::OpenStandardOutput(), [Text.UTF8Encoding]::new($false))
    $stdout.AutoFlush = $true
    [Console]::SetOut($stdout)
}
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

# Same Windows argv quoting as plugins/workflow/scripts/run.ps1.
# ProcessStartInfo preserves argument boundaries on PowerShell 5.1.
function Quote-NativeArgument([string]$value) {
    if ($null -eq $value) { $value = '' }
    return '"' + ([regex]::Replace(([regex]::Replace($value, '(\\*)"', '$1$1\"')), '(\\+)$', '$1$1')) + '"'
}

function Invoke-Native {
    param(
        [Parameter(Mandatory = $true)][string]$File,
        [string[]]$ArgumentList = @(),
        [string]$WorkingDirectory
    )
    # Without shell execution the child inherits the caller's console, including
    # Windows PowerShell 5.1. Only its redirected streams are captured.
    $start = New-Object System.Diagnostics.ProcessStartInfo
    $start.FileName = $File
    $start.UseShellExecute = $false
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    $start.StandardOutputEncoding = [Text.UTF8Encoding]::new($false)
    $start.StandardErrorEncoding = [Text.UTF8Encoding]::new($false)
    if ($WorkingDirectory) { $start.WorkingDirectory = $WorkingDirectory }
    $start.Arguments = ((@($ArgumentList) | ForEach-Object { Quote-NativeArgument ([string]$_) }) -join ' ')
    $proc = [System.Diagnostics.Process]::Start($start)
    try {
        # Drain both streams concurrently before waiting to avoid pipe deadlocks.
        $out = $proc.StandardOutput.ReadToEndAsync()
        $err = $proc.StandardError.ReadToEndAsync()
        $proc.WaitForExit()
        return [pscustomobject]@{
            Code = [int]$proc.ExitCode
            Out = $out.GetAwaiter().GetResult()
            Err = $err.GetAwaiter().GetResult()
        }
    } finally {
        $proc.Dispose()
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

if ($args.Count -ne 0) { die 'usage: install.ps1 [-Dev] [-AddToPath] [-Force]' }
if (-not $Force -and $env:_OMH_FORCE -eq '1') { $Force = $true }
if ($AddToPath -and [System.Environment]::OSVersion.Platform -ne [System.PlatformID]::Win32NT) {
    die '-AddToPath requires Windows; use install.sh for POSIX startup files'
}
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
        if (-not (Test-Path -LiteralPath (Join-Path $staging 'omh\bootstrap.py') -PathType Leaf)) {
            die 'selected source lacks omh/bootstrap.py; choose a supported source'
        }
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
            if (-not (Test-Path -LiteralPath (Join-Path $staging 'omh\bootstrap.py') -PathType Leaf)) {
                die 'selected source lacks omh/bootstrap.py; choose a supported source'
            }
            [System.IO.Directory]::Move($staging, $clone)
        } finally {
            if (Test-Path -LiteralPath $staging) { Remove-Item -LiteralPath $staging -Recurse -Force }
        }
    }
}
# --- preflight the pinned tree, then switch and delegate --------------------
# Target lifecycle belongs to the pinned source.
$harnessList = if ($env:OMH_HARNESS) { $env:OMH_HARNESS } else { 'codex' }
$freshDevFlag = if ($Dev) { '1' } else { '0' }
$pathValue = if ($AddToPath) { 'user' } else { '' }
$lifecycleRoot = $clone
$preview = $null
try {
    if ($mode -eq 'upgrade') {
        $preview = Join-Path ([System.IO.Path]::GetTempPath()) ('omh-release-preview-' + [guid]::NewGuid().ToString('n'))
        [void][System.IO.Directory]::CreateDirectory($preview)
        $extract = Invoke-Native -File $python -ArgumentList @(
            '-I', '-B', '-c',
            'import io, subprocess, sys, zipfile; git_exe, clone, pinned, preview = sys.argv[1:]; archive = subprocess.check_output([git_exe, "-C", clone, "archive", "--format=zip", pinned]); zipfile.ZipFile(io.BytesIO(archive)).extractall(preview)',
            $git, $clone, $pinned, $preview)
        if ($extract.Err) { [Console]::Error.Write($extract.Err) }
        if ($extract.Code -ne 0) { die 'cannot preview the pinned tree' }
        $lifecycleRoot = $preview
    }
    $bootstrap = Join-Path $lifecycleRoot 'omh\bootstrap.py'
    if (-not (Test-Path -LiteralPath $bootstrap -PathType Leaf)) { die 'selected source lacks omh/bootstrap.py; choose a supported source' }
    $launcher = 'import runpy, sys; sys.path.insert(0, sys.argv[1]); sys.argv = ["omh.bootstrap", *sys.argv[2:]]; runpy.run_module("omh.bootstrap", run_name="__main__")'
    $bootstrapArgs = @(
        '-I', '-B', '-c', $launcher, $lifecycleRoot,
        '--git', $git, '--clone', $clone, '--destination', $clone,
        '--home', $homeDir, '--mode', $mode, '--harness-list', $harnessList,
        '--tag', $tag, '--pinned', $pinned, '--fresh-dev', $freshDevFlag,
        '--path', $pathValue, '--stage-dir', ''
    )
    if ($Force) { $bootstrapArgs += '--force' }
    $ran = Invoke-Native -File $python -ArgumentList $bootstrapArgs
    if ($ran.Out) { [Console]::Out.Write($ran.Out) }
    if ($ran.Err) { [Console]::Error.Write($ran.Err) }
    if ($ran.Code -ne 0) { die 'target lifecycle failed' }
} finally {
    if ($preview -and (Test-Path -LiteralPath $preview)) {
        Remove-Item -LiteralPath $preview -Recurse -Force -ErrorAction SilentlyContinue
    }
}

log "done: $tag at $clone"
exit 0
