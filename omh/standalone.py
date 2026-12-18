"""Bounded directory projection with per-target ownership and durable recovery."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

from . import harness as harness_roots
from . import parameters, update
from .launcher import remove_shim, shim_owned, shim_preflight, write_shim
from .projection import plan, prepare_runtimes
from .provider import SOURCE, rt
from .targets import (
    clean,
    default_target_hint,
    overview,
    print_overview,
    remember_target,
    target_state,
)
from .transactions import LOCK, data, receipt, recover, transact

# ADR 0005: the harness global-instructions file is projected beside the skills
# root as an owned managed file. Shadowing files conflict with it. Grok Build
# scans several rule filenames in one directory; the non-case-variant siblings
# shadow our AGENTS.md (case variants are skipped for case-insensitive systems).
HARNESS_ROOTS = {
    "codex": ".codex",
    "claude-code": ".claude",
    "grok": ".grok",
    "copilot": ".copilot",
}
INSTRUCTIONS = {
    "codex": "AGENTS.md",
    "claude-code": "CLAUDE.md",
    "grok": "AGENTS.md",
    "copilot": "copilot-instructions.md",
}


def error_line(code, message):
    # Errors belong on stderr so piped stdout stays a parseable result stream.
    print(json.dumps(dict(error=dict(code=code, message=message))), file=sys.stderr)


EXIT_CODES = """exit codes: 0 success (status: every target clean), 1 runtime error or a
target needing attention, 2 command-line usage error"""


def shared_flags(sub):
    # Placement bridge (ADR 0008): --source/--home parse before or after the
    # command. SUPPRESS keeps a subparser default from clobbering a value the
    # main parser already parsed.
    sub.add_argument(
        "--source",
        type=Path,
        default=argparse.SUPPRESS,
        help="content source checkout (default: the installing checkout; absolute)",
    )
    sub.add_argument(
        "--home",
        type=Path,
        default=argparse.SUPPRESS,
        help="manager state directory (default ~/.oh-my-harness; absolute)",
    )


def harness_flag(sub):
    sub.add_argument(
        "target",
        nargs="?",
        metavar="HARNESS",
        type=parameters.harness_name,
        choices=tuple(HARNESS_ROOTS),
        help=parameters.positional_help(sub),
    )
    sub.add_argument(
        "--harness",
        type=parameters.harness_name,
        choices=tuple(HARNESS_ROOTS),
        help="harness target (status: filter overview; other commands default to codex)",
    )


def skills_flag(sub):
    sub.add_argument(
        "--skills-root",
        type=Path,
        help="skills directory to manage (default <harness root>/skills; absolute; with status: single-target view)",
    )


def runtime_flags(sub):
    sub.add_argument(
        "--deployment-root",
        type=Path,
        help="runtime deployment directory (default ~/.oh-my-harness/runtimes; absolute)",
    )
    sub.add_argument(
        "--python",
        type=Path,
        help="absolute bootstrap interpreter (default $OMH_PYTHON, else the current interpreter)",
    )
    sub.add_argument(
        "--external-venv",
        type=Path,
        help="absolute venv root reused for runtimes (verified, never modified)",
    )
    sub.add_argument(
        "--offline",
        action="store_true",
        help="prepare runtimes from cached wheels only; no network",
    )


def json_flag(sub):
    sub.add_argument(
        "--json",
        action="store_true",
        help="machine-readable JSON output (default is a human summary)",
    )


def shim_flag(sub):
    sub.add_argument(
        "--bin-dir",
        type=Path,
        help="POSIX launcher shim directory (default ~/.local/bin; absolute)",
    )


def operation_flag(sub):
    sub.add_argument(
        "--operation",
        choices=["install", "refresh", "uninstall"],
        default="install",
        help="operation to preview (default install)",
    )


def build_parser():
    # ADR 0008: each command owns its flags; irrelevant ones are usage errors.
    parser = argparse.ArgumentParser(
        prog="omh",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Install and manage OMH skills for codex, claude-code, grok and copilot.",
        epilog=EXIT_CODES,
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=SOURCE,
        help="content source checkout (default: the installing checkout; absolute)",
    )
    parser.add_argument(
        "--home",
        type=Path,
        default=Path.home() / ".oh-my-harness",
        help="manager state directory (default ~/.oh-my-harness; absolute)",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    def command(name, description, *groups):
        sub = commands.add_parser(
            name,
            description=description,
            help=description,
            formatter_class=parameters.formatter(name),
        )
        for group in groups:
            group(sub)

    command(
        "prepare",
        "prepare Python runtimes without installing skills",
        shared_flags,
        runtime_flags,
        json_flag,
    )
    command(
        "install",
        "project skills and instructions into the harness target",
        shared_flags,
        harness_flag,
        skills_flag,
        runtime_flags,
        shim_flag,
        json_flag,
    )
    command(
        "refresh",
        "re-project an installed target from this checkout; restores missing files",
        shared_flags,
        harness_flag,
        skills_flag,
        runtime_flags,
        shim_flag,
        json_flag,
    )
    command(
        "update",
        "update the managed clone and refresh targets (ADR 0009)",
        shared_flags,
        update.add_flags,
    )
    command(
        "uninstall",
        "remove one harness target; requires " + parameters.target_list(),
        shared_flags,
        harness_flag,
        skills_flag,
        json_flag,
    )
    parameters.add_self(commands, shared_flags, json_flag)
    command(
        "status",
        "show every installed target and its health",
        shared_flags,
        harness_flag,
        skills_flag,
        json_flag,
    )
    command(
        "plan",
        "preview file changes without writing (see --operation)",
        shared_flags,
        harness_flag,
        skills_flag,
        operation_flag,
        json_flag,
    )
    command(
        "recover",
        "roll back or finish an interrupted transaction",
        shared_flags,
        harness_flag,
        skills_flag,
        json_flag,
    )
    return parser


def result_text(command, result, root, harness):
    label = f"{root} ({harness})" if harness else f"{root}"
    if command == "prepare":
        return "prepared runtimes: " + ", ".join(result["runtimes"])
    if command == "recover":
        return (
            f"recovered an interrupted transaction on {label}"
            if result["recovered"]
            else f"nothing to recover on {label}"
        )
    if command == "uninstall":
        return f"removed {result['changed']} managed files from {label}"
    text = f"applied {result['changed']} file changes to {label}"
    return text if result["changed"] else text + " (up to date)"


def update_installer(source):
    """Argv of the versioned installer in a managed checkout (ADR 0009)."""
    if os.name == "nt":
        program = shutil.which("powershell") or shutil.which("pwsh")
        if program is None:
            rt.fail(
                "Windows omh update requires powershell or pwsh to run install.ps1",
                "OMH_ENVIRONMENT_INVALID",
            )
        return [
            program,
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(source / "install.ps1"),
        ]
    return ["/bin/sh", str(source / "install.sh")]


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    chosen = parameters.bind_parser(parser, args)
    if args.command == "update" and args.mode == "dev" and args.to is not None:
        parser.error("--dev and --to cannot be combined")
    for stream, name in ((sys.stdout, "stdout"), (sys.stderr, "stderr")):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8")
        except (ValueError, OSError) as error:
            error_line("OMH_ENVIRONMENT_INVALID", f"{name} encoding: {error}")
            return 1
    try:
        home, source = rt.safe_path(args.home), rt.safe_path(args.source)
        if args.command == "self":
            return parameters.run_self(args, home, data, shim_owned, remove_shim, rt.fail)
        bin_dir = getattr(args, "bin_dir", None)
        if bin_dir is not None:
            bin_dir = rt.safe_path(bin_dir)
        harness = chosen or "codex"
        skills_root = getattr(args, "skills_root", None)
        skills = rt.safe_path(skills_root or harness_roots.default_skills(harness, HARNESS_ROOTS))
        root = skills.parent
        if home == root or home.is_relative_to(root):
            rt.fail("Manager and skill target must be separate", "OMH_PATH_INVALID")
        if args.command not in ("status", "prepare", "update"):
            default_target_hint(home, harness, skills_root, args.json)
        if args.command == "update":
            return update.run(args, source, home, update_installer, data, rt)
        if args.command == "status":
            if skills_root is None:
                items = overview(home, HARNESS_ROOTS, chosen)
                print_overview(home, items, args.json)
                return 0 if (chosen is None or items) and all(clean(item) for item in items) else 1
            item = target_state(home, root)
            item["harness"] = harness
            if item["state"] == "installed":
                print_overview(home, [item], args.json)
                return 0 if clean(item) else 1
            print_overview(home, [item], args.json)
            return 1
        if args.command == "plan":
            raw = data(home / "runtime-state.json")
            prepared = json.loads(raw) if raw else {}
            changes = plan(
                source, home, skills, args.operation, prepared, harness, INSTRUCTIONS[harness]
            )
            if args.json:
                print(json.dumps(dict(changes=[c["path"] for c in changes])))
            else:
                added = sum(change["before"] is None for change in changes)
                removed = sum(change["after"] is None for change in changes)
                print(f"{args.operation} into {root} ({harness}): {len(changes)} changes")
                print(f"  add {added} · update {len(changes) - added - removed} · remove {removed}")
            return 0
        with rt.lock((home / ".prepare.lock") if args.command == "prepare" else root / LOCK):
            if args.command == "recover":
                result = dict(recovered=recover(home, root))
            elif args.command == "uninstall":
                changes = plan(
                    source, home, skills, "uninstall", {}, harness, INSTRUCTIONS[harness]
                )
                transact(home, root, changes)
                remember_target(home, root, harness, skills, False)
                result = dict(changed=len(changes))
            else:
                if args.command != "prepare":
                    receipt(root, home)
                    shim_preflight(bin_dir)
                python = rt.absolute(
                    args.python
                    if args.python is not None
                    else os.environ.get("OMH_PYTHON", sys.executable)
                )
                deployment = rt.safe_path(args.deployment_root or home / "runtimes")
                if (
                    deployment == root
                    or deployment.is_relative_to(root)
                    or root.is_relative_to(deployment)
                ):
                    rt.fail(
                        "Runtime deployment and skill targets must be separate", "OMH_PATH_INVALID"
                    )
                prepared = prepare_runtimes(
                    source, home, python, deployment, args.external_venv, args.offline
                )
                if args.command == "prepare":
                    result = dict(runtimes=prepared)
                else:
                    changes = plan(
                        source, home, skills, args.command, prepared, harness, INSTRUCTIONS[harness]
                    )
                    transact(home, root, changes)
                    remember_target(home, root, harness, skills, True)
                    write_shim(home, bin_dir, source, python)
                    result = dict(changed=len(changes), runtimes=prepared)
        if args.json:
            print(json.dumps(result))
        else:
            print(result_text(args.command, result, root, harness))
        return 0
    except (rt.RuntimeFailure, OSError, ValueError, KeyError, TypeError) as error:
        error_line(getattr(error, "code", "OMH_INVALID"), str(error))
        return 1
