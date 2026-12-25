"""Validate owned files and journal recoverable target mutations."""

from __future__ import annotations

import base64
import errno
import hashlib
import json
import re
from pathlib import Path

from .provider import rt

OWNER = ".omh-owner.json"
LOCK = ".omh-owner.lock"


def data(path):
    rt.safe_path(path)
    if not path.exists():
        return None
    if not path.is_file():
        rt.fail(f"Not an ordinary owned file: {path}", "OMH_FILE_INVALID")
    if path.stat().st_size > 128 * 1024 * 1024:
        rt.fail(f"File exceeds distribution limit: {path}", "OMH_FILE_INVALID")
    return path.read_bytes()


def tree(root):
    rt.safe_path(root)
    if not root.exists():
        return {}
    if not root.is_dir():
        rt.fail(f"Not a directory: {root}", "OMH_CONTENT_INVALID")
    result = {}
    for path in sorted(root.rglob("*")):
        rt.safe_path(path)
        if path.is_file():
            result[path.relative_to(root).as_posix()] = data(path)
        elif not path.is_dir():
            rt.fail(f"Unsupported filesystem object: {path}", "OMH_CONTENT_INVALID")
        if len(result) > 5000:
            rt.fail("Too many distribution files", "OMH_FILE_INVALID")
    return result


def sha(value):
    return hashlib.sha256(value).hexdigest()


def receipt(root, home):
    value = data(root / OWNER)
    if value is None:
        return None
    item = json.loads(value)
    if (
        item.get("owner") != "omh"
        or item.get("manager") != str(home)
        or item.get("target") != str(root)
    ):
        rt.fail(
            "Target belongs to a different owner; uninstall with that owner before handoff",
            "HARNESS_OWNER_CONFLICT",
        )
    if item.get("schemaVersion") != 1:
        rt.fail("Unsupported receipt", "OMH_RECEIPT_INVALID")
    if not isinstance(item["slots"], list) or not isinstance(item["files"], dict):
        rt.fail("Invalid receipt", "OMH_RECEIPT_INVALID")
    for slot in item["slots"]:
        relative(slot)
    for name, fingerprint in item["files"].items():
        relative(name)
        if not re.fullmatch(r"[0-9a-f]{64}", fingerprint) or not any(
            name.startswith(slot + "/") or name == slot for slot in item["slots"]
        ):
            rt.fail("Invalid ownership inventory", "OMH_RECEIPT_INVALID")
    return item


def relative(name):
    if (
        not name
        or "\\" in name
        or ":" in name
        or any(p in ("", ".", "..") for p in name.split("/"))
        or any(ord(c) < 32 for c in name)
        or Path(name).is_absolute()
    ):
        rt.fail("Invalid relative content path", "OMH_PATH_INVALID")
    for part in name.split("/"):
        if (
            part.endswith((".", " "))
            or any(c in '<>"|?*' for c in part)
            or re.fullmatch(r"(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?", part, re.I)
        ):
            rt.fail("Content path is not portable", "OMH_PATH_INVALID")
    return Path(name)


def journal_path(home, root):
    return home / "transactions" / (sha(str(root).encode()) + ".json")


def b64(value):
    return None if value is None else base64.b64encode(value).decode()


def unb64(value):
    return None if value is None else base64.b64decode(value, validate=True)


def write_value(path, value):
    if value is None:
        rt.safe_path(path)
        path.unlink(missing_ok=True)
    else:
        rt.atomic(path, value)


def clean_empty_directories(root, names):
    for name in names:
        try:
            path = rt.safe_path(root / relative(name))
            if path.is_dir():
                path.rmdir()
        except rt.RuntimeFailure:
            pass  # A later user link is outside cleanup ownership.
        except FileNotFoundError:
            pass
        except OSError as error:
            if error.errno not in (errno.ENOTEMPTY, errno.EEXIST, errno.ENOTDIR):
                raise


def recover(home, root):
    path = journal_path(home, root)
    raw = data(path)
    if raw is None:
        return False
    journal = json.loads(raw)
    if journal["target"] != str(root) or journal["manager"] != str(home):
        rt.fail("Recovery identity mismatch", "OMH_RECEIPT_INVALID")
    if not journal["committed"]:
        # Only rollback needs before/after matching. Committed recovery merely
        # finishes empty-directory cleanup and preserves subsequent user edits.
        for change in journal["changes"]:
            destination = root / relative(change["path"])
            if data(destination) not in (unb64(change["before"]), unb64(change["after"])):
                rt.fail(f"Post-failure edit preserved: {destination}", "HARNESS_RECOVERY_CONFLICT")
        for change in reversed(journal["changes"]):
            write_value(root / relative(change["path"]), unb64(change["before"]))
        clean_empty_directories(root, reversed(journal["createdDirectories"]))
    else:
        clean_empty_directories(root, journal["cleanupDirectories"])
    path.unlink()
    return True


def transact(home, root, changes):
    path = journal_path(home, root)
    if path.exists():
        rt.fail("Run recover before modifying this target", "HARNESS_RECOVERY_REQUIRED")
    if not changes:
        return
    if (
        len(changes) > 5000
        or sum(len(c["before"] or "") + len(c["after"] or "") for c in changes) > 128 * 1024 * 1024
    ):
        rt.fail("Distribution transaction exceeds limits", "OMH_FILE_INVALID")
    directories = set()
    for change in changes:
        parent = (root / relative(change["path"])).parent
        while parent != root:
            rt.safe_path(parent)
            if not parent.exists():
                directories.add(parent.relative_to(root).as_posix())
            parent = parent.parent
    cleanup = set()
    previous = next((unb64(c["before"]) for c in changes if c["path"] == OWNER), None)
    if previous:
        previous = json.loads(previous)
        for name in previous["files"]:
            parent = (root / relative(name)).parent
            while any(
                parent == root / slot or (root / slot) in parent.parents
                for slot in previous["slots"]
            ):
                cleanup.add(parent.relative_to(root).as_posix())
                parent = parent.parent
    journal = dict(
        schemaVersion=1,
        manager=str(home),
        target=str(root),
        committed=False,
        changes=changes,
        createdDirectories=sorted(directories, key=lambda p: (len(Path(p).parts), p)),
        cleanupDirectories=sorted(cleanup, key=lambda p: (-len(Path(p).parts), p)),
    )
    rt.atomic(path, rt.encode(journal))
    try:
        for change in changes:
            destination = root / relative(change["path"])
            if data(destination) != unb64(change["before"]):
                rt.fail("Target changed after planning", "OMH_STATE_CHANGED")
            write_value(destination, unb64(change["after"]))
        clean_empty_directories(root, journal["cleanupDirectories"])
        journal["committed"] = True
        rt.atomic(path, rt.encode(journal))
    except BaseException:
        # Ordinary failures roll back; hard interruption leaves the durable journal.
        recover(home, root)
        raise
    path.unlink()


def file_drift(root, old):
    result = {}
    for name, fingerprint in (old["files"] if old else {}).items():
        current = data(root / relative(name))
        if current is None:
            result[name] = "missing"
        elif sha(current) != fingerprint:
            result[name] = "modified"
    return result
