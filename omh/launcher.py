"""Manage the local command independently of installed targets."""

from __future__ import annotations

import json
import os
import shlex
from pathlib import Path

from . import shell_path, windows_launcher, windows_path
from .provider import rt
from .transactions import data

# ADR 0006: static launcher. No state, self-update, PATH search, or fallback.
SHIM_MARKER = "# oh-my-harness standalone launcher v1"
SHIM_NAME = "omh"


def shim_target(bin_dir):
    return (
        rt.safe_path(bin_dir if bin_dir is not None else Path.home() / ".local" / "bin")
    ) / (SHIM_NAME + ".cmd" if os.name == "nt" else SHIM_NAME)


def shim_owned(content):
    return windows_launcher.owned(content, windows_launcher.MARKER if os.name == "nt" else SHIM_MARKER)


def shim_script(source, python):
    # shlex.quote keeps Unicode literal and stops `$()` / quotes from being shell syntax.
    return (
        "#!/bin/sh\n"
        + SHIM_MARKER
        + "\n"
        + f"export PYTHONPATH={shlex.quote(str(source))}\n"
        + f'exec {shlex.quote(str(python))} -B -m omh "$@"\n'
    ).encode()


def check_owned(path, owned):
    current = data(path)
    if current is not None and not owned(current):
        rt.fail(f"Unowned launcher exists: {path}", "HARNESS_CONFLICT")


def helper_owned(content):
    return windows_launcher.owned(content, windows_launcher.HELPER_MARKER)


def recorded_bin_dir(home, bin_dir):
    raw = data(home / "shim.json")
    if raw is None:
        return bin_dir
    record = json.loads(raw)
    path = rt.safe_path(Path(record["path"]))
    directory = rt.safe_path(Path(record["binDir"]))
    if shim_target(directory) != path:
        rt.fail("Invalid launcher location in shim.json", "OMH_RECEIPT_INVALID")
    if os.name == "nt" and bin_dir is not None and bin_dir != directory:
        rt.fail("Uninstall the owned Windows launcher before changing its directory", "HARNESS_CONFLICT")
    return bin_dir if bin_dir is not None else directory


def shim_preflight(bin_dir, shell):
    launcher = shim_target(bin_dir)
    check_owned(launcher, shim_owned)
    if os.name == "nt":
        check_owned(windows_launcher.companion(launcher), helper_owned)
        return windows_path.preflight(launcher.parent) if shell else None
    return shell_path.profile(shell, launcher.parent)


def write_shim(home, bin_dir, source, python):
    path = shim_target(bin_dir)
    # Recheck after projection before touching either command file.
    check_owned(path, shim_owned)
    if os.name == "nt":
        companion = windows_launcher.companion(path)
        check_owned(companion, helper_owned)
        payload = windows_launcher.powershell_script(source, python)
        if data(companion) != payload:
            rt.atomic(companion, payload)
        script = windows_launcher.command_script()
    else:
        script = shim_script(source, python)
    if data(path) != script:
        # Use safe defaults even under a group-writable umask. Leave existing modes alone.
        for parent in reversed(path.parents):
            if not parent.exists():
                parent.mkdir(mode=0o755, exist_ok=True)
        rt.atomic(path, script)
        if os.name != "nt":
            os.chmod(path, 0o755)
    rt.atomic(
        home / "shim.json",
        rt.encode(
            dict(binDir=str(path.parent), path=str(path), source=str(source), python=str(python))
        ),
    )
    return path


def remove_shim(home):
    raw = data(home / "shim.json")
    if raw is None:
        return
    path = rt.safe_path(Path(json.loads(raw)["path"]))
    if os.name == "nt":
        companion = windows_launcher.companion(path)
        check_owned(companion, helper_owned)
        if helper_owned(data(companion)):
            companion.unlink()
    if shim_owned(data(path)):
        path.unlink()
    (home / "shim.json").unlink(missing_ok=True)
