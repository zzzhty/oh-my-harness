"""Index custom targets and report live ownership, drift and recovery state."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from . import parameters, update
from .provider import rt
from .transactions import OWNER, data, file_drift, journal_path

# ADR 0007: the home keeps an index of targets it installed. The index is a
# hint for status; each target's receipt remains the truth and is verified live.
TARGETS_FILE = "targets.json"
# Serializes home-index read-modify-write. Non-blocking, same as the target lock.
HOME_LOCK = ".omh-home.lock"


def load_targets(home):
    raw = data(home / TARGETS_FILE)
    return parameters.canonical_index(json.loads(raw) if raw else {})


def save_targets(home, value):
    if value:
        rt.atomic(home / TARGETS_FILE, rt.encode(value))
    else:
        (home / TARGETS_FILE).unlink(missing_ok=True)


def remember_target(home, root, harness, skills, installed):
    with rt.lock(home / HOME_LOCK):
        targets = load_targets(home)
        if installed:
            targets[str(root)] = dict(harness=harness, skillsRoot=str(skills))
        else:
            targets.pop(str(root), None)
        save_targets(home, targets)
        return bool(targets)


def target_state(home, root):
    item = dict(target=str(root))
    raw = data(root / OWNER)
    if raw is None:
        return dict(item, state="missing")
    try:
        value = json.loads(raw)
        owner, manager = value["owner"], value["manager"]
    except (ValueError, KeyError, TypeError):
        return dict(item, state="invalid-receipt")
    if owner != "omh":
        return dict(item, state="foreign", owner=owner)
    if manager != str(home):
        return dict(item, state="other-home", manager=manager)
    try:
        drift = file_drift(root, value)
    except (KeyError, TypeError, ValueError):
        return dict(item, state="invalid-receipt")
    return dict(
        item,
        state="installed",
        owner=owner,
        harness=None,
        files=len(value.get("files", {})),
        sourceIdentity=str(value.get("sourceIdentity", ""))[:12],
        modified=drift,
        recoveryRequired=journal_path(home, root).exists(),
    )


def default_roots(roots):
    for name, folder in roots.items():
        yield Path.home() / folder, name


def overview(home, roots, selected_harness=None):
    targets = {}
    for root, entry in load_targets(home).items():
        targets[root] = entry.get("harness")
    for root, harness in default_roots(roots):
        if (root / OWNER).exists():
            targets.setdefault(str(root), harness)
    return [
        dict(target_state(home, rt.safe_path(Path(root))), harness=harness or "?")
        for root, harness in sorted(targets.items())
        if selected_harness in (None, harness)
    ]


def clean(item):
    return item["state"] == "installed" and not item["modified"] and not item["recoveryRequired"]


def runtime_version(prepared):
    root = prepared.get("root") if isinstance(prepared, dict) else None
    if not root:
        return ""
    line = data(Path(root) / "pyvenv.cfg")
    if not line:
        return ""
    for part in line.decode("utf-8", "replace").splitlines():
        if part.startswith("version = "):
            return part[10:].strip()
    return ""


def runtime_entries(home):
    """Group id and pyvenv.cfg version. This is the machine form of the text summary."""
    raw = data(home / "runtime-state.json")
    if raw is None:
        return []
    return [
        dict(id=group, version=runtime_version(prepared))
        for group, prepared in sorted(json.loads(raw).items())
    ]


def runtime_summary(entries):
    return " ".join(
        f"{item['id']}({item['version']})" if item["version"] else item["id"] for item in entries
    )


def print_overview(home, items, as_json):
    entries = runtime_entries(home)
    shim = data(home / "shim.json")
    source_update = update.status(home, data)
    if as_json:
        result = dict(
            home=str(home),
            launcher=json.loads(shim) if shim else None,
            runtimes=entries,
            targets=items,
        )
        if source_update is not None:
            result["update"] = source_update
        print(json.dumps(result))
        return
    print(f"omh home: {home}")
    if source_update is not None:
        print(f"update: {source_update['mode']} · {source_update['commit'] or 'unknown commit'}")
    if shim:
        record = json.loads(shim)
        print(f"launcher: {record['path']} → {record['source']}")
    runtimes = runtime_summary(entries)
    if runtimes:
        print(f"runtimes: {runtimes}")
    print()
    for item in items:
        label = item["target"] + (f" ({item['harness']})" if item.get("harness") else "")
        if item["state"] == "installed":
            detail = f"{item['files']} files"
            if item.get("sourceIdentity"):
                detail += f" · source {item['sourceIdentity']}"
            if item["recoveryRequired"]:
                hint = (
                    f"omh recover --harness {item['harness']}"
                    if item.get("harness") and item["harness"] != "?"
                    else "omh recover"
                )
                print(f"  ✗ {label} · {detail} · recovery pending → {hint}")
            elif item["modified"]:
                names = ", ".join(list(item["modified"])[:4]) + (
                    " …" if len(item["modified"]) > 4 else ""
                )
                print(
                    f"  ! {label} · {detail} · {len(item['modified'])} modified/missing: {names} (full list: omh status --json)"
                )
            else:
                print(f"  ✓ {label} · {detail} · clean")
        elif item["state"] == "missing":
            print(f"  ! {label} · receipt missing (uninstalled elsewhere or never installed)")
        else:
            extra = (
                f" · {item.get('owner') or item.get('manager') or 'unreadable'}"
                if item["state"] != "invalid-receipt"
                else ""
            )
            print(f"  ! {label} · {item['state']}{extra}")
    if not items:
        print("no installed targets recorded")
    abnormal = [i for i in items if not clean(i)]
    print(
        f"\nsummary: {len(items)} target{'s' if len(items) != 1 else ''}, "
        + ("all clean" if not abnormal else f"{len(abnormal)} need attention")
    )


def default_target_hint(home, harness, skills_flag, as_json):
    # Read-only nudge (ADR 0008): --harness defaults to codex, which is
    # probably not what a multi-harness home means.
    default_root = Path.home() / ".codex"
    if harness != "codex" or skills_flag is not None or as_json:
        return
    indexed = load_targets(home)
    if str(default_root) in indexed or (default_root / OWNER).exists():
        return
    others = sorted({entry.get("harness") for entry in indexed.values()} - {None, "codex"})
    if others:
        print(
            f"note: --harness defaults to codex; installed targets: {', '.join(others)}",
            file=sys.stderr,
        )
