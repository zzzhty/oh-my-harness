"""Resolve repository scope and collect document and Git evidence without writes."""

from __future__ import annotations

import datetime as dt
import os
import re
import subprocess
from pathlib import Path
from typing import Any

from .local_tree import iter_local_files

ENTRY_FILES = (
    "README.md",
    "AGENTS.md",
    "CONTEXT.md",
    "CHANGELOG.md",
    "TODO.md",
    "todo.md",
)
DOC_DIRS = ("docs", "dev_docs", "wiki")
REPO_SKILL_ROOT_TOKEN = "@repo-skills"
DEFAULT_REPO_SKILL_ROOT_CANDIDATES = (
    ".agents/skills",
    ".codex/skills",
    ".github/skills",
    ".claude/skills",
    ".grok/skills",
)
DOC_EXTENSIONS = {".md", ".mdx", ".rst", ".txt", ".yml", ".yaml", ".json", ".toml"}
CODE_EXTENSIONS = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".go",
    ".rs",
    ".java",
    ".kt",
    ".c",
    ".cc",
    ".cpp",
    ".h",
    ".hpp",
    ".sh",
    ".ps1",
    ".sql",
}
EXCLUDED_PARTS = {
    ".git",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    "node_modules",
    "dist",
    "build",
}
LINK_PATTERN = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


class AuditFailure(RuntimeError):
    """Raised when a required audit step cannot be completed."""


def resolve_state_dir(raw: str | None = None) -> Path:
    selected = raw or os.environ.get("DOC_ALIGNMENT_STATE_DIR")
    if not selected:
        raise AuditFailure(
            "set --state-dir or DOC_ALIGNMENT_STATE_DIR to an explicit skill state directory"
        )
    return expand_path(selected)


def expand_path(raw: str | Path) -> Path:
    return Path(os.path.expandvars(str(raw))).expanduser()


def now_local() -> dt.datetime:
    return dt.datetime.now().astimezone()


def safe_slug(value: str) -> str:
    slug = "".join(char if char.isalnum() or char in "-_" else "-" for char in value.lower())
    return re.sub(r"-+", "-", slug).strip("-") or "repo"


def run_git(repo: Path, args: list[str], *, allow_failure: bool = False) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if proc.returncode != 0:
        message = (
            f"git command failed in {repo}: git {' '.join(args)}\n"
            f"exit={proc.returncode}\n"
            f"stderr={proc.stderr.strip()}"
        )
        if allow_failure:
            return ""
        raise AuditFailure(message)
    return proc.stdout.strip()


def require_git_repo(repo: Path) -> Path:
    if not repo.exists():
        raise AuditFailure(f"repo path does not exist: {repo}")
    if not repo.is_dir():
        raise AuditFailure(f"repo path is not a directory: {repo}")
    # An engine tree is identified by its harness registry: it is its own
    # repository root even when nested inside another Git repository (the
    # vendored layout) or materialized without Git at all.
    if (repo / ".agents" / "harnesses" / "registry.json").is_file():
        return repo.resolve()
    root = run_git(repo, ["rev-parse", "--show-toplevel"])
    return Path(root).resolve()


def safe_repo_path(repo: Path, rel_path: str) -> Path:
    candidate = (repo / rel_path).resolve()
    try:
        candidate.relative_to(repo)
    except ValueError as exc:
        raise AuditFailure(f"configured path escapes repo: {rel_path}") from exc
    return candidate


def normalize_skill_root_candidates(
    configured: list[str] | tuple[str, ...] | None,
) -> tuple[str, ...]:
    raw_candidates = DEFAULT_REPO_SKILL_ROOT_CANDIDATES if configured is None else configured
    if not isinstance(raw_candidates, (list, tuple)) or not raw_candidates:
        raise AuditFailure("skill_root_candidates must be a non-empty string list")

    normalized: list[str] = []
    for raw in raw_candidates:
        if not isinstance(raw, str) or not raw.strip():
            raise AuditFailure("skill_root_candidates must be a non-empty string list")
        path = Path(raw.strip())
        if path.is_absolute() or ".." in path.parts:
            raise AuditFailure(f"skill root candidate must stay relative to the repo: {raw}")
        candidate = path.as_posix().rstrip("/")
        if candidate in {"", "."}:
            raise AuditFailure(f"skill root candidate must name a directory below the repo: {raw}")
        if candidate in normalized:
            raise AuditFailure(f"duplicate skill root candidate: {candidate}")
        normalized.append(candidate)
    return tuple(normalized)


def resolve_repo_skill_root(
    repo: Path,
    configured: list[str] | tuple[str, ...] | None = None,
) -> dict[str, Any]:
    candidates = normalize_skill_root_candidates(configured)
    detected: list[str] = []
    for rel in candidates:
        path = safe_repo_path(repo, rel)
        if path.exists() and not path.is_dir():
            raise AuditFailure(f"skill root candidate is not a directory: {rel}")
        if path.is_dir():
            detected.append(rel)
    return {
        "candidates": list(candidates),
        "detected": detected,
        "selected": detected[0] if detected else None,
        "shadowed": detected[1:],
    }


def path_uses_repo_skill_root(path: str) -> bool:
    return path == REPO_SKILL_ROOT_TOKEN or path.startswith(f"{REPO_SKILL_ROOT_TOKEN}/")


def paths_use_repo_skill_root(paths: list[str] | None) -> bool:
    return any(path_uses_repo_skill_root(path) for path in paths or [])


def expand_repo_skill_path(path: str, selected_skill_root: str | None) -> str | None:
    if not path_uses_repo_skill_root(path):
        return path
    if selected_skill_root is None:
        return None
    suffix = path.removeprefix(REPO_SKILL_ROOT_TOKEN).lstrip("/")
    if not suffix:
        return selected_skill_root
    return f"{selected_skill_root}/{suffix}"


def should_skip(path: Path) -> bool:
    return any(part in EXCLUDED_PARTS for part in path.parts)


def is_doc_path(path: str | Path, *, selected_skill_root: str | None = None) -> bool:
    p = Path(path)
    skill_root_parts = Path(selected_skill_root).parts if selected_skill_root is not None else ()
    under_selected_skill_root = bool(skill_root_parts) and (
        p.parts[: len(skill_root_parts)] == skill_root_parts
    )
    return (
        p.name in ENTRY_FILES
        or p.suffix.lower() in DOC_EXTENSIONS
        or any(part in DOC_DIRS for part in p.parts)
        or under_selected_skill_root
    )


def is_code_path(path: str | Path) -> bool:
    p = Path(path)
    return p.suffix.lower() in CODE_EXTENSIONS or any(
        part in {"scripts", "src", "app", "backend", "frontend"} for part in p.parts
    )


def discover_doc_files(
    repo: Path,
    configured: list[str] | None,
    *,
    selected_skill_root: str | None,
) -> tuple[list[Path], list[str]]:
    missing: list[str] = []
    files: list[Path] = []
    if configured:
        candidates = configured
    else:
        candidates = [name for name in ENTRY_FILES if (repo / name).exists()]
        candidates.extend(name for name in DOC_DIRS if (repo / name).exists())
        if selected_skill_root is not None:
            candidates.append(selected_skill_root)
    for rel in candidates:
        expanded = expand_repo_skill_path(rel, selected_skill_root)
        if expanded is None:
            missing.append(rel)
            continue
        path = safe_repo_path(repo, expanded)
        if not path.exists():
            missing.append(rel)
            continue
        if path.is_file():
            files.append(path)
            continue
        for child in iter_local_files(path, repo, should_skip):
            if child.is_file() and child.suffix.lower() in DOC_EXTENSIONS:
                files.append(child)

    unique = sorted(set(files), key=lambda item: item.relative_to(repo).as_posix())
    return unique, missing


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        raise AuditFailure(f"failed to read {path}: {exc}") from exc


def find_broken_links(repo: Path, doc_files: list[Path]) -> list[dict[str, Any]]:
    broken: list[dict[str, Any]] = []
    for file_path in doc_files:
        if file_path.suffix.lower() not in {".md", ".mdx"}:
            continue
        text = read_text(file_path)
        for match in LINK_PATTERN.finditer(text):
            target = match.group(1).strip()
            if not target or target.startswith(("#", "http://", "https://", "mailto:")):
                continue
            target = target.split("#", 1)[0].strip()
            if not target:
                continue
            if target.startswith("<") and target.endswith(">"):
                target = target[1:-1]
            target_path = (file_path.parent / target).resolve()
            line = text[: match.start()].count("\n") + 1
            try:
                target_path.relative_to(repo.resolve())
            except ValueError:
                broken.append(
                    {
                        "file": file_path.relative_to(repo).as_posix(),
                        "line": line,
                        "target": match.group(1),
                        "reason": "outside-repository",
                    }
                )
                continue
            exists = target_path.is_dir() if target.endswith("/") else target_path.exists()
            if not exists:
                broken.append(
                    {
                        "file": file_path.relative_to(repo).as_posix(),
                        "line": line,
                        "target": match.group(1),
                    }
                )
    return broken


def find_watch_terms(repo: Path, doc_files: list[Path], terms: list[str]) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    if not terms:
        return hits
    for file_path in doc_files:
        text = read_text(file_path)
        for line_no, line in enumerate(text.splitlines(), start=1):
            for term in terms:
                if term and term in line:
                    hits.append(
                        {
                            "file": file_path.relative_to(repo).as_posix(),
                            "line": line_no,
                            "term": term,
                        }
                    )
    return hits


def recent_commits(repo: Path, limit: int) -> list[str]:
    output = run_git(repo, ["log", "--oneline", "--no-decorate", f"-n{limit}"], allow_failure=True)
    return [line for line in output.splitlines() if line.strip()]


def changed_files(
    repo: Path, recent_limit: int, since_ref: str | None = None
) -> tuple[list[str], str]:
    if since_ref:
        output = run_git(repo, ["diff", "--name-only", f"{since_ref}..HEAD"], allow_failure=True)
        return sorted(line for line in output.splitlines() if line.strip()), since_ref

    commits = run_git(
        repo,
        ["rev-list", f"--max-count={recent_limit + 1}", "HEAD"],
        allow_failure=True,
    ).splitlines()
    if len(commits) >= 2:
        base = commits[-1]
        output = run_git(repo, ["diff", "--name-only", f"{base}..HEAD"], allow_failure=True)
        return sorted(line for line in output.splitlines() if line.strip()), base
    if len(commits) == 1:
        output = run_git(repo, ["show", "--name-only", "--format=", commits[0]], allow_failure=True)
        return sorted(line for line in output.splitlines() if line.strip()), commits[0]
    return [], "none"


def configured_authority_path_status(
    repo: Path,
    paths: list[str] | None,
    *,
    selected_skill_root: str | None,
) -> list[dict[str, Any]]:
    status: list[dict[str, Any]] = []
    for rel in paths or []:
        expanded = expand_repo_skill_path(rel, selected_skill_root)
        if expanded is None:
            status.append(
                {
                    "path": rel,
                    "resolved_path": None,
                    "exists": False,
                    "kind": "missing",
                }
            )
            continue
        path = safe_repo_path(repo, expanded)
        status.append(
            {
                "path": rel,
                "resolved_path": expanded,
                "exists": path.exists(),
                "kind": "directory" if path.is_dir() else "file" if path.is_file() else "missing",
            }
        )
    return status
