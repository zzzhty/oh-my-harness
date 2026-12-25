"""OpenCode uses the ordinary owned standalone projection, not a plugin install."""

import json
import os
import sys
from pathlib import Path

if __package__:
    from . import standalone_fixture as fixture
else:
    import standalone_fixture as fixture


class OpenCodeHarnessTests(fixture.StandaloneFixture):
    def invoke(self, command, *args):
        flags = ("--python", sys.executable, "--external-venv", self.prepared["root"], "--offline")
        return self.run_cli(command, "opencode", *args, *(flags if command in ("install", "refresh") else ()), "--json")

    def test_lifecycle_preserves_native_config_and_other_skills(self):
        root = Path.home() / ".config/opencode"
        other = root / "skills/local/SKILL.md"
        other.parent.mkdir(parents=True)
        other.write_text("local skill", encoding="utf-8")
        config = root / "opencode.jsonc"
        config.write_text('{"model":"custom/example"}', encoding="utf-8")
        original = fixture.environment_snapshot(root)
        code, out, err = self.invoke("plan")
        self.assertEqual(code, 0, out + err)
        self.assertFalse(self.home.exists())
        self.assertEqual(fixture.environment_snapshot(root), original)
        code, out, err = self.invoke("install")
        self.assertEqual(code, 0, out + err)
        self.assertTrue((root / "AGENTS.md").is_file())
        self.assertTrue((root / "skills/example/scripts/helper.py").is_file())
        self.assertTrue((root / ".omh-runtime" / ("run.ps1" if os.name == "nt" else "run.sh")).is_file())
        code, out, err = self.invoke("status")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(json.loads(out)["targets"][0]["harness"], "opencode")
        code, out, err = self.invoke("refresh")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(json.loads(out)["changed"], 0)
        managed = root / "skills/example/SKILL.md"
        managed.write_text("edited by user", encoding="utf-8")
        code, out, err = self.invoke("refresh")
        self.assertNotEqual(code, 0, out + err)
        self.assertEqual(json.loads(err)["error"]["code"], "HARNESS_CONFLICT")
        self.assertEqual(managed.read_text(encoding="utf-8"), "edited by user")
        managed.write_bytes((self.source / "plugins/workflow/skills/example/SKILL.md").read_bytes())
        code, out, err = self.invoke("uninstall")
        self.assertEqual(code, 0, out + err)
        remaining = fixture.environment_snapshot(root)
        remaining.pop(".omh-owner.lock", None)
        self.assertEqual(remaining, original)

    def test_config_root_precedence_and_conflict(self):
        xdg = self.root / "xdg config"
        explicit = self.root / "custom config"
        os.environ["XDG_CONFIG_HOME"] = str(xdg)
        code, out, err = self.invoke("install")
        self.assertEqual(code, 0, out + err)
        self.assertTrue((xdg / "opencode/AGENTS.md").is_file())
        os.environ["OPENCODE_CONFIG_DIR"] = str(explicit)
        explicit.mkdir()
        rules = explicit / "AGENTS.md"
        rules.write_text("user guidance", encoding="utf-8")
        code, out, err = self.invoke("install")
        self.assertNotEqual(code, 0, out + err)
        self.assertEqual(json.loads(err)["error"]["code"], "HARNESS_CONFLICT")
        self.assertEqual(rules.read_text(encoding="utf-8"), "user guidance")
        rules.unlink()
        code, out, err = self.invoke("install")
        self.assertEqual(code, 0, out + err)
        self.assertTrue(rules.is_file())
        self.assertFalse((Path.home() / ".config/opencode").exists())
        # An environment-default target is discoverable independently of its index.
        (self.home / "targets.json").unlink()
        code, out, err = self.invoke("status")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(json.loads(out)["targets"][0]["target"], str(explicit))
        os.environ["OPENCODE_CONFIG_DIR"] = "relative"
        code, out, err = self.invoke("plan")
        self.assertNotEqual(code, 0, out + err)
        self.assertEqual(json.loads(err)["error"]["code"], "HARNESS_RUNTIME_SPEC")
