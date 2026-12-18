"""Canonicalize the plugin tree before computing its distribution digest."""

from __future__ import annotations

import hashlib
import json
import os
import stat
from pathlib import Path

IDENTITY_ALGORITHM = "sha256-canonical-plugin-tree-v1"
PLUGIN_MANIFEST = Path(".codex-plugin/plugin.json")
_REPARSE_POINT_FLAG = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
_TRANSIENT_DIRECTORY_NAMES = frozenset(
    {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
)
_TRANSIENT_FILE_NAMES = frozenset({".DS_Store"})
_TRANSIENT_FILE_SUFFIXES = (".pyc", ".pyo")


class PluginIdentityError(ValueError):
    """Raised when a plugin package cannot produce a deterministic identity."""


def _update_digest_record(digest: "hashlib._Hash", value: bytes) -> None:
    digest.update(len(value).to_bytes(8, byteorder="big"))
    digest.update(value)


def _canonical_text_payload(payload: bytes) -> bytes:
    if b"\0" in payload:
        return payload
    try:
        payload.decode("utf-8")
    except UnicodeDecodeError:
        return payload
    return payload.replace(b"\r\n", b"\n")


def _metadata_is_reparse_point(metadata: os.stat_result) -> bool:
    return bool(
        _REPARSE_POINT_FLAG and getattr(metadata, "st_file_attributes", 0) & _REPARSE_POINT_FLAG
    )


def _is_transient(relative: Path, *, is_directory: bool) -> bool:
    name = relative.name
    if is_directory:
        return name in _TRANSIENT_DIRECTORY_NAMES
    return name in _TRANSIENT_FILE_NAMES or name.endswith(_TRANSIENT_FILE_SUFFIXES)


def _canonical_manifest_payload(path: Path, *, base_version: str) -> bytes:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PluginIdentityError(
            f"plugin manifest is not valid readable JSON: {path}: {exc}"
        ) from exc
    if not isinstance(payload, dict):
        raise PluginIdentityError(f"plugin manifest must be an object: {path}")
    payload["version"] = f"{base_version}+codex.<content-identity>"
    return (
        json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode("utf-8")


def canonical_plugin_package_digest(plugin_root: Path, *, base_version: str) -> str:
    """Hash the cross-platform canonical payload copied into the Codex plugin cache."""

    try:
        root_metadata = plugin_root.lstat()
    except OSError as exc:
        raise PluginIdentityError(
            f"plugin package root cannot be inspected: {plugin_root}: {exc}"
        ) from exc
    if (
        not stat.S_ISDIR(root_metadata.st_mode)
        or _metadata_is_reparse_point(root_metadata)
        or plugin_root.is_symlink()
    ):
        raise PluginIdentityError(
            f"plugin package root must be an ordinary directory: {plugin_root}"
        )

    entries: list[tuple[Path, str, Path]] = []
    pending = [plugin_root]
    casefolded: dict[str, str] = {}
    while pending:
        directory = pending.pop()
        try:
            children = sorted(directory.iterdir(), key=lambda item: item.name)
        except OSError as exc:
            raise PluginIdentityError(
                f"plugin package directory is unreadable: {directory}: {exc}"
            ) from exc
        for child in children:
            relative = child.relative_to(plugin_root)
            try:
                metadata = child.lstat()
            except OSError as exc:
                raise PluginIdentityError(
                    f"plugin package entry cannot be inspected: {child}: {exc}"
                ) from exc
            is_directory = stat.S_ISDIR(metadata.st_mode)
            if _is_transient(relative, is_directory=is_directory):
                continue
            if child.is_symlink() or _metadata_is_reparse_point(metadata):
                raise PluginIdentityError(
                    f"plugin package contains a link or reparse point: {child}"
                )
            if is_directory:
                kind = "directory"
                pending.append(child)
            elif stat.S_ISREG(metadata.st_mode):
                kind = "file"
            else:
                raise PluginIdentityError(
                    f"plugin package contains an unsupported entry type: {child}"
                )

            portable_path = relative.as_posix()
            folded = portable_path.casefold()
            previous = casefolded.get(folded)
            if previous is not None and previous != portable_path:
                raise PluginIdentityError(
                    "plugin package contains case-colliding paths: "
                    f"{previous!r} and {portable_path!r}"
                )
            casefolded[folded] = portable_path
            entries.append((relative, kind, child))

    digest = hashlib.sha256()
    digest.update((IDENTITY_ALGORITHM + "\0").encode("ascii"))
    for relative, kind, path in sorted(entries, key=lambda item: item[0].as_posix()):
        _update_digest_record(digest, relative.as_posix().encode("utf-8"))
        _update_digest_record(digest, kind.encode("ascii"))
        if kind == "directory":
            payload = b""
        elif relative == PLUGIN_MANIFEST:
            payload = _canonical_manifest_payload(path, base_version=base_version)
        else:
            try:
                payload = _canonical_text_payload(path.read_bytes())
            except OSError as exc:
                raise PluginIdentityError(
                    f"plugin package file is unreadable: {path}: {exc}"
                ) from exc
        _update_digest_record(digest, payload)
    return digest.hexdigest()
