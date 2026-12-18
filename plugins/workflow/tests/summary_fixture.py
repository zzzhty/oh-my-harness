from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHARED = ROOT / "scripts"
RENDERER = ROOT / "skills" / "summary-in-html" / "scripts" / "render_summary_html.py"
CHECKER = ROOT / "skills" / "summary-in-html" / "scripts" / "check_summary_html.py"
SCHEMA_DOC = ROOT / "skills" / "summary-in-html" / "references" / "artifact-schema.md"
sys.path.insert(0, str(SHARED))


def minimal_artifact() -> dict[str, object]:
    return {"title": "Demo", "sections": [{"title": "Overview"}]}


def walkthrough_artifact(source_root: str = "/workspace") -> dict[str, object]:
    return {
        "title": "Request Path",
        "document_type": "walkthrough",
        "source_root": source_root,
        "source_revision": "HEAD abc1234; clean",
        "evidence": [
            {
                "label": "Current source",
                "path": "inventory.inputs.json",
                "role": "current_source",
            }
        ],
        "sections": [
            {
                "title": "Complete route",
                "code": [
                    {
                        "language": "call-tree",
                        "text": "handler\\n  -> service\\n  <- response",
                    }
                ],
            },
            {
                "title": "Enter the handler",
                "summary": "Open handle_request().",
                "entry_symbol": "handle_request()",
                "receives": ["A request."],
                "does": ["Binds the request to a command."],
                "hands_off_to": ["The service."],
                "returns": ["A response."],
                "files": [{"path": "src/handler.py", "note": "Public boundary"}],
                "completion_check": "I can locate the handler and its next call.",
            },
            {
                "title": "Follow-up",
                "summary": "Continue only after the route is clear.",
            },
        ],
    }
