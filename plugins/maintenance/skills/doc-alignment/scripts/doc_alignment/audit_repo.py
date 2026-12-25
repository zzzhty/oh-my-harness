#!/usr/bin/env python3
"""Collect read-only documentation drift evidence for one local Git repo."""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path
from typing import Any

from .findings import (
    FINDING_POLICIES,
    build_findings,
    validate_links,
)
from .inventory import (
    AuditFailure,
    changed_files,
    configured_authority_path_status,
    discover_doc_files,
    expand_path,
    find_watch_terms,
    is_code_path,
    is_doc_path,
    now_local,
    paths_use_repo_skill_root,
    recent_commits,
    require_git_repo,
    resolve_repo_skill_root,
    resolve_state_dir,
    run_git,
    safe_slug,
)


def audit_repository(
    *,
    repo: Path,
    name: str,
    docs: list[str] | None = None,
    profile: str = "default",
    authority_paths: list[str] | None = None,
    source_of_truth: list[str] | None = None,
    watch_terms: list[str] | None = None,
    link_validation: dict[str, Any] | str | None = None,
    finding_policy: str = "actionable",
    check_change_alignment: bool = True,
    recent_limit: int = 5,
    since_ref: str | None = None,
    skill_root_candidates: list[str] | None = None,
) -> dict[str, Any]:
    if authority_paths is not None and source_of_truth is not None:
        raise AuditFailure(
            "use authority_paths; do not configure authority_paths and legacy source_of_truth together"
        )
    if finding_policy not in FINDING_POLICIES:
        allowed = ", ".join(sorted(FINDING_POLICIES))
        raise AuditFailure(
            f"unsupported finding_policy {finding_policy!r}; expected one of: {allowed}"
        )

    root = require_git_repo(repo)
    head = run_git(root, ["rev-parse", "HEAD"])
    branch = run_git(root, ["rev-parse", "--abbrev-ref", "HEAD"], allow_failure=True) or "unknown"
    skill_root = resolve_repo_skill_root(root, skill_root_candidates)
    selected_skill_root = skill_root["selected"]
    configured_authority_paths = authority_paths if authority_paths is not None else source_of_truth
    skill_scope_used = (
        not docs
        or paths_use_repo_skill_root(docs)
        or paths_use_repo_skill_root(configured_authority_paths)
    )
    doc_files, missing_paths = discover_doc_files(
        root,
        docs,
        selected_skill_root=selected_skill_root,
    )
    broken, validation_result = validate_links(root, doc_files, link_validation)
    hits = find_watch_terms(root, doc_files, watch_terms or [])
    changed, diff_base = changed_files(root, recent_limit, since_ref=since_ref)
    authority_status = configured_authority_path_status(
        root,
        configured_authority_paths,
        selected_skill_root=selected_skill_root,
    )
    findings = build_findings(
        missing_paths=missing_paths,
        authority_paths=authority_status,
        broken_links=broken,
        watch_hits=hits,
        changed=changed,
        link_validation=validation_result,
        finding_policy=finding_policy,
        check_change_alignment=check_change_alignment,
        selected_skill_root=selected_skill_root,
        shadowed_skill_roots=skill_root["shadowed"],
        skill_scope_used=skill_scope_used,
    )

    return {
        "name": name,
        "profile": profile,
        "repo": str(root),
        "branch": branch,
        "head": head,
        "generated_at": now_local().isoformat(timespec="seconds"),
        "recent_limit": recent_limit,
        "diff_base": diff_base,
        "recent_commits": recent_commits(root, recent_limit),
        "changed_files": changed,
        "doc_files": [path.relative_to(root).as_posix() for path in doc_files],
        "skill_root": {**skill_root, "used": skill_scope_used},
        "authority_paths": authority_status,
        "broken_links": broken,
        "link_validation": validation_result,
        "watch_hits": hits,
        "finding_policy": finding_policy,
        "check_change_alignment": check_change_alignment,
        "findings": findings,
    }


def render_report(result: dict[str, Any]) -> str:
    findings = result["findings"]
    changed = result["changed_files"]
    selected_skill_root = result["skill_root"]["selected"]
    doc_changed = [
        path for path in changed if is_doc_path(path, selected_skill_root=selected_skill_root)
    ]
    code_changed = [
        path
        for path in changed
        if is_code_path(path) and not is_doc_path(path, selected_skill_root=selected_skill_root)
    ]

    lines = [
        f"# Doc Alignment Audit: {result['name']}",
        "",
        f"- Generated: {result['generated_at']}",
        f"- Repo: `{result['repo']}`",
        f"- Profile: `{result['profile']}`",
        f"- Branch: `{result['branch']}`",
        f"- Head: `{result['head']}`",
        f"- Diff base: `{result['diff_base']}`",
        "",
        "## Summary",
        "",
        f"- Documentation files scanned: {len(result['doc_files'])}",
        f"- Recent commits listed: {len(result['recent_commits'])}",
        f"- Changed files in audit window: {len(changed)}",
        f"- Changed doc files: {len(doc_changed)}",
        f"- Changed code/runtime files: {len(code_changed)}",
        f"- Broken links: {len(result['broken_links'])}",
        f"- Link validation: {result['link_validation']['mode']} / {result['link_validation']['status']}",
        f"- Watch term hits: {len(result['watch_hits'])}",
        f"- Findings: {len(findings)}",
        f"- Finding policy: {result['finding_policy']}",
        (
            f"- Repository skill root: `{selected_skill_root}`"
            if selected_skill_root is not None
            else "- Repository skill root: none detected"
        ),
        (
            "- Shadowed skill roots: "
            + ", ".join(f"`{path}`" for path in result["skill_root"]["shadowed"])
            if result["skill_root"]["shadowed"]
            else "- Shadowed skill roots: none"
        ),
        "",
        "## Configured Authority Path Presence",
        "",
        "This check proves only that configured authority paths exist; it does not prove semantic equality,",
        "precedence, or alignment between those documents.",
        "",
    ]

    source = result["authority_paths"]
    if source:
        for item in source:
            status = "present" if item["exists"] else "missing"
            resolved_path = item.get("resolved_path")
            display_path = f"`{item['path']}`"
            if resolved_path is not None and resolved_path != item["path"]:
                display_path += f" -> `{resolved_path}`"
            lines.append(f"- {display_path}: {status} ({item['kind']})")
    else:
        lines.append("- No configured authority paths.")

    lines.extend(["", "## Link Validation", ""])
    validation = result["link_validation"]
    lines.append(f"- Mode: `{validation['mode']}`")
    lines.append(f"- Status: `{validation['status']}`")
    if validation["mode"] == "owner-command":
        lines.append(f"- Cwd: `{validation['cwd']}`")
        lines.append(f"- Command: `{' '.join(validation['command'])}`")
        lines.append(f"- Exit: `{validation['exit_code']}`")
        if validation.get("stdout"):
            lines.extend(
                [
                    "",
                    "Owner validator stdout:",
                    "",
                    "```text",
                    validation["stdout"],
                    "```",
                ]
            )
        if validation.get("stderr"):
            lines.extend(
                [
                    "",
                    "Owner validator stderr:",
                    "",
                    "```text",
                    validation["stderr"],
                    "```",
                ]
            )

    lines.extend(["", "## Recent Commits", ""])
    if result["recent_commits"]:
        lines.extend(f"- {commit}" for commit in result["recent_commits"])
    else:
        lines.append("- No commits found or git log unavailable.")

    lines.extend(["", "## Changed Files", ""])
    if changed:
        lines.extend(f"- `{path}`" for path in changed[:80])
        if len(changed) > 80:
            lines.append(f"- ... {len(changed) - 80} more")
    else:
        lines.append("- No changed files detected in the audit window.")

    lines.extend(["", "## Deterministic Findings", ""])
    if findings:
        classification_titles = (
            ("actionable", "Actionable"),
            ("owner-validator", "Owner Validator"),
            ("report-only", "Report-Only"),
        )
        for classification, title in classification_titles:
            classified = [item for item in findings if item["classification"] == classification]
            if not classified:
                continue
            lines.extend([f"### {title}", ""])
            for severity in ("High", "Medium", "Low"):
                scoped = [item for item in classified if item["severity"] == severity]
                if not scoped:
                    continue
                lines.extend([f"#### {severity}", ""])
                for item in scoped:
                    lines.append(f"- {item['title']}: {item['evidence']}")
                    lines.append(f"  Recommendation: {item['recommendation']}")
                lines.append("")
    else:
        lines.append("- No deterministic findings. A semantic review may still find drift.")

    lines.extend(
        [
            "",
            "## Doc Alignment Focus",
            "",
            "- Confirm active entry points match the current workflow.",
            "- Separate current guidance from historical notes.",
            "- Check whether recent code/runtime changes require documentation updates.",
            "- Verify names, commands, paths, and validation gates use one current vocabulary.",
            "- Decide whether any finding should become a bounded implementation task.",
        ]
    )
    return "\n".join(lines).rstrip() + "\n"


def default_audit_path(state_dir: Path, name: str) -> Path:
    timestamp = dt.datetime.now(dt.UTC).strftime("%Y%m%dT%H%M%SZ")
    return state_dir / "audits" / f"{timestamp}-{safe_slug(name)}-audit.md"


def write_report(path: Path, report: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        path.write_text(report, encoding="utf-8")
    except OSError as exc:
        raise AuditFailure(f"failed to write audit report {path}: {exc}") from exc


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="audit_docs.py audit",
        description="Collect read-only documentation drift evidence for one Git repo.",
    )
    parser.add_argument("--repo", required=True, help="Local Git repository path.")
    parser.add_argument("--name", help="Display name. Defaults to repo directory name.")
    parser.add_argument(
        "--profile", default="default", help="Audit profile name shown in the report."
    )
    parser.add_argument("--docs", nargs="*", help="Docs or directories to scan, relative to repo.")
    parser.add_argument(
        "--skill-root-candidate",
        action="append",
        help=(
            "Repository skill directory candidate in priority order; repeat to override "
            "the default candidate list."
        ),
    )
    parser.add_argument(
        "--authority-path",
        action="append",
        default=[],
        help="Configured authority path whose presence is checked; repeat for multiple paths.",
    )
    parser.add_argument(
        "--source-of-truth",
        nargs="*",
        help="Deprecated compatibility alias for configured authority path presence.",
    )
    parser.add_argument(
        "--watch-term",
        action="append",
        default=[],
        help="Term to flag when found in active docs.",
    )
    parser.add_argument(
        "--link-validation",
        choices=("markdown-relative", "none"),
        default="markdown-relative",
        help="One-off link validation mode. Owner-command validators are configured through repo profiles.",
    )
    parser.add_argument(
        "--finding-policy",
        choices=tuple(sorted(FINDING_POLICIES)),
        default="actionable",
        help="Classify deterministic findings as actionable or report-only.",
    )
    parser.add_argument(
        "--no-change-alignment",
        action="store_true",
        help="Disable the recent code-without-doc-change heuristic for this profile.",
    )
    parser.add_argument(
        "--recent",
        type=int,
        default=5,
        help="Recent commit window for changed-file evidence.",
    )
    parser.add_argument("--since-ref", help="Git ref to diff against HEAD.")
    parser.add_argument(
        "--state-dir",
        help="Runtime state directory. Explicit path or $DOC_ALIGNMENT_STATE_DIR; no historical state is read.",
    )
    parser.add_argument("--output", help="Audit report output path. Defaults to state audits/.")
    parser.add_argument("--print-report", action="store_true", help="Print the report to stdout.")
    return parser.parse_args(argv)


def _run_main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    repo = expand_path(args.repo)
    name = args.name or repo.name
    authority_paths = args.authority_path or None
    if authority_paths is not None and args.source_of_truth is not None:
        raise AuditFailure(
            "use --authority-path; do not combine it with deprecated --source-of-truth"
        )
    result = audit_repository(
        repo=repo,
        name=name,
        docs=args.docs,
        profile=args.profile,
        authority_paths=authority_paths,
        source_of_truth=args.source_of_truth,
        watch_terms=args.watch_term,
        link_validation=args.link_validation,
        finding_policy=args.finding_policy,
        check_change_alignment=not args.no_change_alignment,
        recent_limit=args.recent,
        since_ref=args.since_ref,
        skill_root_candidates=args.skill_root_candidate,
    )
    report = render_report(result)
    output = (
        expand_path(args.output)
        if args.output
        else default_audit_path(resolve_state_dir(args.state_dir), name)
    )
    write_report(output, report)
    print(f"audit: {output}")
    print(f"findings: {len(result['findings'])}")
    if args.print_report:
        print()
        print(report, end="")
    return 0


def main(argv: list[str] | None = None) -> int:
    try:
        return _run_main(argv)
    except AuditFailure as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
