"""Public harness names and the omh command's own lifecycle.

Persisted ids are the keys of omh.standalone.HARNESS_ROOTS. ALIASES maps an
input spelling to one of those ids before argparse checks choices. Help text
and the uninstall requirement are built from that map, so a new alias does not
need a second handwritten list.
`omh self uninstall` removes the shell launcher recorded in shim.json.
`omh uninstall` does not.
"""

import argparse
import json
from pathlib import Path

# Input spellings only. Each value is a HARNESS_ROOTS key.
ALIASES = {
    "claude": "claude-code",
    "copilot-cli": "copilot",
    "vscode": "copilot",
    "copilot-desktop": "copilot",
}


def harness_name(value):
    """Map an input alias to its persisted id before choices rejects it."""
    return ALIASES.get(value, value)


def canonical_index(targets):
    """Resolve alias harness ids on an in-memory target index. Does not write."""
    if not isinstance(targets, dict):
        return targets
    for entry in targets.values():
        if isinstance(entry, dict) and isinstance(entry.get("harness"), str):
            entry["harness"] = harness_name(entry["harness"])
    return targets


def _canonical_ids():
    from .standalone import HARNESS_ROOTS

    return tuple(HARNESS_ROOTS)


def _aliases_for(canonical):
    return [alias for alias, target in ALIASES.items() if target == canonical]


def _and(items):
    if len(items) < 2:
        return items[0] if items else ""
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return ", ".join(items[:-1]) + ", and " + items[-1]


def alias_clause():
    """One clause per persisted id that has aliases, in HARNESS_ROOTS order."""
    parts = []
    for canonical in _canonical_ids():
        aliases = _aliases_for(canonical)
        if not aliases:
            continue
        verb = "means" if len(aliases) == 1 else "mean"
        parts.append(f"{_and(aliases)} {verb} {canonical}")
    return "; ".join(parts)


def accepted_names():
    """Persisted ids, then each id's aliases, in HARNESS_ROOTS order."""
    names = list(_canonical_ids())
    extra = []
    for canonical in names:
        extra.extend(_aliases_for(canonical))
    return names + extra


def target_list():
    names = accepted_names()
    if len(names) < 2:
        return names[0] if names else ""
    return ", ".join(names[:-1]) + ", or " + names[-1]


def required_target():
    return f"uninstall requires a target: {target_list()}"


def _uninstall(parser):
    return str(getattr(parser, "prog", "")).rsplit(maxsplit=1)[-1] == "uninstall"


def positional_help(parser):
    """Describe aliases from ALIASES. Uninstall help states that a target is required."""
    text = "positional harness"
    clause = alias_clause()
    if clause:
        text = f"{text}; {clause}"
    if _uninstall(parser):
        return f"{text}; {required_target()}"
    return text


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
