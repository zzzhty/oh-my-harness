"""Explicit, repository-local installation of the attribution hooks."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess

from .provider import rt
from .transactions import data

HOOK_NAMES = ("commit-msg", "pre-push")
RECEIPT = ".omh-attribution.json"


def add_command(commands, shared_flags, json_flag):
    parent = commands.add_parser("git-hook", help="manage optional repository Git hooks")
    actions = parent.add_subparsers(dest="git_hook_command", required=True)
    for action in ("install", "status", "uninstall"):
        leaf = actions.add_parser(action)
        shared_flags(leaf)
        json_flag(leaf)
        leaf.add_argument("--repo", type=Path, help="Git working directory (default: current directory)")


def git(repo, *args, missing=False):
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True, encoding="utf-8", errors="replace", check=False,
    )
    if missing and result.returncode == 1:
        return None
    if result.returncode:
        raise ValueError(f"Git hook inspection failed: {result.stderr.strip()}")
    return result.stdout.removesuffix("\n")


def paths(repo):
    if git(repo, "rev-parse", "--is-inside-work-tree") != "true":
        raise ValueError("Run omh git-hook in a Git working tree")
    directory = git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return rt.safe_path(Path(directory) / "hooks")


def digest(content):
    return hashlib.sha256(content).hexdigest() if content is not None else None


def owned_state(directory):
    raw = data(directory / RECEIPT)
    if raw is None:
        return {}
    record = json.loads(raw)
    if not isinstance(record, dict) or set(record) != set(HOOK_NAMES):
        raise ValueError("Invalid OMH hook receipt")
    for value in record.values():
        if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
            raise ValueError("Invalid OMH hook receipt")
    return record


def inspect(directory, owned):
    states = {}
    for name in HOOK_NAMES:
        path = directory / name
        content = data(path)
        if content is None:
            states[name] = "missing"
        elif path.stat().st_nlink != 1:
            states[name] = "unowned"
        elif name not in owned:
            states[name] = "unowned"
        elif digest(content) != owned[name]:
            states[name] = "modified"
        elif os.name != "nt" and not path.stat().st_mode & stat.S_IXUSR:
            states[name] = "not-executable"
        else:
            states[name] = "installed"
    return states


def output(action, states, custom_path, as_json):
    payload = {"action": action, "hooks": states, "customHooksPath": custom_path}
    if as_json:
        print(json.dumps(payload))
    else:
        for name, state in states.items():
            print(f"{name}: {state}")
        if custom_path is not None:
            print(f"Custom core.hooksPath: {custom_path} (default hooks are not active)")


def run(args, source):
    repo = rt.safe_path(args.repo.absolute() if args.repo is not None else Path.cwd())
    directory = paths(repo)
    custom = git(repo, "config", "--get", "core.hooksPath", missing=True)
    action = args.git_hook_command
    if action == "status":
        owned = owned_state(directory)
        states = inspect(directory, owned)
        output(action, states, custom, args.json)
        expected = "installed" if owned else "missing"
        return 1 if custom is not None or any(s != expected for s in states.values()) else 0
    if action == "install" and custom is not None:
        raise ValueError("Custom core.hooksPath is configured; OMH will not override it")
    with rt.lock(directory.parent / ".omh-hooks.lock"):
        custom = git(repo, "config", "--get", "core.hooksPath", missing=True)
        if action == "install" and custom is not None:
            raise ValueError("Custom core.hooksPath is configured; OMH will not override it")
        owned = owned_state(directory)
        states = inspect(directory, owned)
        if any(s in ("unowned", "modified") for s in states.values()):
            raise ValueError("Unowned or modified attribution hook exists; preserve it before retrying")
        if action == "install":
            contents = {name: data(source / "hooks" / name) for name in HOOK_NAMES}
            if any(content is None for content in contents.values()):
                raise ValueError("OMH source does not contain both attribution hooks")
            # Keep the previous files and receipt available for ordinary write failures.
            previous = {name: data(directory / name) for name in HOOK_NAMES}
            modes = {name: (directory / name).stat().st_mode & 0o777
                     for name, content in previous.items() if content is not None}
            changed = []
            try:
                for name, content in contents.items():
                    path = directory / name
                    changed.append(name)
                    if previous[name] != content:
                        rt.atomic(path, content)
                    if os.name != "nt":
                        path.chmod(0o755)
                rt.atomic(directory / RECEIPT, rt.encode({name: digest(value) for name, value in contents.items()}))
            except OSError:
                for name in reversed(changed):
                    path = directory / name
                    if previous[name] is None:
                        path.unlink(missing_ok=True)
                    else:
                        if data(path) != previous[name]:
                            rt.atomic(path, previous[name])
                        if os.name != "nt":
                            path.chmod(modes[name])
                raise
        else:
            # Never delete a foreign hook or change core.hooksPath.
            for name in owned:
                (directory / name).unlink(missing_ok=True)
            (directory / RECEIPT).unlink(missing_ok=True)
        states = inspect(directory, owned_state(directory))
    output(action, states, custom, args.json)
    return 0
