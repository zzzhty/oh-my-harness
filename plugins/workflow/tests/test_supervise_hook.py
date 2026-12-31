"""Exercise the optional command entry point with synthetic Codex events."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

RESOURCES = Path(__file__).resolve().parents[1] / "skills/supervise/references"
HOOK = RESOURCES / "codex-hook.py"


class SuperviseHookTests(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.state = Path(self.scratch.name).resolve()

    def call(self, kind, *, session="session-1", turn="turn-1", **fields):
        result = subprocess.run(
            [sys.executable, "-B", str(HOOK), "--state-dir", str(self.state)],
            input=json.dumps({
                "hook_event_name": kind, "session_id": session, "turn_id": turn, **fields,
            }),
            text=True, encoding="utf-8", capture_output=True, timeout=5, check=True,
        )
        reply = json.loads(result.stdout)
        self.assertNotIn("decision", reply)
        self.assertNotIn("continue", reply)
        return reply

    def arm(self, **kwargs):
        return self.call("UserPromptSubmit", prompt="$supervise Implement bounded task", **kwargs)

    def plan(self, completed=1, **kwargs):
        plan = [
            {"step": f"private step {n}", "status": "completed" if n < completed else "pending"}
            for n in range(3)
        ]
        return self.call(
            "PostToolUse", tool_name="update_plan", tool_response="Plan updated",
            tool_input={"plan": plan}, **kwargs,
        )

    def test_default_is_inert_and_opt_in_is_explicit(self):
        self.assertEqual(self.plan(), {})
        for prompt in ("review the supervise skill", "What is $supervise?", "$supervise-other"):
            self.assertEqual(self.call("UserPromptSubmit", prompt=prompt), {})
            self.assertEqual(self.plan(), {})
        self.assertFalse(list(self.state.iterdir()))
        self.arm()
        self.assertTrue(self.plan())
        self.assertFalse(self.plan(session="another-session"))

    def test_completed_counts_emit_once_without_recording_content(self):
        self.arm()
        self.assertFalse(self.plan(0))
        first = self.plan()
        self.assertIn("additionalContext", first["hookSpecificOutput"])
        self.assertNotIn("private step", json.dumps(first))
        for count in (1, 1, 0):
            self.assertFalse(self.plan(count))
        self.assertTrue(self.plan(2))
        self.assertFalse(self.plan(1))
        self.assertFalse(self.plan(2))
        for saved in self.state.rglob("*"):
            if saved.is_file():
                self.assertEqual(saved.stat().st_size, 0)

    def test_stop_is_advisory_and_subsequent_status_turn_is_inert(self):
        self.arm()
        self.plan()
        self.assertIn("systemMessage", self.call("Stop", stop_hook_active=False))
        self.assertFalse(self.call("Stop", stop_hook_active=True))
        self.assertFalse(self.plan(2))
        self.call("UserPromptSubmit", prompt="Status only, do not continue.", turn="turn-2")
        self.assertFalse(self.plan(2, turn="turn-2"))
        self.assertFalse(self.call("Stop", stop_hook_active=False, turn="turn-2"))
        self.arm(turn="turn-3")
        self.assertTrue(self.plan(turn="turn-3"))

    def test_no_stop_hint_without_stage_and_no_continuation_on_active_stop(self):
        self.arm()
        self.assertFalse(self.call("Stop", stop_hook_active=False))
        self.arm(turn="turn-2")
        self.plan(turn="turn-2")
        self.assertFalse(self.call("Stop", stop_hook_active=True, turn="turn-2"))

    def test_unknown_events_and_malformed_plan_do_not_trigger(self):
        self.arm()
        for value in (None, {}, [], [{"status": "completed"}], [{"status": []}, {}]):
            with self.subTest(value=value):
                self.assertFalse(self.call(
                    "PostToolUse", tool_name="update_plan", tool_response="Plan updated",
                    tool_input={"plan": value},
                ))
        self.assertFalse(self.call("PostToolUse", tool_name="Bash", tool_input={}))
        self.assertFalse(self.call("SubagentStop", stop_hook_active=False))
        self.assertFalse(self.call("Interrupt"))
        self.assertFalse(self.call("PostToolUse", session="../outside", tool_name="update_plan"))
        self.assertFalse(self.call("Stop", stop_hook_active=False))

    def test_example_registers_only_documented_advisory_entrypoints(self):
        config = json.loads((RESOURCES / "codex-hooks.json").read_text(encoding="utf-8"))
        self.assertEqual(set(config["hooks"]), {"UserPromptSubmit", "PostToolUse", "Stop"})
        self.assertEqual(config["hooks"]["PostToolUse"][0]["matcher"], "^update_plan$")
        for groups in config["hooks"].values():
            for handler in groups[0]["hooks"]:
                self.assertEqual(handler["type"], "command")
                self.assertIn("codex-hook.py", handler["command"])
                self.assertIn("--state-dir", handler["command"])


if __name__ == "__main__":
    unittest.main()
