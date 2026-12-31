"""Opt-in, advisory Codex supervision reminders. No model or tool calls."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

STAGE = (
    "Supervise checkpoint: if this is a consequential phase, reconcile the outcome, "
    "actual acceptance evidence and remaining scope using the active supervise skill. "
    "Reuse valid review evidence; a plan update is not acceptance."
)
CLOSURE = (
    "Supervise closure reminder: check the final report for required independent "
    "acceptance evidence, unresolved blockers and unverified coverage."
)
IDENTIFIER = re.compile(r"[A-Za-z0-9_-]{1,128}")
INVOCATION = re.compile(r"^\$(?:workflow:)?supervise(?:\s|$)")


def mark(path):
    """Create one empty marker; duplicate events are harmless."""
    try:
        with path.open("x", encoding="utf-8"):
            pass
    except FileExistsError:
        return False
    return True


def reminder(event, root):
    if not isinstance(event, dict):
        return {}
    session, turn = event.get("session_id"), event.get("turn_id")
    if not all(isinstance(i, str) and IDENTIFIER.fullmatch(i) for i in (session, turn)):
        return {}
    # An explicitly supplied, private scratch directory is the only state owner.
    active = root / session / turn
    kind = event.get("hook_event_name")
    if kind == "UserPromptSubmit":
        prompt = event.get("prompt")
        if isinstance(prompt, str) and INVOCATION.match(prompt.lstrip()):
            active.mkdir(parents=True, exist_ok=True)
        return {}
    if not active.is_dir() or (active / "stopped").exists():
        return {}
    if kind == "Stop":
        # Never continue a turn from a hook; the callback is an advisory UI warning.
        first_stop = mark(active / "stopped")
        if first_stop and any(active.glob("stage-*")) and event.get("stop_hook_active") is False:
            return {"systemMessage": CLOSURE}
        return {}
    if kind != "PostToolUse" or event.get("tool_name") != "update_plan":
        return {}
    if event.get("tool_response") != "Plan updated":
        return {}
    args = event.get("tool_input")
    plan = args.get("plan") if isinstance(args, dict) else None
    if not isinstance(plan, list) or len(plan) < 2:
        return {}
    if not all(
        isinstance(item, dict) and item.get("status") in ("pending", "in_progress", "completed")
        and isinstance(item.get("step"), str)
        for item in plan
    ):
        return {}
    completed = sum(item["status"] == "completed" for item in plan)
    if completed and mark(active / f"stage-{completed}"):
        return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": STAGE}}
    return {}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", required=True, type=Path)
    args = parser.parse_args()
    try:
        # No implicit directory creation, global configuration, transcripts or credentials.
        if not args.state_dir.is_absolute() or not args.state_dir.is_dir():
            return 1
        result = reminder(json.load(sys.stdin), args.state_dir)
    except (OSError, ValueError):
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
