"""Windows PATH opt-in uses an isolated registry adapter, never the real PATH."""

import json
import os
import shutil
import unittest
from uuid import uuid4
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import standalone_fixture as fixture
else:
    import standalone_fixture as fixture
from omh import windows_path


@unittest.skipUnless(os.name == "nt", "Windows registry API")
class WindowsPathTests(fixture.StandaloneFixture):
    def setUp(self):
        super().setUp()
        import winreg

        self.registry = winreg
        # Use a disposable real registry key, not HKCU/Environment, and suppress
        # broadcasting a change to the user's desktop.
        name = "Software\\OMH-path-test-" + uuid4().hex
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, name):
            pass
        self.addCleanup(winreg.DeleteKey, winreg.HKEY_CURRENT_USER, name)
        key_patch = patch.object(windows_path, "ENVIRONMENT_KEY", name)
        key_patch.start()
        self.addCleanup(key_patch.stop)
        self.name = name
        notify_patch = patch.object(windows_path, "notify", return_value=True)
        self.notify = notify_patch.start()
        self.addCleanup(notify_patch.stop)

    def set_path(self, text, kind):
        r = self.registry
        with r.OpenKey(r.HKEY_CURRENT_USER, self.name, 0, r.KEY_SET_VALUE) as key:
            r.SetValueEx(key, "Path", 0, kind, text)

    def get_path(self):
        r = self.registry
        with r.OpenKey(r.HKEY_CURRENT_USER, self.name) as key:
            return windows_path.read_path(key, r)

    def test_opt_in_preserves_registry_type_entries_and_process_path(self):
        r = self.registry
        directory = Path.home() / ".local/bin"
        old = r'%USERPROFILE%\tools;C:\Existing'
        self.set_path(old, r.REG_EXPAND_SZ)
        before = os.environ.get("PATH")
        code, value = self.call("install")
        self.assertEqual(code, 0, value)
        self.assertEqual(self.get_path(), (old, r.REG_EXPAND_SZ))
        self.notify.assert_not_called()
        code, value = self.call("refresh", "--add-to-path", "user")
        self.assertEqual(code, 0, value)
        self.assertEqual(value["launcher"]["pathAction"], "appended")
        self.assertEqual(value["launcher"]["pathScope"], "user")
        self.assertEqual(self.get_path(), (old + ";" + str(directory), r.REG_EXPAND_SZ))
        code, value = self.call("refresh", "--add-to-path", "user")
        self.assertEqual(code, 0, value)
        self.assertEqual(value["launcher"]["pathAction"], "unchanged")
        self.notify.assert_called_once()
        code, value = self.call("uninstall")
        self.assertEqual(code, 0, value)
        self.assertEqual(self.run_cli("self", "uninstall")[0], 0)
        self.assertEqual(self.get_path(), (old + ";" + str(directory), r.REG_EXPAND_SZ))
        self.assertEqual(os.environ.get("PATH"), before)

    def test_existing_expanded_entry_is_not_rewritten(self):
        r = self.registry
        raw = r'%USERPROFILE%\.LOCAL\BIN\;C:\Other'
        self.set_path(raw, r.REG_EXPAND_SZ)
        code, value = self.call("install", "--add-to-path", "user")
        self.assertEqual(code, 0, value)
        self.assertEqual(value["launcher"]["pathAction"], "unchanged")
        self.assertEqual(self.get_path(), (raw, r.REG_EXPAND_SZ))
        self.notify.assert_not_called()

    def test_invalid_or_unwritable_path_fails_before_projection(self):
        r = self.registry
        self.set_path(1, r.REG_DWORD)
        code, value = self.call("install", "--add-to-path", "user")
        self.assertEqual(code, 1, value)
        self.assertEqual(value["error"]["code"], "OMH_ENVIRONMENT_INVALID")
        self.assertFalse(self.skills.exists())
        self.set_path("C:\\Other", r.REG_SZ)
        code, value = self.call("install", "--add-to-path", "user",
                                "--bin-dir", str(self.root / "bad;directory"))
        self.assertEqual(code, 1, value)
        self.assertEqual(value["error"]["code"], "OMH_PATH_INVALID")
        self.assertFalse(self.skills.exists())
        with patch.object(windows_path, "preflight", side_effect=PermissionError("denied")):
            code, value = self.call("install", "--add-to-path", "user")
        self.assertEqual(code, 1, value)
        self.assertFalse(self.skills.exists())

    def test_custom_directory_and_shadowing_are_reported(self):
        directory = self.root / "custom bin \u7a7a\u95f4"
        code, value = self.call("install", "--bin-dir", str(directory),
                                "--add-to-path", "user")
        self.assertEqual(code, 0, value)
        self.assertEqual(self.get_path(), (str(directory), self.registry.REG_SZ))
        other = self.root / "other bin"
        other.mkdir()
        (other / "omh.cmd").write_bytes(b"@echo off\r\n")
        with patch.dict(os.environ, PATH=os.pathsep.join((str(other), str(directory)))):
            code, value = self.call_overview()
            self.assertEqual(code, 0, value)
            self.assertFalse(value["launcher"]["onPath"])
            self.assertEqual(Path(value["launcher"]["shadowedBy"]), other / "omh.cmd")
        with patch.dict(os.environ, PATH=str(directory)):
            code, value = self.call_overview()
            self.assertEqual(code, 0, value)
            self.assertTrue(value["launcher"]["onPath"])


    def test_bootstrap_opt_in_only_once_with_two_targets(self):
        program = shutil.which("powershell")
        argv = [program, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                str(fixture.ROOT / "install.ps1"), "-AddToPath"]
        work, home, user_home, git, pinned, installer, env = self.bootstrap_installer_fixture(argv)
        # The isolated release uses the same registry implementation, with a
        # different key and no desktop broadcast. Nothing writes real user PATH.
        module = work / "omh/windows_path.py"
        original = module.read_text(encoding="utf-8")
        self.assertIn('ENVIRONMENT_KEY = "Environment"', original)
        self.assertIn("return bool(send(", original)
        source = original.replace(
            'ENVIRONMENT_KEY = "Environment"', "ENVIRONMENT_KEY = " + repr(self.name)
        ).replace("return bool(send(", "return True\n    return bool(send(")
        self.assertNotIn('ENVIRONMENT_KEY = "Environment"', source)
        module.write_text(source, encoding="utf-8")
        git("add", "-A")
        git("commit", "-m", "isolate registry")
        git("tag", "v0.2.0")
        git("push", "--quiet", env["OMH_REPO"], "refs/tags/v0.2.0")
        result = installer(OMH_VERSION="v0.2.0", OMH_REF_URL=str(pinned("v0.2.0")),
                           OMH_HARNESS="codex,claude")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stderr.count("User PATH entry appended."), 1)
        self.assertEqual(self.get_path(), (str(user_home / ".local/bin"), self.registry.REG_SZ))
        self.assertEqual(len(json.loads((home / "targets.json").read_bytes())), 2)

    def test_process_path_excludes_cwd_and_reports_notification_failure(self):
        from omh import shell_path

        with patch.object(windows_path, "notify", return_value=False):
            code, value = self.call("install", "--add-to-path", "user")
        self.assertEqual(code, 0, value)
        self.assertFalse(value["launcher"]["environmentNotified"])
        shim = Path(value["launcher"]["path"])
        old = Path.cwd()
        try:
            os.chdir(shim.parent)
            with patch.dict(os.environ, PATH=""):
                self.assertFalse(shell_path.visibility(shim)["onPath"])
        finally:
            os.chdir(old)