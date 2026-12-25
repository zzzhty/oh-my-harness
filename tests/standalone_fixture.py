"""Standalone lifecycle and the shared runtime protocol use synthetic targets only."""

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from omh import standalone as st

rt = st.rt

SPEC = dict(id="workflow", minimumPython=[3, 11], imports=[], requirementsLock=None)
HELPER = """import json, os, sys
from pathlib import Path
print(json.dumps({'argv':sys.argv[1:], 'prefix':sys.prefix, 'env':{k:os.environ.get(k) for k in ('PYTHONPATH','PYTHONHOME','VIRTUAL_ENV')}}))
"""


def environment_snapshot(root):
    return {
        p.relative_to(root).as_posix(): ("link", os.readlink(p))
        if p.is_symlink()
        else ("file", p.read_bytes())
        for p in root.rglob("*")
        if p.is_file() or p.is_symlink()
    }


def installed_targets_snapshot(user_home):
    # PowerShell maintains caches under HOME independently of OMH. Include all
    # harness defaults and launcher shims, rather than unrelated shell state.
    return {
        name: environment_snapshot(user_home / name)
        for name in (".codex", ".claude", ".grok", ".config/opencode", ".local/bin")
    }


class StandaloneFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env_temp = tempfile.TemporaryDirectory(prefix="OMH TEST runtime 空间 ")
        cls.env_root = Path(cls.env_temp.name).resolve()
        cls.prepared = rt.prepare(
            dict(
                protocol=1,
                spec=SPEC,
                bundleRoot=str(ROOT),
                python=sys.executable,
                deploymentRoot=str(cls.env_root / "runtimes"),
                externalVenv=None,
                offline=True,
                wheelCache=str(cls.env_root / "wheels"),
            )
        )

    @classmethod
    def tearDownClass(cls):
        cls.env_temp.cleanup()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="OMH TEST target ' $() 空间 ")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        home_environment = patch.dict(
            os.environ, dict.fromkeys(("HOME", "USERPROFILE"), str(self.root / "userhome"))
        )
        home_environment.start()
        self.addCleanup(home_environment.stop)
        os.environ.pop("ZDOTDIR", None)
        os.environ.pop("PI_CODING_AGENT_DIR", None)
        os.environ.pop("OPENCODE_CONFIG_DIR", None)
        os.environ.pop("XDG_CONFIG_HOME", None)
        self.source, self.home, self.skills = (
            self.root / "source",
            self.root / "manager",
            self.root / "client/skills",
        )
        skill = self.source / "plugins/workflow/skills/example"
        (skill / "scripts").mkdir(parents=True)
        (skill / "SKILL.md").write_text(
            "---\nname: example\ndescription: example\n---\nExample\n", encoding="utf-8"
        )
        (skill / "scripts/helper.py").write_text(HELPER, encoding="utf-8")
        (self.source / "content-manifest.json").write_text(
            json.dumps(
                dict(
                    schemaVersion=1,
                    product="omh-content",
                    compositions={"default": ["workflow"]},
                    packages=[dict(name="workflow", path="plugins/workflow", kind="skills")],
                    runtimeGroups=[SPEC],
                    runtimeBindings={"workflow:example": "workflow"},
                )
            ),
            encoding="utf-8",
        )
        agents = self.source / "agents"
        agents.mkdir()
        (agents / "global-instructions.md").write_text(
            "# Global Instructions\nTest authority line.\n", encoding="utf-8"
        )

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = st.main(["--source", str(self.source), "--home", str(self.home), *argv])
            except SystemExit as stopped:
                code = stopped.code if isinstance(stopped.code, int) else 1
        return code, out.getvalue(), err.getvalue()

    def call(self, command, *extra):
        out, err = io.StringIO(), io.StringIO()
        # Command-scoped grammar (ADR 0008): each command carries only its own
        # flags; every command answers --json with the machine form.
        arguments = ["--source", str(self.source), "--home", str(self.home), "--json"]
        if command != "prepare":
            arguments += ["--skills-root", str(self.skills)]
        if command in ("prepare", "install", "refresh"):
            arguments += [
                "--python",
                sys.executable,
                "--external-venv",
                self.prepared["root"],
                "--offline",
            ]
        # Success JSON arrives on stdout, error envelopes on stderr.
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = st.main([command, *arguments, *extra])
        return code, json.loads(out.getvalue() or err.getvalue())

    def call_overview(self, *extra):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = st.main(
                ["status", "--source", str(self.source), "--home", str(self.home), "--json", *extra]
            )
        return code, json.loads(out.getvalue() or err.getvalue())

    def install(self):
        code, result = self.call("install")
        self.assertEqual(code, 0, result)
        return result

    def launcher(self, *args, override=None, extra_env=None):
        env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("OMH_PYTHON", "PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV")
        }
        env["PATH"] = ""
        if override is not None:
            env["OMH_PYTHON"] = override
        env.update(extra_env or {})
        base = self.skills.parent / ".omh-runtime"
        if os.name == "nt":
            program = shutil.which("powershell") or shutil.which("pwsh")
            argv = [
                program,
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(base / "run.ps1"),
            ]
        else:
            argv = ["/bin/sh", str(base / "run.sh")]
        return subprocess.run(
            [*argv, "workflow", str(self.skills / "example/scripts/helper.py"), *args],
            cwd=self.root,
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
            encoding="utf-8",
        )

    def bootstrap_installer_fixture(self, argv):
        work = self.root / "upstream"
        shutil.copytree(self.source, work)
        shutil.copytree(ROOT / "omh", work / "omh", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(
            ROOT / "plugins/workflow/scripts",
            work / "plugins/workflow/scripts",
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        for name in ("install.sh", "install.ps1"):
            shutil.copy2(ROOT / name, work / name)

        def git(*arguments):
            return subprocess.run(
                [
                    "git",
                    "-C",
                    str(work),
                    "-c",
                    "user.email=omh@test.invalid",
                    "-c",
                    "user.name=omh test",
                    *arguments,
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=60,
                encoding="utf-8",
            )

        (work / ".gitignore").write_text(".local-note\n", encoding="utf-8")
        git("init", "--quiet")
        git("add", "-A")
        git("commit", "-q", "-m", "one")
        git("tag", "v0.1.0")
        bare = self.root / "upstream.git"
        subprocess.run(
            ["git", "clone", "--quiet", "--bare", str(work), str(bare)],
            check=True,
            capture_output=True,
            timeout=60,
        )

        def pinned(tag):
            value = subprocess.run(
                ["git", "-C", str(bare), "rev-parse", f"{tag}^{{}}"],
                check=True,
                capture_output=True,
                text=True,
                timeout=30,
                encoding="utf-8",
            ).stdout.strip()
            ref = self.root / f"{tag}.ref"
            ref.write_text(value + "\n", encoding="utf-8")
            return ref

        home = self.root / "managed home"
        # The installer child resolves ~ the way the CLI does. POSIX uses HOME;
        # Windows Python uses USERPROFILE, so the fixture points both at the
        # patched home and does not touch the real profile.
        user_home = Path(os.environ["HOME"])
        env = {
            "PATH": os.environ["PATH"],
            "HOME": str(user_home),
            "OMH_VERSION": "v0.1.0",
            "OMH_HOME": str(home),
            "OMH_REPO": str(bare),
            "OMH_REF_URL": str(pinned("v0.1.0")),
            "OMH_PYTHON": sys.executable,
            "OMH_HARNESS": "codex",
        }
        if os.name == "nt":
            for key in (
                "SYSTEMROOT",
                "WINDIR",
                "COMSPEC",
                "PATHEXT",
                "SYSTEMDRIVE",
                "TEMP",
                "TMP",
                "PROGRAMFILES",
                "PROGRAMFILES(X86)",
                "PROGRAMDATA",
                "USERNAME",
                "USERDOMAIN",
                "OS",
                "PROCESSOR_ARCHITECTURE",
                "NUMBER_OF_PROCESSORS",
            ):
                if key in os.environ:
                    env[key] = os.environ[key]
            env["USERPROFILE"] = str(user_home)
            env["APPDATA"] = str(user_home / "AppData" / "Roaming")
            env["LOCALAPPDATA"] = str(user_home / "AppData" / "Local")

        def installer(**extra):
            return subprocess.run(
                argv,
                env={**env, **extra},
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=300,
            )

        return work, home, user_home, git, pinned, installer, env
