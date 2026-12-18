"""Run bounded interpreter probes and setup commands in an isolated process tree."""

from __future__ import annotations

import os
import signal
import subprocess
from pathlib import Path


class RuntimeFailure(Exception):
    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


def fail(message, code="HARNESS_RUNTIME_INVALID"):
    raise RuntimeFailure(code, message)


def absolute(raw):
    p = Path(raw)
    if not p.is_absolute() or ".." in p.parts or any(ord(c) < 32 for c in str(p)):
        fail("An absolute, control-free path is required", "HARNESS_RUNTIME_SPEC")
    return p


def process_environment():
    env = {
        k: v
        for k, v in os.environ.items()
        if k
        not in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV", "PIP_TARGET", "PIP_PREFIX", "PIP_USER")
    }
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    # pip --isolated still reads explicit/global/site configuration. Disabling
    # all config prevents an inherited target/prefix from escaping this venv.
    env["PIP_CONFIG_FILE"] = os.devnull
    return env


class WindowsJob:
    """A kill-on-close job also covers children of venv/pip on Windows."""

    def __init__(self, process):
        self.handle = None
        if os.name != "nt":
            return
        import ctypes
        from ctypes import wintypes

        class Basic(ctypes.Structure):
            _fields_ = [
                ("processTime", ctypes.c_int64),
                ("jobTime", ctypes.c_int64),
                ("flags", wintypes.DWORD),
                ("minimum", ctypes.c_size_t),
                ("maximum", ctypes.c_size_t),
                ("active", wintypes.DWORD),
                ("affinity", ctypes.c_size_t),
                ("priority", wintypes.DWORD),
                ("scheduling", wintypes.DWORD),
            ]

        class IO(ctypes.Structure):
            _fields_ = [
                (name, ctypes.c_uint64)
                for name in (
                    "readOps",
                    "writeOps",
                    "otherOps",
                    "readBytes",
                    "writeBytes",
                    "otherBytes",
                )
            ]

        class Extended(ctypes.Structure):
            _fields_ = [
                ("basic", Basic),
                ("io", IO),
                ("processMemory", ctypes.c_size_t),
                ("jobMemory", ctypes.c_size_t),
                ("peakProcess", ctypes.c_size_t),
                ("peakJob", ctypes.c_size_t),
            ]

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateJobObjectW.restype = wintypes.HANDLE
        kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        kernel.SetInformationJobObject.argtypes = [
            wintypes.HANDLE,
            ctypes.c_int,
            ctypes.c_void_p,
            wintypes.DWORD,
        ]
        kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = kernel.CreateJobObjectW(None, None)
        info = Extended()
        info.basic.flags = 0x2000
        if (
            not handle
            or not kernel.SetInformationJobObject(
                handle, 9, ctypes.byref(info), ctypes.sizeof(info)
            )
            or not kernel.AssignProcessToJobObject(handle, wintypes.HANDLE(int(process._handle)))
        ):
            if handle:
                kernel.CloseHandle(handle)
            process.kill()
            process.wait()
            fail("Cannot isolate the runtime process job")
        self.kernel, self.handle = kernel, handle

    def close(self):
        if self.handle:
            self.kernel.CloseHandle(self.handle)
            self.handle = None


def process_tail(raw, limit=2000):
    text = (raw or b"").decode("utf-8", "replace").strip()
    if len(text) <= limit:
        return text
    return text[-limit:]


def run_process(python, args, timeout=30, failure_code="HARNESS_RUNTIME_INVALID"):
    python = absolute(python)
    if not python.is_file():
        fail("Explicit Python is missing", "HARNESS_PYTHON_REQUIRED")
    try:
        process = subprocess.Popen(
            [str(python), *map(str, args)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=process_environment(),
            start_new_session=(os.name != "nt"),
        )
    except OSError:
        fail("Cannot execute explicit Python", "HARNESS_PYTHON_REQUIRED")
    job = WindowsJob(process)
    try:
        try:
            output, err = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired as expired:
            if os.name != "nt":
                os.killpg(process.pid, signal.SIGKILL)
            else:
                process.kill()
            job.close()
            process.wait()
            chunks = []
            if expired.stderr and expired.stderr.strip():
                chunks.append(b"stderr:\n" + expired.stderr)
            if expired.stdout and expired.stdout.strip():
                chunks.append(b"stdout:\n" + expired.stdout)
            detail = process_tail(b"\n".join(chunks))
            fail(
                "Runtime process timed out" + (f": {detail}" if detail else ""),
                "HARNESS_RUNTIME_TIMEOUT",
            )
        if process.returncode:
            # venv writes ensurepip failures to stdout; pip uses stderr. Keep both.
            chunks = []
            if err and err.strip():
                chunks.append(b"stderr:\n" + err)
            if output and output.strip():
                chunks.append(b"stdout:\n" + output)
            detail = process_tail(b"\n".join(chunks))
            fail("Runtime process failed" + (f": {detail}" if detail else ""), failure_code)
        if len(output) > 65536:
            fail("Runtime process output exceeds the protocol limit")
        return output
    finally:
        job.close()
