#!/usr/bin/env python3
"""Typed helpers for summary-in-html JSON artifacts."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit


class SummaryArtifactError(ValueError):
    pass


DOCUMENT_TYPES = {"summary", "walkthrough"}
EVIDENCE_ROLES = {"current_source", "evaluation", "historical_context"}
STEP_TITLE_ORDINAL_RE = re.compile(
    r"^\s*(?:\d+[.)]\s+|step\s*\d+\b(?:\s*[:.)-])?\s*)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class SummaryArtifact:
    data: dict[str, Any]
    sections: list[dict[str, Any]]
    title: str

    @property
    def heading(self) -> str:
        return str(self.data.get("heading") or self.title)

    def ensure_generated_at(self) -> None:
        self.data.setdefault("generated_at", datetime.now(timezone.utc).isoformat())


def require_string_field(
    mapping: dict[str, Any], key: str, *, context: str, errors: list[str]
) -> None:
    value = mapping.get(key)
    if value is not None and not isinstance(value, str):
        errors.append(f"{context}.{key} must be a string")


def require_non_empty_string_field(
    mapping: dict[str, Any],
    key: str,
    *,
    context: str,
    errors: list[str],
) -> None:
    value = mapping.get(key)
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{context}.{key} must be a non-empty string")


def require_present_string_field(
    mapping: dict[str, Any],
    key: str,
    *,
    context: str,
    errors: list[str],
) -> None:
    if not isinstance(mapping.get(key), str):
        errors.append(f"{context}.{key} must be a string")


def list_field(
    mapping: dict[str, Any],
    key: str,
    *,
    context: str,
    errors: list[str],
) -> list[Any] | None:
    value = mapping.get(key)
    if value is None:
        return None
    if not isinstance(value, list):
        errors.append(f"{context}.{key} must be a list")
        return None
    return value


def require_string_list_field(
    mapping: dict[str, Any],
    key: str,
    *,
    context: str,
    errors: list[str],
) -> None:
    items = list_field(mapping, key, context=context, errors=errors)
    if items is None:
        return
    for index, item in enumerate(items, start=1):
        if not isinstance(item, str):
            errors.append(f"{context}.{key}[{index}] must be a string")


def require_non_empty_string_list_field(
    mapping: dict[str, Any],
    key: str,
    *,
    context: str,
    errors: list[str],
) -> None:
    value = mapping.get(key)
    if not isinstance(value, list) or not value:
        errors.append(f"{context}.{key} must be a non-empty list")
        return
    for index, item in enumerate(value, start=1):
        if not isinstance(item, str) or not item.strip():
            errors.append(f"{context}.{key}[{index}] must be a non-empty string")


RecordValidator = Callable[[dict[str, Any], str, list[str]], None]


def require_record_list_field(
    mapping: dict[str, Any],
    key: str,
    *,
    context: str,
    errors: list[str],
    validate_record: RecordValidator,
) -> None:
    items = list_field(mapping, key, context=context, errors=errors)
    if items is None:
        return
    for index, item in enumerate(items, start=1):
        item_context = f"{context}.{key}[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{item_context} must be an object")
            continue
        validate_record(item, item_context, errors)


def validate_file_record(item: dict[str, Any], context: str, errors: list[str]) -> None:
    require_non_empty_string_field(item, "path", context=context, errors=errors)
    require_string_field(item, "note", context=context, errors=errors)


def validate_code_record(item: dict[str, Any], context: str, errors: list[str]) -> None:
    require_present_string_field(item, "text", context=context, errors=errors)
    require_string_field(item, "language", context=context, errors=errors)


def validate_evidence_record(item: dict[str, Any], context: str, errors: list[str]) -> None:
    require_non_empty_string_field(item, "path", context=context, errors=errors)
    require_string_field(item, "label", context=context, errors=errors)
    require_string_field(item, "role", context=context, errors=errors)
    if "href" in item and not valid_evidence_link(item["href"]):
        errors.append(f"{context}.href must be HTTPS or a relative file link")
    role = item.get("role")
    if isinstance(role, str) and role not in EVIDENCE_ROLES:
        errors.append(f"{context}.role must be one of: " + ", ".join(sorted(EVIDENCE_ROLES)))


def validate_asset_record(item: dict[str, Any], context: str, errors: list[str]) -> None:
    for key in ("path", "alt", "caption"):
        require_non_empty_string_field(item, key, context=context, errors=errors)


def section_has_call_tree(section: dict[str, Any]) -> bool:
    blocks = section.get("code")
    if not isinstance(blocks, list):
        return False
    return any(
        isinstance(block, dict)
        and block.get("language") == "call-tree"
        and isinstance(block.get("text"), str)
        and bool(block["text"].strip())
        for block in blocks
    )


def validate_walkthrough_step(
    section: dict[str, Any],
    *,
    context: str,
    errors: list[str],
) -> None:
    title = section.get("title")
    require_non_empty_string_field(section, "title", context=context, errors=errors)
    if isinstance(title, str) and STEP_TITLE_ORDINAL_RE.match(title):
        errors.append(f"{context}.title must not start with a step ordinal")
    require_non_empty_string_field(section, "entry_symbol", context=context, errors=errors)
    for key in ("receives", "does", "hands_off_to", "returns"):
        require_non_empty_string_list_field(section, key, context=context, errors=errors)
    files = section.get("files")
    if not isinstance(files, list) or not files:
        errors.append(f"{context}.files must be a non-empty list")


def valid_evidence_link(value: Any) -> bool:
    if (
        not isinstance(value, str)
        or not value
        or "\\" in value
        or re.search(r"[\s\x00-\x1f]", value)
    ):
        return False
    try:
        url = urlsplit(value)
    except ValueError:
        return False
    if url.scheme:
        return url.scheme == "https" and bool(url.hostname) and url.username is None
    return bool(url.path) and not value.startswith(("/", "~")) and ":" not in url.path.split("/")[0]


def validate_summary_artifact(data: Any) -> list[str]:
    if not isinstance(data, dict):
        return ["summary JSON root must be an object"]

    errors: list[str] = []
    for key in (
        "title",
        "heading",
        "subtitle",
        "scope_label",
        "source_root",
        "generated_at",
        "footer",
        "source_revision",
    ):
        require_string_field(data, key, context="root", errors=errors)

    document_type = data.get("document_type", "summary")
    if not isinstance(document_type, str) or document_type not in DOCUMENT_TYPES:
        errors.append("root.document_type must be one of: " + ", ".join(sorted(DOCUMENT_TYPES)))
    if document_type == "walkthrough":
        require_non_empty_string_field(data, "source_root", context="root", errors=errors)
        require_non_empty_string_field(data, "source_revision", context="root", errors=errors)

    if "learning_objective" in data:
        errors.append("root.learning_objective is unsupported")

    sections = data.get("sections")
    completion_checks = 0
    first_completion_index: int | None = None
    call_tree_indexes: list[int] = []
    if not isinstance(sections, list) or not sections:
        errors.append("summary JSON must include a non-empty sections list")
    else:
        for index, section in enumerate(sections, start=1):
            section_context = f"sections[{index}]"
            if not isinstance(section, dict):
                errors.append(f"{section_context} must be an object")
                continue
            require_string_field(section, "title", context=section_context, errors=errors)
            handoff = ("entry_symbol", "receives", "does", "hands_off_to", "returns")
            if "completion_check" not in section and any(key in section for key in handoff):
                errors.append(
                    f"{section_context} handoff fields require a walkthrough completion_check"
                )
            if "practice" in section:
                errors.append(f"{section_context}.practice is unsupported")
            require_string_field(section, "summary", context=section_context, errors=errors)
            if "completion_check" in section:
                completion_checks += 1
                if first_completion_index is None:
                    first_completion_index = index
                require_non_empty_string_field(
                    section,
                    "completion_check",
                    context=section_context,
                    errors=errors,
                )
                if document_type == "walkthrough":
                    validate_walkthrough_step(
                        section,
                        context=section_context,
                        errors=errors,
                    )
            if section_has_call_tree(section):
                call_tree_indexes.append(index)
            for key in ("paragraphs", "bullets"):
                require_string_list_field(section, key, context=section_context, errors=errors)
            require_record_list_field(
                section,
                "files",
                context=section_context,
                errors=errors,
                validate_record=validate_file_record,
            )
            require_record_list_field(
                section,
                "code",
                context=section_context,
                errors=errors,
                validate_record=validate_code_record,
            )

    if completion_checks and document_type != "walkthrough":
        errors.append("section completion_check requires root.document_type walkthrough")
    if document_type == "walkthrough" and not completion_checks:
        errors.append("walkthrough must include at least one section completion_check")
    if (
        document_type == "walkthrough"
        and first_completion_index is not None
        and not any(index < first_completion_index for index in call_tree_indexes)
    ):
        errors.append(
            "walkthrough must include a call-tree code block before the first completion_check"
        )

    require_record_list_field(
        data,
        "evidence",
        context="root",
        errors=errors,
        validate_record=validate_evidence_record,
    )
    require_record_list_field(
        data,
        "assets",
        context="root",
        errors=errors,
        validate_record=validate_asset_record,
    )
    evidence = data.get("evidence")
    if document_type == "walkthrough" and not (
        isinstance(evidence, list)
        and any(
            isinstance(item, dict) and item.get("role") == "current_source" for item in evidence
        )
    ):
        errors.append("walkthrough must include current_source evidence")
    require_string_list_field(data, "blind_spots", context="root", errors=errors)
    return errors


def artifact_from_data(data: Any) -> SummaryArtifact:
    errors = validate_summary_artifact(data)
    if errors:
        raise SummaryArtifactError("; ".join(errors))
    assert isinstance(data, dict)
    sections = data["sections"]
    assert isinstance(sections, list)
    title = str(data.get("title") or "Developer Summary")
    return SummaryArtifact(data=data, sections=sections, title=title)


def load_summary_artifact(path: Path) -> SummaryArtifact:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SummaryArtifactError(f"failed to read summary JSON: {path}: {exc}") from exc
    return artifact_from_data(data)
