"""Identify implicit text encodings in Python and PowerShell source."""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass

SUBPROCESS_ATTRS = frozenset(
    {
        "run",
        "check_output",
        "check_call",
        "Popen",
        "call",
        "getoutput",
        "getstatusoutput",
    }
)
DISTINCT_SUBPROCESS_NAMES = frozenset(
    {
        "check_output",
        "check_call",
        "Popen",
        "getoutput",
        "getstatusoutput",
    }
)
GET_CONTENT = re.compile(r"(?i)(?<![-\w])Get-Content\b")
PS_ENCODING = re.compile(r"(?i)(?<![-\w])-Encoding\b")


@dataclass(frozen=True)
class Site:
    line: int
    kind: str


def _keyword(call: ast.Call, name: str) -> ast.expr | None:
    for keyword in call.keywords:
        if keyword.arg == name:
            return keyword.value
    return None


def _encoding_provided(call: ast.Call, positional_index: int) -> bool:
    if _keyword(call, "encoding") is not None:
        return True
    return len(call.args) > positional_index


def _text_open_mode_index(func: ast.expr) -> int | None:
    """Positional index of the mode argument, or None when the call is not text open."""
    if isinstance(func, ast.Name) and func.id == "open":
        return 1
    if not isinstance(func, ast.Attribute):
        return None
    if func.attr == "fdopen":
        return 1
    if func.attr != "open":
        return None
    receiver = func.value.id if isinstance(func.value, ast.Name) else None
    if receiver == "os":
        return None
    if receiver in {"io", "builtins"}:
        return 1
    return 0


def _mode_is_binary(node: ast.expr | None) -> bool:
    return isinstance(node, ast.Constant) and isinstance(node.value, str) and "b" in node.value


def _is_subprocess_text(func: ast.expr, call: ast.Call) -> bool:
    if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
        is_subprocess = func.value.id == "subprocess" and func.attr in SUBPROCESS_ATTRS
    elif isinstance(func, ast.Name):
        is_subprocess = func.id in DISTINCT_SUBPROCESS_NAMES
    else:
        is_subprocess = False
    if not is_subprocess:
        return False
    requested = False
    for name in ("text", "universal_newlines"):
        node = _keyword(call, name)
        if node is None:
            continue
        if isinstance(node, ast.Constant) and node.value is False:
            continue
        requested = True
    return requested and _keyword(call, "encoding") is None


def python_text_sites(source: str) -> list[Site]:
    tree = ast.parse(source)
    sites: list[Site] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Attribute) and func.attr in {"read_text", "write_text"}:
            index = 0 if func.attr == "read_text" else 1
            if not _encoding_provided(node, index):
                sites.append(Site(node.lineno, func.attr))
            continue
        mode_index = _text_open_mode_index(func)
        if mode_index is not None:
            mode = _keyword(node, "mode")
            if mode is None and len(node.args) > mode_index:
                mode = node.args[mode_index]
            encoding_index = 3 if mode_index == 1 else 2
            if not _mode_is_binary(mode) and not _encoding_provided(node, encoding_index):
                sites.append(Site(node.lineno, "open"))
            continue
        if _is_subprocess_text(func, node):
            sites.append(Site(node.lineno, "subprocess"))
    return sites


def powershell_text_sites(source: str) -> list[Site]:
    logical: list[tuple[int, str]] = []
    buffer: list[str] = []
    start = 1
    for number, line in enumerate(source.splitlines(), 1):
        if not buffer:
            start = number
        buffer.append(line)
        if line.rstrip().endswith("`"):
            continue
        logical.append((start, "\n".join(buffer)))
        buffer = []
    if buffer:
        logical.append((start, "\n".join(buffer)))
    sites: list[Site] = []
    for number, chunk in logical:
        code = re.sub(r"(?m)#.*$", "", chunk)
        if GET_CONTENT.search(code) and not PS_ENCODING.search(code):
            sites.append(Site(number, "get-content"))
    return sites


def has_utf8_reconfigure(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = (
            func.id
            if isinstance(func, ast.Name)
            else func.attr
            if isinstance(func, ast.Attribute)
            else None
        )
        if name != "reconfigure":
            continue
        encoding = _keyword(node, "encoding")
        if isinstance(encoding, ast.Constant) and isinstance(encoding.value, str):
            if encoding.value.lower().replace("-", "") in {"utf8", "utf8sig"}:
                return True
    return False
