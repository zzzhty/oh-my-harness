"""Evaluate link validation policy and classify collected audit evidence."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

from .inventory import AuditFailure, find_broken_links, is_code_path, is_doc_path, safe_repo_path

LINK_VALIDATION_MODES = {"markdown-relative", "owner-command", "none"}
FINDING_POLICIES = {"actionable", "report-only"}


def normalize_link_validation(raw: dict[str, Any] | str | None) -> dict[str, Any]:
    if raw is None:
        return {"mode": "markdown-relative"}
    if isinstance(raw, str):
        config: dict[str, Any] = {"mode": raw}
    elif isinstance(raw, dict):
        config = dict(raw)
    else:
        raise AuditFailure("link_validation must be a string or object")

    mode = str(config.get("mode") or "markdown-relative")
    if mode not in LINK_VALIDATION_MODES:
        allowed = ", ".join(sorted(LINK_VALIDATION_MODES))
        raise AuditFailure(f"unsupported link_validation mode {mode!r}; expected one of: {allowed}")
    config["mode"] = mode

    if mode != "owner-command":
        return config

    command = config.get("command")
    if (
        not isinstance(command, list)
        or not command
        or not all(isinstance(item, str) and item for item in command)
    ):
        raise AuditFailure("owner-command link_validation requires a non-empty string-list command")
    cwd = config.get("cwd", ".")
    if not isinstance(cwd, str) or not cwd:
        raise AuditFailure("owner-command link_validation cwd must be a non-empty string")
    timeout_seconds = config.get("timeout_seconds", 120)
    if not isinstance(timeout_seconds, int) or timeout_seconds <= 0:
        raise AuditFailure(
            "owner-command link_validation timeout_seconds must be a positive integer"
        )
    config["cwd"] = cwd
    config["timeout_seconds"] = timeout_seconds
    return config


def bounded_output(value: str | bytes | None, *, limit: int = 2000) -> str:
    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="replace")
    text = (value or "").strip()
    if len(text) <= limit:
        return text
    return f"{text[:limit]}\n... output truncated by doc-alignment ..."


def run_owner_link_validator(repo: Path, config: dict[str, Any]) -> dict[str, Any]:
    cwd = safe_repo_path(repo, str(config["cwd"]))
    if not cwd.is_dir():
        raise AuditFailure(f"owner-command link_validation cwd is not a directory: {config['cwd']}")
    command = list(config["command"])
    timeout_seconds = int(config["timeout_seconds"])
    try:
        proc = subprocess.run(
            command,
            cwd=cwd,
            text=True,
            encoding="utf-8",
            errors="replace",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            timeout=timeout_seconds,
        )
    except OSError as exc:
        raise AuditFailure(f"failed to run owner link validator {command[0]!r}: {exc}") from exc
    except subprocess.TimeoutExpired as exc:
        return {
            "mode": "owner-command",
            "status": "failed",
            "command": command,
            "cwd": cwd.relative_to(repo).as_posix() or ".",
            "exit_code": None,
            "timeout_seconds": timeout_seconds,
            "stdout": bounded_output(exc.stdout),
            "stderr": bounded_output(exc.stderr),
            "reason": "timeout",
        }
    return {
        "mode": "owner-command",
        "status": "passed" if proc.returncode == 0 else "failed",
        "command": command,
        "cwd": cwd.relative_to(repo).as_posix() or ".",
        "exit_code": proc.returncode,
        "timeout_seconds": timeout_seconds,
        "stdout": bounded_output(proc.stdout),
        "stderr": bounded_output(proc.stderr),
        "reason": "exit",
    }


def validate_links(
    root: Path, doc_files: list[Path], link_validation: dict[str, Any] | str | None
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    config = normalize_link_validation(link_validation)
    if config["mode"] == "owner-command":
        return [], run_owner_link_validator(root, config)
    if config["mode"] == "none":
        return [], {"mode": "none", "status": "not-run"}
    broken = find_broken_links(root, doc_files)
    return broken, {"mode": "markdown-relative", "status": "failed" if broken else "passed"}


def classify_finding(
    finding: dict[str, Any], *, policy: str, owner_validator: bool = False
) -> dict[str, Any]:
    if policy == "report-only":
        classification = "report-only"
    elif owner_validator:
        classification = "owner-validator"
    else:
        classification = "actionable"
    return {**finding, "classification": classification}


def build_findings(
    *,
    missing_paths: list[str],
    authority_paths: list[dict[str, Any]],
    broken_links: list[dict[str, Any]],
    watch_hits: list[dict[str, Any]],
    changed: list[str],
    link_validation: dict[str, Any],
    finding_policy: str,
    check_change_alignment: bool,
    selected_skill_root: str | None,
    shadowed_skill_roots: list[str],
    skill_scope_used: bool,
) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for rel in missing_paths:
        findings.append(
            classify_finding(
                {
                    "severity": "High",
                    "title": "Configured documentation path is missing",
                    "evidence": rel,
                    "recommendation": "Remove the stale config entry or restore the documented path.",
                },
                policy=finding_policy,
            )
        )
    for item in authority_paths:
        if item["exists"]:
            continue
        findings.append(
            classify_finding(
                {
                    "severity": "High",
                    "title": "Configured authority path is missing",
                    "evidence": item["path"],
                    "recommendation": "Restore the authority path or update the profile configuration.",
                },
                policy=finding_policy,
            )
        )
    for item in broken_links:
        outside = item.get("reason") == "outside-repository"
        findings.append(
            classify_finding(
                {
                    "severity": "High",
                    "title": (
                        "Markdown link target is outside the repository"
                        if outside
                        else "Markdown link target does not resolve"
                    ),
                    "evidence": f"{item['file']}:{item['line']} -> {item['target']}",
                    "recommendation": (
                        "Retarget the link inside the repository or mark it as an external URL."
                        if outside
                        else "Update the link or move the target into the documented location."
                    ),
                },
                policy=finding_policy,
            )
        )
    for item in watch_hits:
        findings.append(
            classify_finding(
                {
                    "severity": "Medium",
                    "title": "Configured watch term still appears in active docs",
                    "evidence": f"{item['file']}:{item['line']} contains {item['term']}",
                    "recommendation": "Confirm whether this is historical text or stale active terminology.",
                },
                policy=finding_policy,
            )
        )

    if skill_scope_used and shadowed_skill_roots:
        findings.append(
            classify_finding(
                {
                    "severity": "Medium",
                    "title": "Additional repository skill roots are shadowed",
                    "evidence": (
                        f"selected={selected_skill_root}; "
                        f"shadowed={', '.join(shadowed_skill_roots)}"
                    ),
                    "recommendation": (
                        "Consolidate repository skills under the selected root or configure "
                        "the intended documentation roots explicitly."
                    ),
                },
                policy=finding_policy,
            )
        )

    if link_validation["mode"] == "owner-command" and link_validation["status"] == "failed":
        command = " ".join(link_validation["command"])
        findings.append(
            classify_finding(
                {
                    "severity": "High",
                    "title": "Owner link validator failed",
                    "evidence": (
                        f"cwd={link_validation['cwd']} exit={link_validation['exit_code']} command={command}"
                    ),
                    "recommendation": "Fix the owner validator failure; do not substitute generic Markdown results.",
                },
                policy=finding_policy,
                owner_validator=True,
            )
        )

    if check_change_alignment:
        docs_changed = [
            path for path in changed if is_doc_path(path, selected_skill_root=selected_skill_root)
        ]
        code_changed = [
            path
            for path in changed
            if is_code_path(path) and not is_doc_path(path, selected_skill_root=selected_skill_root)
        ]
        if code_changed and not docs_changed:
            findings.append(
                classify_finding(
                    {
                        "severity": "Medium",
                        "title": "Recent code or runtime changes have no matching doc changes",
                        "evidence": ", ".join(code_changed[:12])
                        + (" ..." if len(code_changed) > 12 else ""),
                        "recommendation": "Review whether active docs, commands, or architecture notes need alignment.",
                    },
                    policy=finding_policy,
                )
            )
    return findings
