"""Read-only CLI views reuse the source catalog, target receipt and planned changes."""

import json
import shutil
from pathlib import Path

if __package__:
    from . import standalone_fixture as fixture
else:
    import standalone_fixture as fixture


class ManagerInspectionTests(fixture.StandaloneFixture):
    def test_catalog_groups_source_skills_and_uses_frontmatter_names(self):
        path = self.source / "plugins/workflow/skills/example/SKILL.md"
        path.write_text(
            '---\nname: demo # public\ndescription: "Inspect: #demo" # note\n---\ndescription: ignored\n',
            encoding="utf-8",
        )
        code, out, err = self.run_cli("list", "--json")
        self.assertEqual((code, err), (0, ""))
        (package,) = json.loads(out)["packages"]
        self.assertEqual(package["name"], "workflow")
        self.assertEqual(
            package["skills"],
            [{"name": "demo", "directory": "example", "description": "Inspect: #demo"}],
        )
        for key in ("demo", "workflow:demo"):
            code, out, err = self.run_cli("list", key)
            self.assertEqual(code, 0, err)
            self.assertIn("Inspect: #demo", out)
        for value in ("Inspect#1 # note", "'Inspect#1' # note"):
            path.write_text(f"---\nname: demo\ndescription: {value}\n---\n", encoding="utf-8")
            code, out, err = self.run_cli("list", "--json")
            self.assertEqual(code, 0, err)
            self.assertEqual(
                json.loads(out)["packages"][0]["skills"][0]["description"], "Inspect#1"
            )
        code, out, err = self.run_cli("list", "other:demo", "--json")
        self.assertEqual((code, out), (1, ""))
        self.assertEqual(json.loads(err)["error"]["code"], "OMH_SKILL_NOT_FOUND")
        path.write_text("---\nname: demo\n---\ndescription: body\n", encoding="utf-8")
        code, out, err = self.run_cli("list", "--json")
        self.assertEqual((code, out), (1, ""))
        self.assertEqual(json.loads(err)["error"]["code"], "OMH_CONTENT_INVALID")
        self.assertFalse(self.home.exists())
        self.assertFalse(Path.home().exists())

    def test_status_distinguishes_checkout_version_from_owned_skills(self):
        self.skills = self.skills.with_name("custom skills")
        self.install()
        (self.source / "VERSION").write_text("2.3.4\n", encoding="utf-8")
        shutil.copytree(self.skills / "example", self.skills / "unowned")
        shutil.copytree(self.skills / "example", self.skills / "another-unowned")
        (self.skills / "example/SKILL.md").unlink()
        code, result = self.call_overview()
        self.assertEqual(code, 1)
        self.assertEqual(result["source"], {"version": "2.3.4", "path": str(self.source)})
        self.assertEqual(
            result["managerVersion"], (fixture.ROOT / "VERSION").read_text(encoding="utf-8").strip()
        )
        (target,) = result["targets"]
        self.assertEqual(target["skills"], 1)
        self.assertEqual(target["modified"], {"custom skills/example/SKILL.md": "missing"})
        self.assertFalse((self.skills / "example/SKILL.md").exists())

    def test_plan_reports_file_operations_by_owner_without_mutating(self):
        self.skills = self.skills.with_name("custom skills")
        package = self.source / "plugins/workflow"
        self.install()
        (package / "scripts").mkdir()
        (package / "scripts/common.py").write_text("pass\n", encoding="utf-8")
        example = package / "skills/example"
        (example / "scripts/helper.py").unlink()
        (example / "readme.md").write_text("new\n", encoding="utf-8")
        (example / "SKILL.md").write_text("changed\n", encoding="utf-8")
        (self.source / "agents/global-instructions.md").write_text("updated\n", encoding="utf-8")
        code, plan = self.call("plan", "--operation", "refresh")
        self.assertEqual(code, 0, plan)
        self.assertIn("custom skills/example/readme.md", plan["changes"])
        counts = {
            (row["kind"], row["name"]): (row["add"], row["update"], row["remove"])
            for row in plan["summary"]
        }
        self.assertEqual(
            counts,
            {
                ("skill", "example"): (1, 1, 1),
                ("instructions", "AGENTS.md"): (0, 1, 0),
                ("support", ".omh-support"): (1, 0, 0),
                ("receipt", ".omh-owner.json"): (0, 1, 0),
            },
        )
        code, out, err = self.run_cli(
            "plan", "--operation", "uninstall", "--skills-root", str(self.skills)
        )
        self.assertEqual(code, 0, err)
        self.assertIn("runtime .omh-runtime: remove", out)
        self.assertIn("skill example: remove 2", out)
        self.assertEqual(self.call("status")[0], 0)

    def test_plan_distinguishes_reserved_directory_names_from_owned_skill_slots(self):
        support = self.source / "plugins/workflow/scripts"
        support.mkdir()
        (support / "common.py").write_text("pass\n", encoding="utf-8")
        for name in (".omh-support", ".omh-runtime"):
            with self.subTest(root=name):
                root = self.root / name.lstrip(".")
                skills = root / name
                flags = ("--skills-root", str(skills))
                code, plan = self.call("plan", *flags)
                self.assertEqual(code, 0, plan)
                self.assertIn(f"{name}/example/SKILL.md", plan["changes"])
                self.assertIn(
                    dict(kind="skill", name="example", add=2, update=0, remove=0),
                    plan["summary"],
                )
                groups = {(row["kind"], row["name"]): row for row in plan["summary"]}
                self.assertIn(("runtime", ".omh-runtime"), groups)
                self.assertEqual(groups["support", ".omh-support"]["add"], 1)
                code, out, err = self.run_cli(
                    "install", *flags, "--external-venv", self.prepared["root"], "--offline"
                )
                self.assertEqual(code, 0, out + err)
                before = fixture.environment_snapshot(root)
                code, plan = self.call("plan", *flags, "--operation", "uninstall")
                self.assertEqual(code, 0, plan)
                self.assertIn(
                    dict(kind="skill", name="example", add=0, update=0, remove=2),
                    plan["summary"],
                )
                self.assertEqual(fixture.environment_snapshot(root), before)
