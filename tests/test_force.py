"""Opt-in --force recovery for conflicting managed paths."""

import json
import os
import unittest
from pathlib import Path

if __package__:
    from . import standalone_fixture as fixture
else:
    import standalone_fixture as fixture
from omh import launcher, transactions, windows_launcher


class ForceConflictTests(fixture.StandaloneFixture):
    def occupy_conflicts(self):
        self.skills.parent.mkdir(parents=True)
        instructions = self.skills.parent / "AGENTS.md"
        shadow = self.skills.parent / "AGENTS.override.md"
        drifted = self.skills / "example/SKILL.md"
        unrelated = self.skills / "manual-local-copy/SKILL.md"
        instructions.write_text("unowned instructions\n", encoding="utf-8")
        shadow.write_text("shadow rules\n", encoding="utf-8")
        drifted.parent.mkdir(parents=True)
        drifted.write_text("user skill\n", encoding="utf-8")
        unrelated.parent.mkdir(parents=True)
        unrelated.write_text("keep me\n", encoding="utf-8")
        return instructions, shadow, drifted, unrelated

    def test_default_plan_install_and_refresh_refuse_conflicts(self):
        instructions, shadow, drifted, unrelated = self.occupy_conflicts()
        for command in ("plan", "install"):
            code, result = self.call(command)
            self.assertEqual(code, 1, result)
            self.assertEqual(result["error"]["code"], "HARNESS_CONFLICT")
        self.assertEqual(instructions.read_text(encoding="utf-8"), "unowned instructions\n")
        self.assertEqual(shadow.read_text(encoding="utf-8"), "shadow rules\n")
        self.assertEqual(unrelated.read_text(encoding="utf-8"), "keep me\n")
        instructions.unlink()
        shadow.unlink()
        drifted.unlink()
        self.install()
        drifted.write_text("edited managed skill\n", encoding="utf-8")
        for command in ("plan", "refresh"):
            extra = ("--operation", "refresh") if command == "plan" else ()
            code, result = self.call(command, *extra)
            self.assertEqual(code, 1, result)
            self.assertEqual(result["error"]["code"], "HARNESS_CONFLICT")
        self.assertEqual(drifted.read_text(encoding="utf-8"), "edited managed skill\n")

    def test_force_previews_and_replaces_conflicts_without_touching_unrelated_skills(self):
        instructions, shadow, drifted, unrelated = self.occupy_conflicts()
        code, planned = self.call("plan", "--force")
        self.assertEqual(code, 0, planned)
        self.assertIn("AGENTS.md", planned["changes"])
        self.assertIn("AGENTS.override.md", planned["changes"])
        self.assertIn("skills/example/SKILL.md", planned["changes"])
        self.assertEqual(instructions.read_text(encoding="utf-8"), "unowned instructions\n")
        self.assertTrue(shadow.exists())
        self.assertFalse((self.skills.parent / transactions.OWNER).exists())

        code, result = self.call("install", "--force")
        self.assertEqual(code, 0, result)
        source = self.source / "agents/global-instructions.md"
        self.assertEqual(instructions.read_bytes(), source.read_bytes())
        self.assertFalse(shadow.exists())
        self.assertIn("Example", drifted.read_text(encoding="utf-8"))
        self.assertEqual(unrelated.read_text(encoding="utf-8"), "keep me\n")

        drifted.write_text("edited again\n", encoding="utf-8")
        code, planned = self.call("plan", "--operation", "refresh", "--force")
        self.assertEqual(code, 0, planned)
        self.assertIn("skills/example/SKILL.md", planned["changes"])
        self.assertEqual(drifted.read_text(encoding="utf-8"), "edited again\n")
        self.assertEqual(self.call("refresh", "--force")[0], 0)
        self.assertIn("Example", drifted.read_text(encoding="utf-8"))
        self.assertEqual(unrelated.read_text(encoding="utf-8"), "keep me\n")

    def test_pi_force_removes_each_existing_shadow_once(self):
        root = self.skills.parent
        root.mkdir(parents=True)
        first = root / "CLAUDE.md"
        second = root / "CLAUDE.MD"
        first.write_text("first shadow", encoding="utf-8")
        insensitive = second.exists()
        if not insensitive:
            # Separate directory entries must not be deduplicated even if
            # they have the same file identity.
            second.hardlink_to(first)
        expected = {"CLAUDE.md"} if insensitive else {"CLAUDE.md", "CLAUDE.MD"}
        before = fixture.environment_snapshot(root)
        code, planned = self.call("plan", "--harness", "pi")
        self.assertEqual(code, 1, planned)
        code, planned = self.call("plan", "--harness", "pi", "--force")
        self.assertEqual(code, 0, planned)
        paths = [name for name in planned["changes"] if name.casefold() == "claude.md"]
        self.assertCountEqual(paths, expected)
        self.assertEqual(before, fixture.environment_snapshot(root))
        code, result = self.call("install", "--harness", "pi", "--force")
        self.assertEqual(code, 0, result)
        self.assertFalse(first.exists())
        self.assertFalse(second.exists())

    def test_force_plan_respects_launcher_ownership(self):
        default = launcher.shim_target(None)
        custom = self.root / "custom bin"
        custom_shim = launcher.shim_target(custom)
        candidates = [(default, ()), (custom_shim, ("--bin-dir", str(custom)))]
        if os.name == "nt":
            candidates.extend(
                (windows_launcher.companion(path), options)
                for path, options in tuple(candidates)
            )
        for path, options in candidates:
            with self.subTest(path=path):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("unowned launcher", encoding="utf-8")
                for command in ("plan", "install"):
                    code, result = self.call(command, "--force", *options)
                    self.assertEqual(code, 1, result)
                    self.assertEqual(result["error"]["code"], "HARNESS_CONFLICT")
                    self.assertEqual(path.read_text(encoding="utf-8"), "unowned launcher")
                    self.assertFalse((self.skills.parent / transactions.OWNER).exists())
                path.unlink()
        self.assertEqual(self.call("install", "--bin-dir", str(custom))[0], 0)
        custom_shim.write_text("replaced launcher", encoding="utf-8")
        for command in ("plan", "refresh"):
            options = ("--operation", "refresh") if command == "plan" else ()
            code, result = self.call(command, "--force", *options)
            self.assertEqual(code, 1, result)
            self.assertEqual(result["error"]["code"], "HARNESS_CONFLICT")
        # Target-only removal still works when the launcher is unowned.
        self.assertEqual(self.call("plan", "--operation", "uninstall")[0], 0)
        self.assertEqual(custom_shim.read_text(encoding="utf-8"), "replaced launcher")

    def test_force_keeps_owner_symlink_and_path_guards(self):
        self.skills.parent.mkdir(parents=True)
        (self.skills.parent / transactions.OWNER).write_text(
            json.dumps(
                dict(
                    schemaVersion=1,
                    owner="omh",
                    manager=str(self.root / "other"),
                    target=str(self.skills.parent),
                )
            ),
            encoding="utf-8",
        )
        code, result = self.call("install", "--force")
        self.assertEqual(code, 1, result)
        self.assertEqual(result["error"]["code"], "HARNESS_OWNER_CONFLICT")
        (self.skills.parent / transactions.OWNER).unlink()

        other = self.root / "outside"
        other.mkdir()
        linked = self.root / "linked-target"
        linked.symlink_to(other)
        code, result = self.call("install", "--force", "--skills-root", str(linked / "skills"))
        self.assertEqual(code, 1, result)
        self.assertIn(result["error"]["code"], ("HARNESS_RUNTIME_SPEC", "OMH_PATH_INVALID"))
        self.assertFalse((other / "skills").exists())

        self.install()
        target = self.skills / "example/SKILL.md"
        target.unlink()
        target.symlink_to(self.source / "plugins/workflow/skills/example/SKILL.md")
        code, result = self.call("refresh", "--force")
        self.assertEqual(code, 1, result)
        self.assertTrue(target.is_symlink())
        if os.name != "nt":
            self.assertEqual(
                Path(os.readlink(target)),
                self.source / "plugins/workflow/skills/example/SKILL.md",
            )


if __name__ == "__main__":
    unittest.main()
