"""Resolve accepted harness IDs and manage the omh command itself.

HARNESS_ROOTS keys are the OMH IDs used in the target index and CLI output.
ALTERNATIVE_IDS supplies the additional inputs for both parsing and help.
"""

import argparse
import json
from pathlib import Path

# Input spellings only. Each value is a HARNESS_ROOTS key.
ALTERNATIVE_IDS = {
    "pi-agent": "pi",
    "claude-code": "claude",
    "copilot-cli": "copilot",
    "vscode": "copilot",
    "copilot-desktop": "copilot",
}


def resolve_harness_id(value):
    """Resolve an input to its OMH ID before validating the available targets."""
    return ALTERNATIVE_IDS.get(value, value)


def normalize_target_index(targets):
    """Resolve accepted IDs in memory without writing the target index."""
    if not isinstance(targets, dict):
        return targets
    for entry in targets.values():
        if isinstance(entry, dict) and isinstance(entry.get("harness"), str):
            entry["harness"] = resolve_harness_id(entry["harness"])
    return targets


def target_list():
    from .standalone import HARNESS_ROOTS

    names = [*HARNESS_ROOTS, *ALTERNATIVE_IDS]
    return ", ".join(names[:-1]) + ", or " + names[-1]


def required_target():
    return f"uninstall requires a target: {target_list()}"


def positional_help():
    alternatives = {}
    for value, omh_id in ALTERNATIVE_IDS.items():
        alternatives.setdefault(omh_id, []).append(value)
    groups = [f"{', '.join(values)} for {omh_id}" for omh_id, values in alternatives.items()]
    return "OMH ID. Also accepted: " + "; ".join(groups)


class _RequiredTargetHelp(argparse.HelpFormatter):
    """Show uninstall's positional as HARNESS, not the optional [HARNESS] form."""

    def _format_args(self, action, default_metavar):
        if action.nargs == "?" and not action.option_strings and action.dest == "target":
            return "%s" % self._metavar_formatter(action, default_metavar)(1)
        return super()._format_args(action, default_metavar)


def formatter(name):
    """Uninstall usage lists HARNESS as required. Other commands stay default."""
    if name == "uninstall":
        return _RequiredTargetHelp
    return argparse.HelpFormatter


def bind_parser(parser, args):
    """Apply one positional name and --harness. Uninstall must name a target."""
    positional = getattr(args, "target", None)
    flagged = getattr(args, "harness", None)
    if positional and flagged and positional != flagged:
        parser.error(f"{positional} does not match --harness {flagged}")
    chosen = positional or flagged
    if (
        args.command == "uninstall"
        and chosen is None
        and getattr(args, "skills_root", None) is None
    ):
        parser.error(required_target())
    return chosen


def add_self(commands, shared_flags, json_flag):
    """Register `omh self`, the namespace for the omh command itself."""
    parent = commands.add_parser(
        "self", help="manage the omh command", description="Manage the omh command itself."
    )
    nested = parent.add_subparsers(dest="self_command", required=True)
    leaf = nested.add_parser(
        "uninstall",
        help="remove the omh command",
        description="Remove the owned omh command. Harness targets and runtimes stay.",
    )
    shared_flags(leaf)
    json_flag(leaf)


def run_self(args, home, read, owned, remove, fail):
    """Remove the owned launcher recorded for this home. Leave every harness in place."""
    raw = read(home / "shim.json")
    removed = False
    if raw is not None:
        path = Path(json.loads(raw)["path"])
        content = read(path)
        if content is not None and not owned(content):
            fail(f"Unowned omh command exists: {path}", "HARNESS_CONFLICT")
        removed = owned(content)
        remove(home)
    text = "removed the omh command" if removed else "no omh command to remove"
    print(json.dumps({"removed": removed}) if args.json else text)
    return 0
