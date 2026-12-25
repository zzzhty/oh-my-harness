"""Verify the real installer process helper on Windows PowerShell and pwsh."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
PROBE = r"""
param([string]$Installer, [string]$Python, [string]$Directory)
$ErrorActionPreference = 'Stop'
$stdout = [IO.StreamWriter]::new([Console]::OpenStandardOutput(), [Text.UTF8Encoding]::new($false))
$stdout.AutoFlush = $true
[Console]::SetOut($stdout)
$stderr = [IO.StreamWriter]::new([Console]::OpenStandardError(), [Text.UTF8Encoding]::new($false))
$stderr.AutoFlush = $true
[Console]::SetError($stderr)
$tokens = $null
$errors = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile(
    $Installer, [ref]$tokens, [ref]$errors)
if ($errors.Count) { throw 'installer parse failure' }
foreach ($name in @('Quote-NativeArgument', 'Invoke-Native')) {
    $fn = $ast.Find({
        param($node)
        $node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and
            $node.Name -eq $name
    }, $true)
    if (-not $fn) { throw "missing $name" }
    . ([scriptblock]::Create($fn.Extent.Text))
}
$code = @'
import ctypes, json, os, sys
ids = (ctypes.c_ulong * 256)()
count = ctypes.windll.kernel32.GetConsoleProcessList(ids, len(ids))
print(json.dumps(dict(console=list(ids[:count]), args=sys.argv[1:], cwd=os.getcwd())))
print("x" * 131072)
print("\u7a7a\u95f4" + "y" * 131072, file=sys.stderr)
sys.exit(17)
'@
$result = Invoke-Native -File $Python -WorkingDirectory $Directory -ArgumentList @(
    '-X', 'utf8', '-c', $code, '', 'two words', 'a"b', 'ending\', 'literal $() %VAR%')
$parts = $result.Out -split '\r?\n'
$payload = [ordered]@{
    parent = $PID
    child = ConvertFrom-Json -InputObject $parts[0]
    stdoutCount = $parts[1].Length
    stderr = $result.Err.TrimEnd()
    code = $result.Code
}
[Console]::Out.WriteLine(($payload | ConvertTo-Json -Depth 5 -Compress))
"""


@unittest.skipUnless(os.name == "nt", "Windows console inheritance")
class InstallerConsoleTests(unittest.TestCase):
    def test_native_capture_inherits_console_and_preserves_streams(self):
        for name in ("powershell", "pwsh"):
            program = shutil.which(name)
            if not program:
                continue
            with self.subTest(shell=name), tempfile.TemporaryDirectory(
                prefix="OMH console "
            ) as directory:
                script = Path(directory) / "probe.ps1"
                script.write_text(PROBE, encoding="utf-8")
                # Give the test parent a known console even on headless CI.
                # Hide only this test console, not any production process.
                startup = subprocess.STARTUPINFO()
                startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                startup.wShowWindow = subprocess.SW_HIDE
                result = subprocess.run(
                    [program, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                     str(script), str(ROOT / "install.ps1"), sys.executable, directory],
                    startupinfo=startup,
                    creationflags=subprocess.CREATE_NEW_CONSOLE,
                    capture_output=True, timeout=60, encoding="utf-8",
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                payload = json.loads(result.stdout)
                child = payload["child"]
                self.assertIn(payload["parent"], child["console"], child)
                self.assertEqual(child["args"], ["", "two words", 'a"b', "ending\\", "literal $() %VAR%"])
                self.assertEqual(Path(child["cwd"]), Path(directory))
                self.assertEqual(payload["stdoutCount"], 131072)
                self.assertEqual(payload["stderr"], "\u7a7a\u95f4" + "y" * 131072)
                self.assertEqual(payload["code"], 17)
