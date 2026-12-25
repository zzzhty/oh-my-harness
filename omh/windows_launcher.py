"""Generate the Windows command shim and its Unicode-safe PowerShell helper."""

from __future__ import annotations

import base64
from pathlib import Path

MARKER = "rem oh-my-harness standalone launcher v1"
HELPER_MARKER = "# oh-my-harness standalone launcher v1"


def companion(path: Path) -> Path:
    return path.with_name("omh-launcher.ps1")


def command_script() -> bytes:
    # Keep the batch file ASCII; the companion holds Unicode paths. Do not
    # use CALL (which would expand percent expressions in forwarded arguments).
    return (
        "@echo off\r\n"
        + MARKER
        + "\r\nsetlocal DisableDelayedExpansion\r\n"
        + '"%SystemRoot%\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" '
        + '-NoProfile -NonInteractive -ExecutionPolicy Bypass -File "%~dp0omh-launcher.ps1" %*\r\n'
        + "exit /b %errorlevel%\r\n"
    ).encode("ascii")


def literal(value: Path) -> str:
    encoded = base64.b64encode(str(value).encode("utf-8")).decode("ascii")
    return "[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('" + encoded + "'))"


def powershell_script(source: Path, python: Path) -> bytes:
    # A BOM is necessary for Windows PowerShell 5.1 to read UTF-8 path literals.
    # ProcessStartInfo passes native argv even on PowerShell 5.1.
    script = r"""# Invoke through the adjacent omh.cmd.
# oh-my-harness standalone launcher v1
$ErrorActionPreference = 'Stop'
# Encode redirected diagnostics without changing the caller's console code page.
if ([Console]::IsErrorRedirected) {
    $stderr = [IO.StreamWriter]::new([Console]::OpenStandardError(), [Text.UTF8Encoding]::new($false))
    $stderr.AutoFlush = $true
    [Console]::SetError($stderr)
}
function Quote-NativeArgument([string]$value) {
    return '"' + ([regex]::Replace(([regex]::Replace($value, '(\\*)"', '$1$1\"')), '(\\+)$', '$1$1')) + '"'
}
$start = New-Object System.Diagnostics.ProcessStartInfo
$start.UseShellExecute = $false
"""
    script += f"$start.FileName = {literal(python)}\n"
    script += f"$source = {literal(source)}\n"
    script += r"""$entry = 'import sys, runpy; sys.path.insert(0, sys.argv.pop(1)); runpy.run_module("omh", run_name="__main__", alter_sys=True)'
$forward = @('-I', '-B', '-c', $entry, $source) + @($args)
$start.Arguments = (($forward | ForEach-Object { Quote-NativeArgument ([string]$_) }) -join ' ')
$process = [System.Diagnostics.Process]::Start($start)
$process.WaitForExit()
exit $process.ExitCode
"""
    return script.encode("utf-8-sig")


def owned(content: bytes | None, marker: str) -> bool:
    return content is not None and content.splitlines()[1:2] == [marker.encode("ascii")]
