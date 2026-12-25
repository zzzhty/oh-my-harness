"""One manager home's successful installation choices, independent of target receipts."""

import json
import os
import sys

from .provider import rt
from .transactions import data

FILE = "install-config.json"


def read(home):
    raw = data(home / FILE)
    if raw is None:
        return None
    try:
        value = json.loads(raw)
    except ValueError:
        rt.fail("Invalid installation configuration", "OMH_RECEIPT_INVALID")
    if (not isinstance(value, dict) or value.get("schemaVersion") != 1
            or set(value) != {"schemaVersion", "python", "deploymentRoot", "externalVenv", "offline"}
            or not isinstance(value["offline"], bool)):
        rt.fail("Invalid installation configuration", "OMH_RECEIPT_INVALID")
    for name in ("python", "deploymentRoot", "externalVenv"):
        if name == "externalVenv" and value[name] is None:
            continue
        if not isinstance(value[name], str):
            rt.fail("Invalid installation configuration path", "OMH_RECEIPT_INVALID")
        rt.absolute(value[name])
    return value


def legacy(home, *, explicit_runtime=False):
    """Recover existing consistent choices without inventing an offline policy."""
    config = {}
    shim = data(home / "shim.json")
    if shim:
        config["python"] = str(rt.absolute(json.loads(shim)["python"]))
    raw = data(home / "runtime-state.json")
    if raw:
        values = list(json.loads(raw).values())
        external = {v["root"] for v in values if v["external"]}
        managed = {v["deploymentRoot"] for v in values if not v["external"]}
        if len(external) > 1 or len(managed) > 1 or (external and managed):
            if explicit_runtime:
                return config
            rt.fail("Existing runtime choices disagree; choose --external-venv or --managed-venv",
                    "OMH_RECEIPT_INVALID")
        if external:
            config["externalVenv"] = external.pop()
        if managed:
            config["deploymentRoot"] = managed.pop()
    return config


def resolve(args, home):
    saved = read(home)
    if saved is None:
        saved = legacy(home, explicit_runtime=args.managed_venv or args.external_venv is not None)
    python = rt.absolute(args.python if args.python is not None else
                         os.environ.get("OMH_PYTHON", saved.get("python", sys.executable)))
    deployment = rt.safe_path(args.deployment_root or saved.get("deploymentRoot") or home / "runtimes")
    external = None if args.managed_venv else (args.external_venv or saved.get("externalVenv"))
    if external is not None:
        external = rt.absolute(external)
    offline = args.offline if args.offline is not None else saved.get("offline", False)
    return dict(schemaVersion=1, python=str(python), deploymentRoot=str(deployment),
                externalVenv=str(external) if external is not None else None, offline=offline)


def save(home, value):
    payload = rt.encode(value)
    if data(home / FILE) != payload:
        rt.atomic(home / FILE, payload)


def update_python(home):
    """Use the recorded manager interpreter for an ordinary managed update."""
    saved = read(home)
    if saved is None:
        shim = data(home / "shim.json")
        return str(rt.absolute(json.loads(shim)["python"])) if shim else None
    return saved["python"]
