"""Select and persist the update mode for a managed OMH checkout."""

import os
import subprocess

from . import install_options


MODE_FILE = "update-mode"


def add_flags(parser):
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--dev",
        dest="mode",
        action="store_const",
        const="dev",
        help="follow main and remember development mode after success",
    )
    modes.add_argument(
        "--stable",
        dest="mode",
        action="store_const",
        const="stable",
        help="follow releases and remember stable mode after success",
    )
    parser.add_argument(
        "--to", metavar="TAG", help="install a verified release tag for this invocation"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="overwrite conflicting or drifted managed paths during target refresh",
    )


def is_managed(source, home):
    return (source / ".git").is_dir() and os.path.normcase(
        os.path.realpath(source)
    ) == os.path.normcase(os.path.realpath(home / "repo"))


def read_mode(home, read):
    raw = read(home / MODE_FILE)
    if raw is None:
        return "stable"
    modes = {b"dev\n": "dev", b"stable\n": "stable"}
    if raw not in modes:
        raise ValueError(f"invalid OMH update mode in {home / MODE_FILE}")
    return modes[raw]


def status(home, read):
    repo = home / "repo"
    if not is_managed(repo, home):
        return None
    try:
        mode = read_mode(home, read)
    except ValueError:
        mode = "invalid"
    try:
        result = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "--verify", "HEAD"],
            capture_output=True,
            check=True,
        )
        commit = result.stdout.decode("ascii").strip()
    except (OSError, subprocess.CalledProcessError, UnicodeError):
        commit = None
    return {"mode": mode, "commit": commit}


def run(args, source, home, installer, read, runtime):
    if not is_managed(source, home):
        runtime.fail(
            f"omh update delegates to the managed checkout at {home / 'repo'} "
            f"(current source: {source}); from a developer checkout use omh refresh, "
            "or bootstrap with install.sh on POSIX or install.ps1 on Windows",
            "OMH_SOURCE_NOT_MANAGED",
        )
    with runtime.lock(home / ".update.lock"):
        state = runtime.safe_path(home / MODE_FILE)
        if state.exists() and not state.is_file():
            raise ValueError(f"OMH update mode path is not a file: {state}")
        # An explicit choice can repair an invalid mode file.
        mode = args.mode or read_mode(home, read)
        environment = dict(os.environ, OMH_HOME=str(home))
        if "OMH_PYTHON" in environment:
            runtime.absolute(environment["OMH_PYTHON"])
        else:
            python = install_options.update_python(home)
            if python:
                environment["OMH_PYTHON"] = python
        environment.pop("_OMH_UPDATE_DEV", None)
        if args.to:
            environment["OMH_VERSION"] = args.to
        elif mode == "dev":
            environment["_OMH_UPDATE_DEV"] = "1"
            environment.pop("OMH_VERSION", None)
        elif args.mode == "stable":
            environment.pop("OMH_VERSION", None)
        argv = list(installer(source))
        if args.force:
            argv.append("-Force" if os.name == "nt" else "--force")
        result = subprocess.call(argv, env=environment)
        if result == 0 and args.mode:
            runtime.atomic(state, (args.mode + "\n").encode("ascii"))
        return result
