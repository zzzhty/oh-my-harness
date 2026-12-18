"""Manage the local POSIX command independently of installed targets."""

from __future__ import annotations

import json
import os
import shlex
from pathlib import Path

from .provider import rt
from .transactions import data

# ADR 0006: static POSIX launcher. No state, self-update, PATH search, or fallback.
SHIM_MARKER = "# oh-my-harness standalone launcher v1"
SHIM_NAME = "omh"


def shim_target(bin_dir):
    return (
        rt.safe_path(bin_dir if bin_dir is not None else Path.home() / ".local" / "bin")
    ) / SHIM_NAME


def shim_owned(content):
    return content is not None and content.split(b"\n", 2)[1:2] == [SHIM_MARKER.encode()]


def shim_script(source, python):
    # shlex.quote keeps Unicode literal and stops `$()` / quotes from being shell syntax.
    return (
        "#!/bin/sh\n"
        + SHIM_MARKER
        + "\n"
        + f"export PYTHONPATH={shlex.quote(str(source))}\n"
        + f'exec {shlex.quote(str(python))} -B -m omh "$@"\n'
    ).encode()


def shim_preflight(bin_dir):
    if os.name == "nt":
        return
    current = data(shim_target(bin_dir))
    if current is not None and not shim_owned(current):
        rt.fail(f"Unowned {SHIM_NAME} launcher exists in the bin directory", "HARNESS_CONFLICT")


def write_shim(home, bin_dir, source, python):
    if os.name == "nt":
        return
    path = shim_target(bin_dir)
    script = shim_script(source, python)
    if data(path) != script:
        path.parent.mkdir(parents=True, exist_ok=True)
        rt.atomic(path, script)
        os.chmod(path, 0o755)
    rt.atomic(
        home / "shim.json",
        rt.encode(
            dict(binDir=str(path.parent), path=str(path), source=str(source), python=str(python))
        ),
    )


def remove_shim(home):
    raw = data(home / "shim.json")
    if raw is None:
        return
    path = rt.safe_path(Path(json.loads(raw)["path"]))
    if shim_owned(data(path)):
        path.unlink()
    (home / "shim.json").unlink(missing_ok=True)
