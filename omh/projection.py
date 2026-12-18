"""Prepare runtime bindings and compute a conflict-checked target change set."""

from __future__ import annotations

import json
import re
import sys
import tomllib
from pathlib import Path

from .provider import rt
from .targets import HOME_LOCK
from .transactions import OWNER, b64, data, journal_path, receipt, relative, sha, tree

SHADOWS = {"codex": ("AGENTS.override.md",), "grok": ("Claude.md", "AGENT.md")}
INSTRUCTIONS_SOURCE = "agents/global-instructions.md"

SHARED_ASSIGNMENT = re.compile(rb"(?m)^OMH_SHARED_SCRIPTS[ \t]*=[ \t]*[^\r\n]+")


def progress(message):
    # TTY-gated: interactive terminals see life, logs and captures stay clean.
    if getattr(sys.stderr, "isatty", lambda: False)():
        print(message, file=sys.stderr, flush=True)


def manifest(source):
    value = json.loads(data(source / "content-manifest.json"))
    if value["schemaVersion"] != 1 or value["product"] != "omh-content":
        rt.fail("Unsupported content manifest", "OMH_CONTENT_INVALID")
    if not isinstance(value.get("runtimeGroups"), list):
        rt.fail("Unsupported content manifest", "OMH_CONTENT_INVALID")
    if set(value["compositions"]["default"]) != {p["name"] for p in value["packages"]}:
        rt.fail("Unsupported composition", "OMH_CONTENT_INVALID")
    return value


def prepare_runtimes(source, home, python, deployment, external, offline):
    result = {}
    groups = manifest(source)["runtimeGroups"]
    for index, spec in enumerate(groups, 1):
        progress(f"[{index}/{len(groups)}] preparing runtime '{spec['id']}' ...")
        result[spec["id"]] = rt.prepare(
            dict(
                protocol=1,
                spec=spec,
                bundleRoot=str(source),
                python=str(python),
                deploymentRoot=str(deployment),
                externalVenv=str(external) if external else None,
                wheelCache=str(home / "cache/wheels"),
                offline=offline,
            )
        )
        progress(f"[{index}/{len(groups)}] runtime '{spec['id']}' ready")
    # This is standalone configuration, never emitted by the runtime provider itself.
    # The lock covers the publish only; venv creation stays outside it.
    with rt.lock(home / HOME_LOCK):
        rt.atomic(home / "runtime-state.json", rt.encode(result))
    return result


def bind_shared_scripts(content, support):
    """Rewrite the one OMH_SHARED_SCRIPTS assignment to the installed support directory.

    The constant is the contract. The repository expression may change shape;
    a missing or repeated assignment fails closed instead of shipping a stale path.
    """
    if b"OMH_SHARED_SCRIPTS" not in content:
        return content
    assignment = ("OMH_SHARED_SCRIPTS = Path(" + json.dumps(str(support)) + ")").encode()
    # A string replacement would treat \U in C:\Users as a unicode escape.
    updated, count = SHARED_ASSIGNMENT.subn(lambda _match: assignment, content)
    if count != 1:
        rt.fail("Helper shared-script binding must be a single assignment", "OMH_CONTENT_INVALID")
    return updated


def projected(source, skills, prepared, instructions):
    root = skills.parent
    value = manifest(source)
    output, slots, names = {}, set(), set()
    content = data(source / relative(INSTRUCTIONS_SOURCE))
    if content is None:
        rt.fail(f"Missing instructions source: {INSTRUCTIONS_SOURCE}", "OMH_CONTENT_INVALID")
    output[instructions] = content
    slots.add(instructions)
    for package in value["packages"]:
        name = package["name"]
        if not re.fullmatch(r"[A-Za-z0-9_-]+", name) or package["path"] != f"plugins/{name}":
            rt.fail("Invalid package path", "OMH_CONTENT_INVALID")
        package_root = source / relative(package["path"])
        for skill in sorted((package_root / "skills").iterdir()):
            rt.safe_path(skill)
            if not skill.is_dir():
                continue
            if not re.fullmatch(r"[A-Za-z0-9_-]+", skill.name) or skill.name.lower() in names:
                rt.fail("Duplicate or invalid skill name", "OMH_CONTENT_INVALID")
            names.add(skill.name.lower())
            if not (skill / "SKILL.md").is_file():
                rt.fail("Incomplete skill", "OMH_CONTENT_INVALID")
            slot = (skills / skill.name).relative_to(root).as_posix()
            slots.add(slot)
            support = root / ".omh-support" / name
            for suffix, content in tree(skill).items():
                if "__pycache__" in Path(suffix).parts or suffix.endswith(".pyc"):
                    continue
                if suffix.endswith(".py"):
                    content = bind_shared_scripts(content, support)
                output[f"{slot}/{suffix}"] = content
        for suffix, content in tree(package_root / "scripts").items():
            if "__pycache__" not in Path(suffix).parts and not suffix.endswith(".pyc"):
                output[f".omh-support/{name}/{suffix}"] = content
    slots.add(".omh-runtime")
    if any(name.startswith(".omh-support/") for name in output):
        slots.add(".omh-support")
    for spec in value["runtimeGroups"]:
        for name, content in rt.binding_files(spec, prepared.get(spec["id"]), source).items():
            output[f".omh-runtime/{name}"] = content
    return output, sorted(slots)


def plan(source, home, skills, operation, prepared, harness, instructions):
    root = skills.parent
    old = receipt(root, home)
    if old is None and operation != "uninstall":
        # A native plugin configuration is evidence of an existing installation.
        # An inert cache or marketplace entry alone is not an installation owner.
        config = data(root / "config.toml")
        coordinates = {"oh-my-harness"}
        if config and any(name.encode() in config for name in coordinates):
            native = tomllib.loads(config.decode("utf-8"))
            if any(key.rsplit("@", 1)[-1] in coordinates for key in native.get("plugins", {})):
                rt.fail(
                    "Existing native OMH configuration needs explicit owner handoff",
                    "HARNESS_OWNER_CONFLICT",
                )
    if operation != "uninstall":
        for shadow in SHADOWS.get(harness, ()):
            if rt.safe_path(root / shadow).exists():
                rt.fail(
                    f"Shadowing file conflicts with managed instructions: {shadow}",
                    "HARNESS_CONFLICT",
                )
    if journal_path(home, root).exists():
        rt.fail("Recovery required", "HARNESS_RECOVERY_REQUIRED")
    desired, slots = (
        ({}, []) if operation == "uninstall" else projected(source, skills, prepared, instructions)
    )
    old_files = old["files"] if old else {}
    changes = []
    for name in sorted(set(old_files) | set(desired)):
        current = data(root / relative(name))
        new = desired.get(name)
        if current is not None:
            if name not in old_files:
                rt.fail(f"Unowned target file exists: {name}", "HARNESS_CONFLICT")
            if sha(current) != old_files[name] and current != new:
                rt.fail(f"User-modified target file: {name}", "HARNESS_CONFLICT")
        if current != new:
            changes.append(dict(path=name, before=b64(current), after=b64(new)))
    new_receipt = (
        None
        if operation == "uninstall"
        else rt.encode(
            dict(
                schemaVersion=1,
                owner="omh",
                manager=str(home),
                target=str(root),
                sourceIdentity=rt.digest({p: sha(v) for p, v in desired.items()}),
                slots=slots,
                files={p: sha(v) for p, v in desired.items()},
            )
        )
    )
    if data(root / OWNER) != new_receipt:
        changes.append(dict(path=OWNER, before=b64(data(root / OWNER)), after=b64(new_receipt)))
    return changes
