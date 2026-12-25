"""Resolve targets and refresh them from the checkout that owns this file.

Installer scripts fetch and verify a pin, then run this module from that pinned
tree. Target resolution therefore uses the destination version's own code
instead of importing internals across versions.
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

from .harness import default_skills
from .parameters import resolve_harness_id

SOURCE = Path(__file__).resolve().parents[1]


def parse_args(argv=None):
    parser = argparse.ArgumentParser(prog="omh-bootstrap", allow_abbrev=False)
    parser.add_argument("--git", required=True)
    parser.add_argument("--clone", required=True)
    parser.add_argument("--home", required=True)
    parser.add_argument("--mode", choices=("bootstrap", "upgrade"), required=True)
    parser.add_argument("--harness-list", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--pinned", required=True)
    parser.add_argument("--fresh-dev", choices=("0", "1"), required=True)
    parser.add_argument("--path", default="")
    parser.add_argument("--stage-dir", default="")
    parser.add_argument("--destination", default="")
    parser.add_argument("--force", action="store_true")
    return parser.parse_args(argv)


def git(git_exe, clone, tag, *args):
    result = subprocess.run([git_exe, "-C", clone, *args], stdout=subprocess.PIPE)
    if result.returncode:
        sys.exit(f"git {args[0]} failed for source {tag}")
    return result.stdout


def require_clean_tree(git_exe, clone, tag):
    if git(git_exe, clone, tag, "status", "--porcelain", "--untracked-files=all", "--ignored"):
        sys.exit(
            f"{clone} has local changes or untracked files (including ignored files); "
            "preserve or move them outside the clone before retrying"
        )


def selected_targets(home, mode, harness_list):
    index = Path(home) / "targets.json"
    try:
        targets = json.loads(index.read_bytes()) if mode == "upgrade" and index.exists() else {}
        if not isinstance(targets, dict):
            raise ValueError("expected an object")
        selected = []
        for entry in targets.values():
            if (
                not isinstance(entry, dict)
                or not isinstance(entry.get("harness"), str)
                or not entry["harness"]
                or not isinstance(entry.get("skillsRoot"), str)
                or not entry["skillsRoot"]
                or not Path(entry["skillsRoot"]).is_absolute()
            ):
                raise ValueError("expected harness and absolute skillsRoot for every target")
            selected.append((entry["harness"], entry["skillsRoot"]))
    except (OSError, ValueError) as error:
        sys.exit(f"cannot read target index {index}: {error}")
    if not selected:
        selected = [(harness, None) for harness in harness_list.split(",") if harness]
    if not selected:
        sys.exit("no OMH targets selected")
    return selected


def resolve_targets(home, mode, selected, path, tag, development):
    if mode == "upgrade" and os.path.lexists(Path(home) / "install-config.json"):
        if not (SOURCE / "omh/install_options.py").is_file():
            sys.exit(
                "Selected source cannot preserve saved installation configuration; "
                "choose a compatible source."
            )
        from .install_options import read

        read(Path(home))
    from .standalone import HARNESS_ROOTS

    if path in ("bash", "zsh"):
        from .shell_path import profile
        from .launcher import shim_target
        from .provider import rt

        try:
            profile(path, shim_target(None).parent)
        except (rt.RuntimeFailure, OSError) as error:
            sys.exit(str(error))
    elif path == "user":
        from .provider import rt

        try:
            from .windows_path import preflight
            from .launcher import recorded_bin_dir, shim_target
        except ImportError:
            sys.exit(
                "Selected OMH source does not support -AddToPath; use a compatible release or -Dev"
            )
        try:
            preflight(shim_target(recorded_bin_dir(Path(home), None)).parent)
        except (rt.RuntimeFailure, OSError, ValueError, KeyError) as error:
            sys.exit(str(error))

    normalized = dict.fromkeys((resolve_harness_id(name), root) for name, root in selected)
    unsupported = sorted({name for name, _ in normalized if name not in HARNESS_ROOTS})
    if unsupported:
        source_label = "development commit" if development else "release"
        message = f"{source_label} {tag} does not support OMH harness(es): {', '.join(unsupported)}"
        if mode == "upgrade":
            message += (
                "; leaving the checkout and installed targets unchanged. "
                "Choose a compatible release or explicitly uninstall the unsupported "
                "targets with the current OMH CLI before retrying."
            )
        sys.exit(message)
    return [
        (name, root if root is not None else str(default_skills(name, HARNESS_ROOTS)))
        for name, root in normalized
    ]


def run(args):
    git_exe = args.git
    clone = os.path.join(args.stage_dir, "repo") if args.stage_dir else args.clone
    destination = args.destination or args.clone
    home = args.home
    mode = args.mode
    tag = args.tag
    pinned = args.pinned
    fresh_dev = args.fresh_dev == "1"
    path = args.path
    development = fresh_dev or os.environ.get("_OMH_UPDATE_DEV") == "1"
    if not development:
        tag_commit = git(git_exe, clone, tag, "rev-parse", "--verify", f"refs/tags/{tag}^{{commit}}")
        tag_commit = tag_commit.decode("ascii").strip()
        if tag_commit != pinned:
            sys.exit(
                f"fetched tag {tag} resolves to {tag_commit} but the release pins {pinned}; "
                "leaving the checkout unchanged"
            )
    selected = selected_targets(home, mode, args.harness_list)
    require_clean_tree(git_exe, clone, tag)
    commands = resolve_targets(home, mode, selected, path, tag, development)
    if mode == "upgrade":
        require_clean_tree(git_exe, clone, tag)
        checkout = ["-c", "advice.detachedHead=false"]
        if os.name == "nt":
            checkout.extend(["-c", "core.autocrlf=false"])
        git(git_exe, clone, tag, *checkout, "checkout", "--quiet", "--detach", pinned)
        require_clean_tree(git_exe, clone, tag)

    if fresh_dev:
        from .standalone import rt, update

        state = rt.safe_path(Path(home) / update.MODE_FILE)
        if state.exists():
            sys.exit(f"{state} already exists; use a fresh OMH home")

    got = git(git_exe, clone, tag, "rev-parse", "HEAD").decode("ascii").strip()
    if got != pinned:
        sys.exit(f"checkout HEAD {got} does not match the pinned {pinned}")

    if args.stage_dir:
        if os.path.lexists(destination):
            sys.exit(f"{destination} already exists; leaving it unchanged")
        os.rename(clone, destination)
        clone = destination

    verb = "install" if mode == "bootstrap" else "refresh"
    cli = [sys.executable, "-B", "-m", "omh"]
    force = ["--force"] if args.force else []

    def path_options(last):
        if not path or not last:
            return []
        return ["--add-to-path", path]

    def target_command(harness, skills_root, last):
        return cli + [
            verb,
            "--home",
            home,
            "--harness",
            harness,
            "--skills-root",
            skills_root,
            "--python",
            sys.executable,
            *force,
            *path_options(last),
        ]

    def show_dev_recovery(pending):
        if not fresh_dev:
            return

        def command_line(values):
            if os.name == "nt":
                return "& " + " ".join("'" + arg.replace("'", "''") + "'" for arg in values)
            return shlex.join(values)

        print(
            "Development install incomplete. Existing target writes were not rolled back.",
            file=sys.stderr,
        )
        print(
            "Resolve the error above, then run these commands in order. Stop if a command fails:",
            file=sys.stderr,
        )
        cd = "Set-Location -LiteralPath " if os.name == "nt" else "cd "
        print("  " + cd + command_line([clone]).removeprefix("& "), file=sys.stderr)
        recovery_verb = "install" if os.name == "nt" else verb
        for index, (harness, skills_root) in enumerate(pending):
            options = path_options(index == len(pending) - 1)
            print(
                "  "
                + command_line(
                    cli
                    + [
                        recovery_verb,
                        "--home",
                        home,
                        "--harness",
                        harness,
                        "--skills-root",
                        skills_root,
                        "--python",
                        sys.executable,
                        *force,
                    ]
                    + options
                ),
                file=sys.stderr,
            )
        print("  " + command_line(cli + ["update", "--dev", "--home", home]), file=sys.stderr)

    for position, (harness, skills_root) in enumerate(commands):
        print(f"{verb} target: {harness} at {skills_root}", file=sys.stderr)
        last = position == len(commands) - 1
        env = dict(os.environ, _OMH_DEFER_PATH_HINT="0" if last else "1")
        result = subprocess.run(target_command(harness, skills_root, last), cwd=clone, env=env)
        if result.returncode:
            show_dev_recovery(commands[position:])
            sys.exit(f"{verb} failed for {harness} at {skills_root}")
    print("Target writes completed; verifying selected targets.", file=sys.stderr)
    failed_targets = []
    for harness, skills_root in commands:
        result = subprocess.run(
            cli + ["status", "--home", home, "--harness", harness, "--skills-root", skills_root],
            cwd=clone,
        )
        if result.returncode:
            print(f"verification failed for {harness} at {skills_root}", file=sys.stderr)
            failed_targets.append((harness, skills_root))
    if failed_targets:
        show_dev_recovery(failed_targets)
        sys.exit("Target writes are not rolled back; inspect the reported target status.")
    if fresh_dev:
        from .standalone import rt, update

        state = rt.safe_path(Path(home) / update.MODE_FILE)
        rt.atomic(state, b"dev\n")
    return 0


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8")
            except (ValueError, OSError):
                pass
    return run(parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
