"""Copilot CLI projection: persisted id, alias, COPILOT_HOME, and instructions."""

import contextlib
import io
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

if __package__:
    from . import standalone_fixture as fixture
else:
    import standalone_fixture as fixture
from omh import transactions, targets


st = fixture.st


class CopilotHarnessTests(fixture.StandaloneFixture):
    def setUp(self):
        super().setUp()
        self.user_home = Path(os.environ["HOME"])
        profile = patch.dict(os.environ, {"USERPROFILE": str(self.user_home)}, clear=False)
        profile.start()
        self.addCleanup(profile.stop)
        os.environ.pop("COPILOT_HOME", None)

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = st.main(["--source", str(self.source), "--home", str(self.home), *argv])
            except SystemExit as stopped:
                code = stopped.code if isinstance(stopped.code, int) else 1
        return code, out.getvalue(), err.getvalue()

    def install(self, *argv):
        return self.run_cli(
            "install",
            *argv,
            "--python",
            sys.executable,
            "--external-venv",
            self.prepared["root"],
            "--offline",
            "--json",
        )

    def indexed_harnesses(self):
        indexed = json.loads((self.home / targets.TARGETS_FILE).read_bytes())
        return {item["harness"] for item in indexed.values()}

    def test_source_aliases_persist_copilot(self):
        instructions = (self.source / "agents" / "global-instructions.md").read_bytes()
        root = self.user_home / ".copilot"
        for spelling in ("copilot", "copilot-cli", "vscode", "copilot-desktop"):
            code, out, err = self.install("--harness", spelling)
            self.assertEqual(code, 0, out + err)
            self.assertEqual((root / "copilot-instructions.md").read_bytes(), instructions)
            self.assertTrue((root / "skills" / "example" / "SKILL.md").is_file())
            self.assertFalse((root / "AGENTS.md").exists())
            self.assertEqual(self.indexed_harnesses(), {"copilot"})
            code, out, err = self.run_cli("uninstall", spelling, "--json")
            self.assertEqual(code, 0, out + err)
            self.assertFalse((root / "copilot-instructions.md").exists())
            self.assertFalse((root / "skills" / "example").exists())
            self.assertFalse((self.home / targets.TARGETS_FILE).exists())

    def test_stored_copilot_cli_id_is_read_as_copilot(self):
        code, out, err = self.install("vscode")
        self.assertEqual(code, 0, out + err)
        path = self.home / targets.TARGETS_FILE
        indexed = json.loads(path.read_bytes())
        for item in indexed.values():
            item["harness"] = "copilot-cli"
        path.write_bytes(json.dumps(indexed).encode())
        code, out, err = self.run_cli("status", "vscode", "--json")
        self.assertEqual(code, 0, out + err)
        self.assertEqual({item["harness"] for item in json.loads(out)["targets"]}, {"copilot"})
        self.assertEqual(
            {item["harness"] for item in json.loads(path.read_bytes()).values()}, {"copilot-cli"}
        )
        code, out, err = self.run_cli(
            "refresh",
            "--harness",
            "copilot-desktop",
            "--python",
            sys.executable,
            "--external-venv",
            self.prepared["root"],
            "--offline",
            "--json",
        )
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.indexed_harnesses(), {"copilot"})

    def test_absolute_copilot_home_replaces_the_config_root(self):
        root = self.root / "cli-home"
        os.environ["COPILOT_HOME"] = str(root)
        code, out, err = self.install("--harness", "copilot-cli")
        self.assertEqual(code, 0, out + err)
        instructions = (self.source / "agents" / "global-instructions.md").read_bytes()
        self.assertEqual((root / "copilot-instructions.md").read_bytes(), instructions)
        self.assertTrue((root / "skills" / "example" / "SKILL.md").is_file())
        self.assertFalse((root / ".copilot").exists())
        self.assertFalse((self.user_home / ".copilot").exists())
        code, out, err = self.run_cli("uninstall", "--harness", "copilot", "--json")
        self.assertEqual(code, 0, out + err)
        self.assertFalse((root / "copilot-instructions.md").exists())
        self.assertFalse((root / "skills" / "example").exists())

    def test_relative_copilot_home_is_rejected(self):
        os.environ["COPILOT_HOME"] = "relative/copilot"
        code, out, err = self.install("--harness", "copilot")
        self.assertEqual(code, 1, out + err)
        self.assertEqual(json.loads(err)["error"]["code"], "HARNESS_RUNTIME_SPEC")
        self.assertFalse((self.home / targets.TARGETS_FILE).exists())

    def test_parent_segment_in_copilot_home_is_rejected(self):
        os.environ["COPILOT_HOME"] = str(self.root / "cli-home" / ".." / "elsewhere")
        code, out, err = self.install("--harness", "copilot-cli")
        self.assertEqual(code, 1, out + err)
        self.assertEqual(json.loads(err)["error"]["code"], "HARNESS_RUNTIME_SPEC")

    def test_unowned_instructions_conflict_before_skill_writes(self):
        root = self.user_home / ".copilot"
        root.mkdir(parents=True)
        (root / "copilot-instructions.md").write_bytes(b"user rules\n")
        code, out, err = self.install("--harness", "copilot-cli")
        self.assertEqual(code, 1, out + err)
        self.assertEqual(json.loads(err)["error"]["code"], "HARNESS_CONFLICT")
        self.assertEqual((root / "copilot-instructions.md").read_bytes(), b"user rules\n")
        self.assertFalse((root / "skills" / "example").exists())
        self.assertFalse((root / transactions.OWNER).exists())
