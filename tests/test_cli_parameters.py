"""Harness ID resolution and uninstall launcher retention."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

if __package__:
    from . import standalone_fixture as fixture
else:
    import standalone_fixture as fixture
from omh import transactions, targets, launcher


st = fixture.st


class CliParameterTests(fixture.StandaloneFixture):
    def setUp(self):
        super().setUp()
        # Windows Path.home() follows USERPROFILE. Keep it on the fixture home.
        self.user_home = Path(os.environ["HOME"])
        profile = patch.dict(os.environ, {"USERPROFILE": str(self.user_home)})
        profile.start()
        self.addCleanup(profile.stop)

    def install_named(self, *argv):
        code, out, err = self.run_cli(
            "install",
            *argv,
            "--python",
            sys.executable,
            "--external-venv",
            self.prepared["root"],
            "--offline",
            "--json",
        )
        self.assertEqual(code, 0, out + err)
        return json.loads(out)

    def test_pi_agent_id_and_antigravity_have_independent_targets(self):
        pi = self.user_home / ".pi/agent"
        antigravity = self.user_home / ".gemini/config"
        self.install_named("--harness", "pi-agent")
        self.install_named("antigravity")
        for root, filename in ((pi, "AGENTS.md"), (antigravity, "GEMINI.md")):
            self.assertTrue((root / filename).is_file())
            self.assertTrue((root / "skills/example/SKILL.md").is_file())
        code, out, err = self.run_cli("status", "pi", "--json")
        self.assertEqual(code, 0, out + err)
        self.assertEqual([t["harness"] for t in json.loads(out)["targets"]], ["pi"])
        code, out, err = self.run_cli("plan", "pi-agent", "--operation", "refresh", "--json")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(json.loads(out)["changes"], [])
        code, out, err = self.run_cli("uninstall", "pi", "--json")
        self.assertEqual(code, 0, out + err)
        self.assertFalse((pi / "AGENTS.md").exists())
        self.assertFalse((pi / "skills/example").exists())
        self.assertTrue((antigravity / "GEMINI.md").is_file())
        code, out, err = self.run_cli("uninstall", "antigravity", "--json")
        self.assertEqual(code, 0, out + err)
        self.assertFalse((antigravity / "GEMINI.md").exists())
        self.assertFalse((self.home / targets.TARGETS_FILE).exists())

    def test_pi_agent_directory_and_instruction_conflicts(self):
        os.environ["PI_CODING_AGENT_DIR"] = "relative"
        code, out, err = self.run_cli("plan", "pi-agent", "--json")
        self.assertEqual(code, 1, out + err)
        self.assertEqual(json.loads(err)["error"]["code"], "HARNESS_RUNTIME_SPEC")
        root = self.root / "pi config"
        os.environ["PI_CODING_AGENT_DIR"] = str(root)
        root.mkdir()
        shadow = root / "AGENTS.override.md"
        shadow.write_text("user rules", encoding="utf-8")
        code, out, err = self.run_cli("install", "pi", "--json")
        self.assertEqual(code, 1, out + err)
        self.assertEqual(json.loads(err)["error"]["code"], "HARNESS_CONFLICT")
        self.assertFalse((root / "AGENTS.md").exists())
        shadow.unlink()
        self.install_named("pi-agent")
        self.assertTrue((root / "AGENTS.md").is_file())
        self.assertFalse((self.user_home / ".pi").exists())

    def managed_bytes(self):
        paths = [
            self.user_home / ".codex" / transactions.OWNER,
            self.user_home / ".codex" / "AGENTS.md",
            self.user_home / ".codex" / "skills" / "example" / "SKILL.md",
            self.user_home / ".claude" / transactions.OWNER,
            self.user_home / ".claude" / "CLAUDE.md",
            self.home / targets.TARGETS_FILE,
            self.home / "runtime-state.json",
            self.home / "shim.json",
            self.user_home / ".local" / "bin" / ("omh.cmd" if os.name == "nt" else "omh"),
        ]
        return {str(path): path.read_bytes() if path.is_file() else None for path in paths}

    def test_claude_code_uninstalls_only_claude_and_keeps_the_launcher(self):
        self.install_named()
        self.install_named("--harness", "claude-code")
        codex, claude = self.user_home / ".codex", self.user_home / ".claude"
        instructions = (self.source / "agents" / "global-instructions.md").read_bytes()
        self.assertEqual((claude / "CLAUDE.md").read_bytes(), instructions)
        self.assertFalse((claude / "AGENTS.md").exists())
        self.assertEqual((codex / "AGENTS.md").read_bytes(), instructions)
        indexed = json.loads((self.home / targets.TARGETS_FILE).read_bytes())
        self.assertEqual({item["harness"] for item in indexed.values()}, {"codex", "claude"})
        code, out, err = self.run_cli("status", "--json")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(
            {item["harness"] for item in json.loads(out)["targets"]}, {"codex", "claude"}
        )
        code, out, err = self.run_cli("status", "claude", "--json")
        self.assertEqual(code, 0, out + err)
        self.assertEqual({item["harness"] for item in json.loads(out)["targets"]}, {"claude"})
        code, out, err = self.run_cli("status", "claude", "--harness", "claude-code", "--json")
        self.assertEqual(code, 0, out + err)
        self.assertEqual({item["harness"] for item in json.loads(out)["targets"]}, {"claude"})
        codex_bytes = (codex / "AGENTS.md").read_bytes()
        code, out, err = self.run_cli("uninstall", "claude")
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("omh command", out)
        self.assertFalse((claude / transactions.OWNER).exists())
        self.assertFalse((claude / "CLAUDE.md").exists())
        self.assertEqual((codex / "AGENTS.md").read_bytes(), codex_bytes)
        self.assertTrue((codex / transactions.OWNER).is_file())
        indexed = json.loads((self.home / targets.TARGETS_FILE).read_bytes())
        self.assertEqual({item["harness"] for item in indexed.values()}, {"codex"})
        shim = self.user_home / ".local" / "bin" / ("omh.cmd" if os.name == "nt" else "omh")
        self.assertTrue(shim.is_file())
        self.assertTrue(launcher.shim_owned(shim.read_bytes()))
        self.assertTrue((self.home / "shim.json").is_file())
        self.install_named("claude")
        code, out, err = self.run_cli("uninstall", "--harness", "claude-code", "--json")
        self.assertEqual(code, 0, out + err)
        payload = json.loads(out)
        self.assertIn("changed", payload)
        self.assertNotIn("launcherRemoved", payload)
        self.assertFalse((claude / transactions.OWNER).exists())
        self.assertTrue((codex / transactions.OWNER).is_file())
        self.assertTrue(shim.is_file())
        self.assertTrue((self.home / "shim.json").is_file())

    @unittest.skipIf(os.name == "nt", "POSIX startup files")
    def test_launcher_hint_uses_actual_path_and_never_writes_by_default(self):
        directory = self.root / "custom bin"
        options = ["--bin-dir", str(directory), "--external-venv", self.prepared["root"]]
        with patch.dict(os.environ, PATH=""):
            code, _, err = self.run_cli("install", *options)
            self.assertEqual(code, 0, err)
            self.assertIn("export PATH=", err)
            self.assertIn(str(directory.name), err)
            self.assertIn("--add-to-path", err)
            code, out, err = self.run_cli("refresh", *options, "--json")
            self.assertEqual((code, err), (0, ""))
            self.assertFalse(json.loads(out)["launcher"]["onPath"])
        with patch.dict(os.environ, PATH=str(directory)):
            code, _, err = self.run_cli("refresh", *options)
            self.assertEqual((code, err), (0, ""))
        for shell in ("bash", "zsh"):
            self.assertFalse((self.user_home / f".{shell}rc").exists())

    @unittest.skipUnless(os.name != "nt" and shutil.which("bash"), "requires Bash")
    def test_bash_path_setup(self):
        self.check_shell_path("bash", self.user_home)

    @unittest.skipUnless(os.name != "nt" and shutil.which("zsh"), "requires Zsh")
    def test_zsh_path_setup(self):
        dotfiles = self.root / "dot files"
        with patch.dict(os.environ, ZDOTDIR=str(dotfiles)):
            self.check_shell_path("zsh", dotfiles)
        self.assertFalse((self.user_home / ".zshrc").exists())

    def check_shell_path(self, shell, config):
        directory = self.root / "bin * $(touch injected)"
        config.mkdir(mode=0o700)
        startup = config / f".{shell}rc"
        startup.write_text("# keep this line", encoding="utf-8")
        startup.chmod(0o640)
        options = ["--bin-dir", str(directory), "--add-to-path", shell]
        self.assertTrue(self.install_named(*options)["launcher"]["appended"])
        self.assertFalse(self.install_named(*options)["launcher"]["appended"])
        with startup.open("a", encoding="utf-8") as stream:
            stream.write("# keep this too\n")
        other = self.root / "other"
        self.install_named("--bin-dir", str(other), "--add-to-path", shell)
        with patch.dict(os.environ, PATH=f"{other}:{directory}:/usr/bin:/bin"):
            info = self.install_named(*options)["launcher"]
            self.assertEqual(info["shadowedBy"], str(other / "omh"))
        text = startup.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# keep this line\n"))
        self.assertTrue(text.endswith("# keep this too\n"))
        self.assertEqual(text.count("export PATH="), 1)
        self.assertIn('# oh-my-harness\ncase ":${PATH-}:" in\n', text)
        self.assertEqual(startup.stat().st_mode & 0o777, 0o640)
        if shell == "bash":
            self.assertFalse((self.user_home / ".zshrc").exists())
        run = subprocess.run(
            [
                shutil.which(shell),
                "-f",
                "-c",
                '. "$1"; . "$1"; command -v omh; printf "%s" "$PATH"',
                "test",
                str(startup),
            ],
            cwd=self.root,
            env={"HOME": str(self.user_home), "PATH": "/usr/bin:/bin"},
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(
            run.stdout.splitlines(), [str(directory / "omh"), f"{directory}:/usr/bin:/bin"]
        )
        self.assertFalse((self.root / "injected").exists())

    @unittest.skipIf(os.name == "nt", "POSIX shell profiles")
    def test_home_relative_path_block_uses_posix_shell_and_matches_whole_entries(self):
        self.user_home.mkdir(mode=0o700)
        directory = self.user_home / ".local/bin"
        options = ["--add-to-path", "bash"]
        self.install_named(*options)
        startup = self.user_home / ".bashrc"
        text = startup.read_text(encoding="utf-8")
        self.assertIn('"$HOME"/.local/bin', text)
        self.assertNotIn(str(self.user_home), text)
        for initial, expected in (("", str(directory)),
                                  (str(directory) + "-tools", f"{directory}:{directory}-tools"),
                                  (f"/usr/bin:{directory}", f"/usr/bin:{directory}")):
            result = subprocess.run(
                ["/bin/sh", "-c", '. "$1"; . "$1"; printf "%s" "$PATH"', "test", str(startup)],
                env={"HOME": str(self.user_home), "PATH": initial},
                capture_output=True, text=True, encoding="utf-8", check=True, timeout=10,
            )
            self.assertEqual(result.stdout, expected)
        self.assertEqual(self.install_named(*options)["launcher"]["pathAction"], "unchanged")

    @unittest.skipUnless(os.name != "nt" and os.geteuid() != 0, "requires nonroot POSIX")
    def test_refresh_leaves_matching_readonly_profile_unchanged(self):
        self.user_home.mkdir(mode=0o700)
        options = ["--add-to-path", "bash"]
        self.install_named(*options)
        startup = self.user_home / ".bashrc"
        original = startup.read_bytes()
        startup.chmod(0o444)
        before = startup.stat()
        code, result = self.call("refresh", *options)
        self.assertEqual(code, 0, result)
        self.assertEqual(result["launcher"]["pathAction"], "unchanged")
        self.assertEqual(startup.read_bytes(), original)
        self.assertEqual(startup.stat().st_mtime_ns, before.st_mtime_ns)
        self.assertEqual(startup.stat().st_ino, before.st_ino)

    @unittest.skipIf(os.name == "nt", "POSIX startup files")
    def test_path_option_rejects_multiline_directory_before_install(self):
        for char in ("\n", "\r"):
            directory = self.root / f"bin{char}dir"
            code, out, err = self.run_cli(
                "install", "--bin-dir", str(directory), "--add-to-path", "bash", "--json"
            )
            self.assertEqual((code, out), (1, ""), err)
            self.assertIn("control-free path", json.loads(err)["error"]["message"])
            self.assertFalse(directory.exists())
            self.assertFalse(self.home.exists())
            self.assertFalse((self.user_home / ".bashrc").exists())

    @unittest.skipIf(os.name == "nt", "POSIX startup files")
    def test_refresh_consolidates_only_intact_omh_lines(self):
        self.user_home.mkdir(mode=0o700)
        startup = self.user_home / ".bashrc"
        options = ["--add-to-path", "bash"]
        self.install_named(*options)
        first = startup.read_text(encoding="utf-8")
        self.install_named(*options, "--bin-dir", str(self.root / "alternate"))
        second = startup.read_bytes()
        edited = first.replace("export PATH=", "export USER_PATH=")
        # Consolidate intact entries while preserving user edits.
        startup.write_bytes(first.encode("utf-8") + edited.encode("utf-8") + second)
        code, result = self.call("refresh", *options, "--bin-dir", str(self.user_home / ".local/bin"))
        self.assertEqual(code, 0, result)
        self.assertEqual(result["launcher"]["pathAction"], "updated")
        text = startup.read_text(encoding="utf-8")
        self.assertIn(edited, text)
        self.assertEqual(text.count("export PATH="), 1)
        self.assertNotIn("alternate", text)

    @unittest.skipIf(os.name == "nt", "POSIX startup files")
    def test_path_rejects_unsafe_directory_before_install(self):
        directory = self.root / "shared"
        directory.mkdir()
        for mode in (0o777, 0o775):
            directory.chmod(mode)
            code, out, err = self.run_cli(
                "install", "--bin-dir", str(directory), "--add-to-path", "bash"
            )
            self.assertEqual((code, out), (1, ""), err)
            self.assertEqual(json.loads(err)["error"]["code"], "OMH_PATH_INVALID")
        code, _, err = self.run_cli(
            "install", "--bin-dir", str(directory / "child"), "--add-to-path", "bash"
        )
        self.assertEqual(code, 1, err)
        self.assertFalse((directory / "child").exists())
        self.assertFalse((self.user_home / ".bashrc").exists())
        self.assertFalse((directory / "omh").exists())
        self.assertFalse(self.home.exists())

    @unittest.skipIf(os.name == "nt", "POSIX startup files")
    def test_path_option_rejects_links_and_invalid_requests_before_install(self):
        self.user_home.mkdir(mode=0o700)
        protected = self.root / "user file"
        protected.write_text("keep me", encoding="utf-8")
        startup = self.user_home / ".bashrc"
        for link in (startup.symlink_to, startup.hardlink_to):
            link(protected)
            code, out, err = self.run_cli("install", "--add-to-path", "bash")
            self.assertEqual((code, out), (1, ""), err)
            self.assertEqual(json.loads(err)["error"]["code"], "HARNESS_CONFLICT")
            self.assertEqual(protected.read_text(encoding="utf-8"), "keep me")
            startup.unlink()
        for command, shell in (("install", "fish"), ("plan", "bash"), ("status", "zsh")):
            code, _, err = self.run_cli(command, "--add-to-path", shell)
            self.assertEqual(code, 2, err)
        code, _, err = self.run_cli("install", "--add-to-path", "zsh", "--add-to-path", "bash")
        self.assertEqual(code, 2, err)
        self.assertFalse(self.home.exists())
        self.assertFalse((self.user_home / ".codex/.omh-owner.json").exists())

    def test_uninstall_without_a_target_exits_2_and_leaves_files(self):
        self.install_named()
        before = self.managed_bytes()
        code, out, err = self.run_cli("uninstall")
        self.assertEqual(code, 2, out + err)
        self.assertEqual(out, "")
        from omh import parameters

        self.assertIn(parameters.required_target(), err)
        self.assertIn("vscode", parameters.required_target())
        self.assertIn("copilot-desktop", parameters.required_target())
        self.assertNotIn("gemini", parameters.required_target())
        self.assertEqual(self.managed_bytes(), before)
        for argv in (("uninstall", "gemini"), ("uninstall", "claude", "--harness", "grok")):
            code, out, err = self.run_cli(*argv)
            self.assertEqual(code, 2, out + err)
            self.assertEqual(out, "")
            self.assertEqual(self.managed_bytes(), before, argv)

    def test_help_maps_also_accepted_inputs_to_omh_ids(self):
        from omh import parameters

        with patch.dict(os.environ, {"COLUMNS": "200"}):
            code, out, err = self.run_cli("install", "--help")
        self.assertEqual(code, 0, err)
        help_text = " ".join(out.split())
        self.assertIn("OMH ID. Also accepted:", help_text)
        self.assertIn("claude-code for claude", help_text)
        self.assertIn("copilot-cli, vscode, copilot-desktop for copilot", help_text)
        self.assertIn("pi-agent for pi", help_text)
        for value, omh_id in parameters.ALTERNATIVE_IDS.items():
            self.assertNotIn(value, st.HARNESS_ROOTS)
            self.assertIn(omh_id, st.HARNESS_ROOTS)
            self.assertEqual(parameters.resolve_harness_id(value), omh_id)
        self.assertEqual(parameters.resolve_harness_id("copilot"), "copilot")
        self.assertEqual(parameters.resolve_harness_id("gemini"), "gemini")

    def test_harness_uninstall_leaves_the_omh_command(self):
        self.install_named()
        runtime = self.home / "runtime-state.json"
        venv = Path(self.prepared["root"])
        shim = self.user_home / ".local" / "bin" / ("omh.cmd" if os.name == "nt" else "omh")
        code, out, err = self.run_cli("uninstall", "codex")
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("omh command", out)
        self.assertFalse((self.user_home / ".codex" / transactions.OWNER).exists())
        self.assertTrue(runtime.is_file())
        self.assertTrue(venv.is_dir())
        self.assertTrue(shim.is_file())
        self.assertTrue((self.home / "shim.json").is_file())
        self.install_named()
        code, out, err = self.run_cli("uninstall", "--harness", "codex", "--json")
        self.assertEqual(code, 0, out + err)
        payload = json.loads(out)
        self.assertIn("changed", payload)
        self.assertNotIn("launcherRemoved", payload)
        self.assertTrue(runtime.is_file())
        self.assertTrue(shim.is_file())

    def test_self_uninstall_removes_only_the_omh_command(self):
        self.install_named()
        runtime = self.home / "runtime-state.json"
        shim = self.user_home / ".local" / "bin" / ("omh.cmd" if os.name == "nt" else "omh")
        code, out, err = self.run_cli("self")
        self.assertEqual(code, 2, out + err)
        code, out, err = self.run_cli("self", "uninstall", "claude")
        self.assertEqual(code, 2, out + err)
        self.assertTrue((self.user_home / ".codex" / transactions.OWNER).is_file())
        code, out, err = self.run_cli("self", "uninstall")
        self.assertEqual(code, 0, out + err)
        self.assertIn("removed the omh command", out)
        self.assertFalse(shim.exists())
        self.assertFalse((self.home / "shim.json").exists())
        self.assertTrue((self.user_home / ".codex" / transactions.OWNER).is_file())
        self.assertTrue(runtime.is_file())
        code, out, err = self.run_cli("self", "uninstall", "--json")
        self.assertEqual(code, 0, out + err)
        self.assertIs(json.loads(out)["removed"], False)
        shim.parent.mkdir(parents=True, exist_ok=True)
        shim.write_text("#!/bin/sh\necho other tool\n", encoding="utf-8")
        (self.home / "shim.json").write_text(
            json.dumps(
                {
                    "binDir": str(shim.parent),
                    "path": str(shim),
                    "source": str(self.source),
                    "python": sys.executable,
                }
            ),
            encoding="utf-8",
        )
        code, out, err = self.run_cli("self", "uninstall")
        self.assertEqual(code, 1, out + err)
        self.assertIn("HARNESS_CONFLICT", err)
        self.assertTrue(shim.is_file())
        self.assertIn("other tool", shim.read_text(encoding="utf-8"))
        self.assertTrue((self.home / "shim.json").is_file())
