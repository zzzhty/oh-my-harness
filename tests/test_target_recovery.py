import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import standalone_fixture as fixture
else:
    import standalone_fixture as fixture
from omh import transactions

ROOT = fixture.ROOT
HELPER = fixture.HELPER
rt = fixture.rt
st = fixture.st
environment_snapshot = fixture.environment_snapshot


class TargetRecoveryTests(fixture.StandaloneFixture):
    def test_repeat_refresh_uninstall_and_external_environment_preservation(self):
        before = environment_snapshot(Path(self.prepared["root"]))
        self.install()
        self.assertEqual(self.call("install")[1]["changed"], 0)
        self.assertEqual(self.call("plan")[1]["changes"], [])
        authored = self.source / "plugins/workflow/skills/example/SKILL.md"
        authored.write_text(authored.read_text(encoding="utf-8") + "Updated\n", encoding="utf-8")
        self.assertEqual(self.call("refresh")[0], 0)
        self.assertIn("Updated", (self.skills / "example/SKILL.md").read_text(encoding="utf-8"))
        self.assertEqual(self.call("uninstall")[0], 0)
        self.assertEqual(self.call("uninstall")[1]["changed"], 0)
        self.assertFalse((self.skills.parent / transactions.OWNER).exists())
        self.assertFalse((self.skills / "example").exists())
        self.assertEqual(environment_snapshot(Path(self.prepared["root"])), before)

    def test_refresh_removes_obsolete_directories_and_remains_idempotent(self):
        nested = self.source / "plugins/workflow/skills/example/old/nested"
        nested.mkdir(parents=True)
        (nested / "resource.txt").write_text("old", encoding="utf-8")
        self.install()
        shutil.rmtree(self.source / "plugins/workflow/skills/example/old")
        self.assertEqual(self.call("refresh")[0], 0)
        self.assertFalse((self.skills / "example/old").exists())
        self.assertEqual(self.call("plan")[1]["changes"], [])
        self.assertEqual(self.call("refresh")[1]["changed"], 0)

    def test_user_modified_managed_file_is_protected(self):
        self.install()
        path = self.skills / "example/SKILL.md"
        path.write_text("user edit", encoding="utf-8")
        for operation in ("refresh", "uninstall"):
            code, result = self.call(operation)
            self.assertEqual(code, 1, result)
            self.assertEqual(result["error"]["code"], "HARNESS_CONFLICT")
            self.assertEqual(path.read_text(encoding="utf-8"), "user edit")

    def test_matching_bytes_do_not_establish_ownership(self):
        self.install()
        name = "example/local.txt"
        target = self.skills / name
        source = self.source / "plugins/workflow/skills" / name
        target.write_bytes(b"local")
        source.write_bytes(b"local")
        code, result = self.call("refresh")
        self.assertEqual(code, 1)
        self.assertEqual(result["error"]["code"], "HARNESS_CONFLICT")
        self.assertEqual(self.call("uninstall")[0], 0)
        self.assertEqual(target.read_bytes(), b"local")

    def test_missing_files_are_restored_and_unrelated_content_is_preserved(self):
        self.install()
        path = self.skills / "example/SKILL.md"
        original = path.read_bytes()
        path.unlink()
        user_file = self.skills / "example/user.txt"
        user_file.write_text("user", encoding="utf-8")
        user_dir = self.skills / "example/user empty"
        user_dir.mkdir()
        self.assertEqual(
            self.call("status")[1]["targets"][0]["modified"]["skills/example/SKILL.md"], "missing"
        )
        with patch.object(st, "plan", wraps=st.plan) as planned:
            self.assertEqual(self.call("refresh")[0], 0)
            self.assertEqual(planned.call_count, 1)
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(self.call("uninstall")[0], 0)
        self.assertEqual(user_file.read_text(encoding="utf-8"), "user")
        self.assertTrue(user_dir.is_dir())
        self.assertFalse(path.exists())

    def test_refresh_can_install_an_absent_target_within_manager_home(self):
        self.home = self.root / "manager"
        self.skills = self.home / "clients/codex/skills"
        self.assertEqual(self.call("refresh")[0], 0)
        self.assertTrue((self.skills / "example/SKILL.md").is_file())

    def test_existing_mixed_directory_accepts_nonconflicting_managed_files(self):
        user_file = self.skills / "example/my notes.txt"
        user_file.parent.mkdir(parents=True)
        user_file.write_text("user notes", encoding="utf-8")
        self.install()
        self.assertEqual(self.call("uninstall")[0], 0)
        self.assertEqual(user_file.read_text(encoding="utf-8"), "user notes")

    def test_hardlinked_files_do_not_require_in_place_writes(self):
        self.install()
        path = self.skills / "example/SKILL.md"
        original = path.read_bytes()
        user_copy = self.root / "user copy"
        os.link(path, user_copy)
        authored = self.source / "plugins/workflow/skills/example/SKILL.md"
        authored.write_bytes(original + b"Updated\n")
        self.assertEqual(self.call("refresh")[0], 0)
        self.assertEqual(user_copy.read_bytes(), original)
        self.assertEqual(path.read_bytes(), original + b"Updated\n")

    def test_other_manager_owner_cannot_be_taken_over(self):
        self.skills.parent.mkdir(parents=True)
        for owner in ("foreign", "omh"):
            (self.skills.parent / transactions.OWNER).write_text(
                json.dumps(
                    dict(
                        schemaVersion=1,
                        owner=owner,
                        manager=str(self.root / "other"),
                        target=str(self.skills.parent),
                    )
                ),
                encoding="utf-8",
            )
            self.assertEqual(self.call("install")[1]["error"]["code"], "HARNESS_OWNER_CONFLICT")
            self.assertFalse(self.home.exists())

    def test_receipt_and_path_validation_report_specific_codes(self):
        self.skills.parent.mkdir(parents=True)
        (self.skills.parent / transactions.OWNER).write_text(
            json.dumps(
                dict(
                    schemaVersion=2,
                    owner="omh",
                    manager=str(self.home),
                    target=str(self.skills.parent),
                )
            ),
            encoding="utf-8",
        )
        code, result = self.call("install")
        self.assertEqual(code, 1)
        self.assertEqual(result["error"]["code"], "OMH_RECEIPT_INVALID")
        self.assertEqual(result["error"]["message"], "Unsupported receipt")
        nested = self.skills.parent / "nested home"
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = st.main(
                [
                    "install",
                    "--source",
                    str(self.source),
                    "--home",
                    str(nested),
                    "--skills-root",
                    str(self.skills),
                    "--json",
                ]
            )
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(err.getvalue())["error"]["code"], "OMH_PATH_INVALID")

    def test_inert_native_cache_is_not_an_owner_but_native_installation_is(self):
        native = self.skills.parent / "plugins/cache/oh-my-harness/workflow"
        native.mkdir(parents=True)
        (native / "cached.txt").write_text("inert cache", encoding="utf-8")
        (self.skills.parent / "config.toml").write_text(
            '[marketplaces.oh-my-harness]\nsource_type = "local"\nsource = "cache"\n',
            encoding="utf-8",
        )
        self.install()
        self.assertEqual(self.call("uninstall")[0], 0)
        self.assertEqual((native / "cached.txt").read_text(encoding="utf-8"), "inert cache")
        config = self.skills.parent / "config.toml"
        config.write_text('[plugins."workflow@oh-my-harness"]\nenabled = true\n', encoding="utf-8")
        self.assertEqual(self.call("install")[1]["error"]["code"], "HARNESS_OWNER_CONFLICT")
        self.assertFalse((self.skills.parent / transactions.OWNER).exists())

    def test_unrelated_invalid_client_config_does_not_block_skill_projection(self):
        self.skills.parent.mkdir(parents=True)
        config = self.skills.parent / "config.toml"
        config.write_text("unrelated malformed = [", encoding="utf-8")
        self.install()
        self.assertEqual(config.read_text(encoding="utf-8"), "unrelated malformed = [")

    def test_user_files_outside_owned_slots_survive(self):
        self.skills.parent.mkdir(parents=True)
        unrelated = self.skills.parent / "settings.json"
        unrelated.write_text("user", encoding="utf-8")
        self.install()
        self.assertEqual(self.call("uninstall")[0], 0)
        self.assertEqual(unrelated.read_text(encoding="utf-8"), "user")

    def test_runtime_only_prepare_has_no_target_or_installed_receipt(self):
        code, value = self.call("prepare")
        self.assertEqual(code, 0, value)
        self.assertFalse(self.skills.parent.exists())
        self.assertFalse((self.home / "installed.json").exists())

    def test_shared_target_lock_refuses_competing_process(self):
        with rt.lock(self.skills.parent / st.LOCK):
            result = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-m",
                    "omh",
                    "install",
                    "--source",
                    str(self.source),
                    "--home",
                    str(self.home),
                    "--skills-root",
                    str(self.skills),
                    "--python",
                    sys.executable,
                    "--external-venv",
                    self.prepared["root"],
                    "--offline",
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=30,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stderr)["error"]["code"], "HARNESS_RUNTIME_BUSY")
            self.assertEqual(result.stdout, "")
            self.assertFalse(self.home.exists())

    def test_failed_first_install_recovers_and_can_retry(self):
        original = rt.atomic
        failed = False

        def injected(path, content):
            nonlocal failed
            if path == self.skills.parent / transactions.OWNER and not failed:
                failed = True
                raise OSError("injected receipt write failure")
            return original(path, content)

        with patch.object(rt, "atomic", side_effect=injected):
            self.assertEqual(self.call("install")[0], 1)
        self.assertFalse((self.skills / "example").exists())
        self.assertFalse((self.skills.parent / ".omh-runtime").exists())
        self.install()

    def test_hard_interruption_rollback_and_post_crash_edit_protection(self):
        self.install()
        old = transactions.tree(self.skills)
        (self.source / "plugins/workflow/skills/example/scripts/helper.py").write_text(
            HELPER + "# new revision\n", encoding="utf-8"
        )
        program = """import os,sys\nfrom pathlib import Path\nfrom omh import standalone as st, transactions\noriginal=st.rt.atomic\ndef interrupt(path,content):\n    if path.name==transactions.OWNER: os._exit(71)\n    return original(path,content)\nst.rt.atomic=interrupt\nst.main(sys.argv[1:])\n"""
        args = [
            "refresh",
            "--source",
            str(self.source),
            "--home",
            str(self.home),
            "--skills-root",
            str(self.skills),
            "--python",
            sys.executable,
            "--external-venv",
            self.prepared["root"],
            "--offline",
        ]
        result = subprocess.run(
            [sys.executable, "-B", "-c", program, *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=30,
            encoding="utf-8",
        )
        self.assertEqual(result.returncode, 71, result.stdout + result.stderr)
        helper = self.skills / "example/scripts/helper.py"
        new = helper.read_bytes()
        helper.write_text("post crash user edit", encoding="utf-8")
        self.assertEqual(self.call("recover")[1]["error"]["code"], "HARNESS_RECOVERY_CONFLICT")
        self.assertEqual(helper.read_text(encoding="utf-8"), "post crash user edit")
        helper.write_bytes(new)
        self.assertEqual(self.call("recover")[0], 0)
        self.assertEqual(transactions.tree(self.skills), old)
        self.assertEqual(self.call("refresh")[0], 0)

    def test_committed_recovery_does_not_reject_later_user_edits(self):
        self.install()
        authored = self.source / "plugins/workflow/skills/example/SKILL.md"
        authored.write_text(authored.read_text(encoding="utf-8") + "Updated\n", encoding="utf-8")
        journal = transactions.journal_path(self.home, self.skills.parent)
        original = Path.unlink

        def interrupted_cleanup(path, *args, **kwargs):
            if path == journal:
                raise OSError("injected after commit")
            return original(path, *args, **kwargs)

        with patch.object(Path, "unlink", interrupted_cleanup):
            self.assertEqual(self.call("refresh")[0], 1)
        self.assertTrue(json.loads(journal.read_bytes())["committed"])
        installed = self.skills / "example/SKILL.md"
        installed.write_text("later user edit", encoding="utf-8")
        self.assertEqual(self.call("recover")[0], 0)
        self.assertEqual(installed.read_text(encoding="utf-8"), "later user edit")
        self.assertFalse(journal.exists())

    @unittest.skipUnless(os.name == "posix", "POSIX cleanup replacement fixture")
    def test_committed_cleanup_preserves_linked_or_file_replacement_paths(self):
        for kind in ("symlink", "file"):
            with self.subTest(kind=kind):
                nested = self.source / "plugins/workflow/skills/example/old"
                nested.mkdir(exist_ok=True)
                (nested / "resource.txt").write_text("old", encoding="utf-8")
                self.install()
                journal = transactions.journal_path(self.home, self.skills.parent)
                original = Path.unlink

                def interrupted_cleanup(path, *args, journal=journal, original=original, **kwargs):
                    if path == journal:
                        raise OSError("injected after commit")
                    return original(path, *args, **kwargs)

                with patch.object(Path, "unlink", interrupted_cleanup):
                    self.assertEqual(self.call("uninstall")[0], 1)
                installed = self.skills / "example"
                outside = self.root / ("user directory " + kind)
                (outside / "old").mkdir(parents=True)
                if kind == "symlink":
                    installed.symlink_to(outside, target_is_directory=True)
                else:
                    installed.write_text("user file", encoding="utf-8")
                self.assertEqual(self.call("recover")[0], 0)
                self.assertTrue((outside / "old").is_dir())
                if kind == "symlink":
                    self.assertTrue(installed.is_symlink())
                else:
                    self.assertEqual(installed.read_text(encoding="utf-8"), "user file")
                installed.unlink()

    @unittest.skipUnless(os.name == "posix", "POSIX symlink fixture")
    def test_linked_target_and_source_fail_before_writes(self):
        actual = self.root / "elsewhere"
        actual.mkdir()
        self.skills.parent.symlink_to(actual, target_is_directory=True)
        self.assertEqual(self.call("install")[0], 1)
        self.assertEqual(self.call("install")[1]["error"]["code"], "HARNESS_RUNTIME_SPEC")
        self.assertEqual(list(actual.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
