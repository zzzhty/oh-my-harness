"""Report launcher visibility and opt in to one POSIX shell startup file."""

import os
import shlex
import shutil
import stat
import sys
import tempfile
from pathlib import Path

from . import windows_path
from .provider import rt


def directory_problem(directory):
    """Check existing components before creation and again before persistence."""
    if os.pathsep in str(directory):
        return f"Launcher directory contains the PATH separator: {directory}"
    for part in (directory, *directory.parents):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if not stat.S_ISDIR(info.st_mode) or info.st_uid not in (os.geteuid(), 0):
            return f"Untrusted directory owner or type: {part}"
        # A sticky ancestor such as /tmp protects the user's private child.
        if info.st_mode & 0o022 and (part == directory or not info.st_mode & stat.S_ISVTX):
            return f"Directory is writable by group or others: {part}"
    return None


def profile(shell, directory):
    if shell is None:
        return None
    problem = directory_problem(directory)
    if problem:
        rt.fail(problem, "OMH_PATH_INVALID")
    root = Path.home()
    if shell == "zsh" and "ZDOTDIR" in os.environ:
        root = rt.safe_path(os.environ["ZDOTDIR"])
        if not root.is_dir():
            rt.fail(f"ZDOTDIR must be an existing directory: {root}", "OMH_PATH_INVALID")
    path = rt.safe_path(root) / {"bash": ".bashrc", "zsh": ".zshrc"}[shell]
    try:
        current = profile_lines(path)
        if current is not None and not entry_matches(list(owned_entries(current)), directory):
            # Test the same access mode as the writer without creating or changing anything.
            os.close(open_profile(path, os.O_RDWR))
    except OSError as exc:
        rt.fail(f"Cannot configure PATH in {path}: {exc}", "OMH_ENVIRONMENT_INVALID")
    return path


def check_profile(path, info):
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.geteuid():
        rt.fail(
            f"Expected a regular, unlinked startup file owned by this user: {path}",
            "HARNESS_CONFLICT",
        )


MARKER = b"# oh-my-harness"


def export_block(directory):
    home = Path.home()
    if home.is_absolute() and directory.is_relative_to(home):
        suffix = directory.relative_to(home)
        quoted = '"$HOME"' if suffix == Path(".") else '"$HOME"/' + shlex.quote(str(suffix))
    else:
        quoted = shlex.quote(str(directory))
    return (
        MARKER,
        b'case ":${PATH-}:" in',
        f"    *:{quoted}:*) ;;".encode("utf-8"),
        f'    *) export PATH={quoted}${{PATH:+":$PATH"}} ;;'.encode("utf-8"),
        b"esac",
    )


def managed_directory(quoted):
    if quoted == b'"$HOME"':
        return Path.home()
    prefix = b'"$HOME"/'
    relative = quoted.startswith(prefix)
    try:
        (word,) = shlex.split(quoted.removeprefix(prefix).decode("utf-8"))
    except ValueError:
        return None
    if relative:
        return Path.home() / word
    if os.path.isabs(word):
        return Path(word)
    return None


def open_profile(path, flags):
    flags |= os.O_NOFOLLOW | os.O_NONBLOCK
    return os.open(rt.safe_path(path), flags, 0o600)


def profile_lines(path):
    try:
        check_profile(path, path.lstat())
        with os.fdopen(open_profile(path, os.O_RDONLY), "rb") as stream:
            check_profile(path, os.fstat(stream.fileno()))
            return stream.readlines()
    except FileNotFoundError:
        return None


def owned_entries(lines):
    # Only recognize exact generated entries, not arbitrary code with our comment.
    clean = [line.rstrip(b"\r\n") for line in lines]
    for i, line in enumerate(clean):
        if line == MARKER and i + 5 <= len(clean):
            pattern = clean[i + 2]
            if not (pattern.startswith(b"    *:") and pattern.endswith(b":*) ;;")):
                continue
            directory = managed_directory(pattern[len(b"    *:"):-len(b":*) ;;")])
            if directory is None:
                continue
            if export_block(directory) == tuple(clean[i:i + 5]):
                yield i, i + 5, directory


def entry_matches(owned, directory):
    return len(owned) == 1 and owned[0][2] == directory


def update_profile(path, directory):
    import fcntl

    wanted = export_block(directory)
    current = profile_lines(path)
    if current is not None and entry_matches(list(owned_entries(current)), directory):
        return "unchanged"
    flags = os.O_RDWR | os.O_CREAT | os.O_APPEND
    with os.fdopen(open_profile(path, flags), "a+b") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        original = os.fstat(stream.fileno())
        check_profile(path, original)
        stream.seek(0)
        lines = stream.readlines()
        owned = list(owned_entries(lines))
        if not owned:
            prefix = b"\n" if lines and not lines[-1].endswith(b"\n") else b""
            stream.write(prefix + b"\n".join(wanted) + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
            return "appended"
        if entry_matches(owned, directory):
            return "unchanged"
        # Collapse earlier entries at the last managed position. Preserve other bytes.
        for start, end, _ in owned[:-1]:
            lines[start:end] = [b""] * (end - start)
        start, end, _ = owned[-1]
        newline = b"\r\n" if lines[end - 1].endswith(b"\r\n") else b"\n"
        lines[start:end] = [newline.join(wanted) + newline]
        fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=".omh-path-")
        try:
            with os.fdopen(fd, "wb") as new:
                new.writelines(lines)
                new.flush()
                if os.fstat(fd).st_gid != original.st_gid:
                    os.fchown(fd, -1, original.st_gid)
                os.fchmod(fd, stat.S_IMODE(original.st_mode))
                os.fsync(fd)
            current = path.lstat()
            if (
                not os.path.samestat(original, current)
                or original.st_ctime_ns != current.st_ctime_ns
            ):
                rt.fail(f"Startup file changed during PATH setup: {path}", "HARNESS_CONFLICT")
            os.replace(temporary, path)
        finally:
            Path(temporary).unlink(missing_ok=True)
    return "updated"


def visibility(launcher):
    if os.name == "nt":
        # Windows Python 3.11 which() searches the current directory first.
        # onPath describes PATH, not CMD cwd lookup or PowerShell aliases.
        extensions = os.environ.get("PATHEXT", ".COM;.EXE;.BAT;.CMD").split(";")
        candidates = (
            Path(entry.strip('"')).absolute() / ("omh" + extension)
            for entry in os.environ.get("PATH", "").split(os.pathsep) if entry
            for extension in extensions if extension
        )
        resolved = next((str(path) for path in candidates if path.is_file()), None)
    else:
        resolved = shutil.which(launcher.name)
    try:
        visible = bool(resolved and os.path.samefile(resolved, launcher))
    except OSError:
        visible = False
    result = dict(path=str(launcher), onPath=visible)
    if resolved and not visible:
        result["shadowedBy"] = resolved
    return result


def configure(launcher, startup, as_json):
    result = visibility(launcher)
    visible = result["onPath"]
    resolved = result.get("shadowedBy")
    hint = not visible and not as_json and os.environ.get("_OMH_DEFER_PATH_HINT") != "1"
    if not (startup or hint):
        return result
    if os.name == "nt":
        if startup:
            try:
                action, notified = windows_path.configure(launcher.parent)
            except OSError as exc:
                rt.fail(f"Target installed, failed to configure user PATH: {exc}",
                        "OMH_ENVIRONMENT_INVALID")
            result.update(pathScope="user", appended=action == "appended",
                          pathAction=action, environmentNotified=notified)
            if not as_json:
                print(f"User PATH entry {action}. Open a new terminal to apply it.", file=sys.stderr)
                if notified is False:
                    print("Environment notification failed; sign out and back in if needed.", file=sys.stderr)
        if hint:
            if resolved:
                print(f"PATH selects {resolved} instead of {launcher}. Check PATH order.", file=sys.stderr)
            else:
                print(f"PATH does not select {launcher}.", file=sys.stderr)
            if not startup:
                print(f"To persist, use --add-to-path user for {launcher.parent}.", file=sys.stderr)
        return result
    problem = directory_problem(launcher.parent)
    if startup:
        if problem:
            rt.fail(problem, "OMH_PATH_INVALID")
        try:
            action = update_profile(startup, launcher.parent)
        except OSError as exc:
            rt.fail(
                f"Target installed, failed to configure PATH in {startup}: {exc}",
                "OMH_ENVIRONMENT_INVALID",
            )
        result.update(startupFile=str(startup), appended=action == "appended", pathAction=action)
        if not as_json:
            print(
                f"PATH entry {action} in {startup}. Open a new shell to apply it.", file=sys.stderr
            )
    if hint:
        if resolved:
            print(
                f"PATH selects {resolved} instead of {launcher}. "
                "Check PATH order. Existing entries are not reordered.",
                file=sys.stderr,
            )
        else:
            print(f"PATH does not select {launcher}.", file=sys.stderr)
        if problem:
            print(f"{problem}. Choose a trusted --bin-dir.", file=sys.stderr)
        else:
            quoted = shlex.quote(str(launcher.parent))
            print(f'For this shell: export PATH={quoted}${{PATH:+":$PATH"}}', file=sys.stderr)
            if not startup:
                print("To persist, use --add-to-path bash or --add-to-path zsh.", file=sys.stderr)
    return result
