"""Explicit, additive Windows user PATH setup (never machine or process PATH)."""

import ctypes
import ntpath

from .provider import rt


ENVIRONMENT_KEY = "Environment"


def path_value(raw, kind, directory, registry):
    if kind not in (registry.REG_SZ, registry.REG_EXPAND_SZ) or not isinstance(raw, str):
        rt.fail("User PATH is not a string registry value", "OMH_ENVIRONMENT_INVALID")
    wanted = str(directory)
    drive, tail = ntpath.splitdrive(wanted)
    if not (len(drive) == 2 and drive[1] == ":" and tail.startswith(("\\", "/"))):
        rt.fail("User PATH requires a local drive-qualified directory", "OMH_PATH_INVALID")
    if any(char in wanted for char in ';%"'):
        rt.fail("Launcher directory cannot be represented in user PATH", "OMH_PATH_INVALID")
    for entry in raw.split(";"):
        if kind == registry.REG_EXPAND_SZ:
            entry = registry.ExpandEnvironmentStrings(entry)
        entry = entry.strip('"')
        if ntpath.isabs(entry) and ntpath.normcase(ntpath.normpath(entry)) == ntpath.normcase(ntpath.normpath(wanted)):
            return raw
    updated = raw + (";" if raw else "") + wanted
    if len(updated.encode("utf-16-le")) >= 65534:
        rt.fail("User PATH exceeds the Windows environment limit", "OMH_PATH_INVALID")
    return updated


def read_path(key, registry):
    try:
        return registry.QueryValueEx(key, "Path")
    except FileNotFoundError:
        return "", registry.REG_SZ


def preflight(directory):
    import winreg

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, ENVIRONMENT_KEY, 0, winreg.KEY_QUERY_VALUE) as key:
        raw, kind = read_path(key, winreg)
        if path_value(raw, kind, directory, winreg) == raw:
            return "user"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, ENVIRONMENT_KEY, 0, winreg.KEY_SET_VALUE):
        pass
    return "user"


def notify():
    # Explorer can reload its environment; running terminals retain their own PATH.
    result = ctypes.c_size_t()
    send = ctypes.windll.user32.SendMessageTimeoutW
    send.argtypes = (ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_wchar_p,
                     ctypes.c_uint, ctypes.c_uint, ctypes.POINTER(ctypes.c_size_t))
    send.restype = ctypes.c_ssize_t
    return bool(send(
        0xFFFF, 0x001A, 0, "Environment", 0x0002, 1000,
        ctypes.byref(result),
    ))


def configure(directory):
    import winreg

    # Read again after installation. Never replace unrelated entries with a stale snapshot.
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, ENVIRONMENT_KEY, 0, winreg.KEY_QUERY_VALUE) as key:
        raw, kind = read_path(key, winreg)
        if path_value(raw, kind, directory, winreg) == raw:
            return "unchanged", None
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, ENVIRONMENT_KEY, 0,
                        winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as key:
        raw, kind = read_path(key, winreg)
        updated = path_value(raw, kind, directory, winreg)
        if updated == raw:
            return "unchanged", None
        winreg.SetValueEx(key, "Path", 0, kind, updated)
    try:
        notified = notify()
    except OSError:
        notified = False
    return "appended", notified
