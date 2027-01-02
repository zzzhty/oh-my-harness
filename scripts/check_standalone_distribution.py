#!/usr/bin/env python3
"""Exercise the standalone distributor end to end in an isolated Home."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SKILL_PLUGINS = ("maintenance", "workflow", "engineering")
HELPERS = (
    ("sop", "check_sop_ready.py", "workflow"),
    ("summary-in-html", "collect_summary_inputs.py", "workflow"),
    ("doc-alignment", "audit_docs.py", "maintenance"),
)
PROJECTED_HELPERS = (
    "summary-in-html/scripts/render_summary_html.py",
    "summary-in-html/scripts/check_summary_html.py",
    "sop/scripts/check_sop_links.py",
    "sop/scripts/check_sop_ready.py",
)
SHARED_PROBE = """
import importlib.util
import sys
from pathlib import Path
path = Path(sys.argv[1])
sys.path.insert(0, str(path.parent))
spec = importlib.util.spec_from_file_location("omh_helper_probe_" + path.stem, path)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)
shared = Path(module.OMH_SHARED_SCRIPTS).resolve()
marker = shared / "markdown_contract.py"
if not marker.is_file():
    raise SystemExit(f"shared module missing: {marker}")
print(shared)
"""


def standalone(env, *arguments, timeout=120):
    result = subprocess.run(
        [str(Path(sys.executable).absolute()), "-B", "-m", "omh", *map(str, arguments)],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=timeout,
    )
    payload = json.loads(result.stdout) if result.stdout.strip() else {}
    return result, payload


def checked(env, *arguments):
    result, payload = standalone(env, *arguments)
    assert result.returncode == 0, (arguments, result.stdout, result.stderr)
    return payload


def expected_skills():
    skills = set()
    for name in SKILL_PLUGINS:
        for skill in sorted((ROOT / "plugins" / name / "skills").iterdir()):
            if (skill / "SKILL.md").is_file():
                skills.add(skill.name)
    return skills


def launcher(home, env, script, *arguments, override=None, group="workflow"):
    base = home / ".codex/.omh-runtime"
    if os.name == "nt":
        program = shutil.which("powershell") or shutil.which("pwsh")
        command = [
            program,
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(base / "run.ps1"),
        ]
    else:
        command = ["/bin/sh", str(base / "run.sh")]
    child_env = {k: v for k, v in env.items() if k != "OMH_PYTHON"}
    if override is not None:
        child_env["OMH_PYTHON"] = override
    return subprocess.run(
        [*command, group, str(script), *arguments],
        env=child_env,
        cwd=home,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )


def check_installed_helpers(home, env):
    for skill, helper, group in HELPERS:
        result = launcher(
            home, env, home / ".codex/skills" / skill / "scripts" / helper, "--help", group=group
        )
        assert result.returncode == 0, (skill, result.stdout, result.stderr)
    support = (home / ".codex/.omh-support/workflow").resolve()
    assert (support / "markdown_contract.py").is_file()
    for relative in PROJECTED_HELPERS:
        script = home / ".codex/skills" / relative
        text = script.read_text(encoding="utf-8")
        assert "OMH_SHARED_SCRIPTS = Path(" in text, relative
        assert "parents[3]" not in text, relative
        result = subprocess.run(
            [sys.executable, "-B", "-c", SHARED_PROBE, str(script)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        assert result.returncode == 0, (relative, result.stdout, result.stderr)
        assert result.stdout.strip() == str(support), (relative, result.stdout, result.stderr)


def check_skill_replacement(temp, env, python):
    source = temp / "fixture source"
    shutil.copytree(ROOT, source, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    owners = {
        "long-running-task": "workflow", "orchestrate-subagents": "workflow",
        "triage": "workflow", "blast-radius": "engineering",
        "grill-with-docs": "engineering", "reframe": "engineering", "sharpen": "engineering",
    }
    retired = tuple(owners)
    for name, owner in owners.items():
        sample = source / "plugins" / owner / "skills" / name
        (sample / "references").mkdir(parents=True)
        (sample / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: Retired skill fixture\n---\n",
            encoding="utf-8",
        )
        (sample / "references/example.md").write_text("Example reference\n", encoding="utf-8")

    shutil.rmtree(source / "plugins/engineering/skills/refine-prompt")

    user = temp / "upgrade user"
    user.mkdir()
    codex = user / ".codex"
    skills = codex / "skills"
    state = temp / "upgrade manager"
    test_env = dict(env, HOME=str(user), USERPROFILE=str(user), CODEX_HOME=str(codex))
    args = ("--home", state, "--skills-root", skills, "--json")
    runtime_args = ("--python", python, "--offline")
    checked(test_env, "install", *args, *runtime_args, "--source", source)
    assert not (skills / "refine-prompt/SKILL.md").exists()
    sample_skill = skills / "long-running-task/SKILL.md"
    original = sample_skill.read_bytes()
    receipt = codex / ".omh-owner.json"
    receipt_before = receipt.read_bytes()
    sample_owned = {
        codex / name
        for name in json.loads(receipt_before)["files"]
        if any(name.startswith(f"skills/{skill}/") for skill in retired)
    }
    assert len(sample_owned) >= 2 * len(retired)
    # Opaque markers: no Codex process, login, session, or Goal API is used.
    sentinels = (
        codex / "native-goal-state",
        user / "project/existing-goal.md",
        skills / "long-running-task/local-notes.md",
        skills / "orchestrate-subagents/local-notes.md",
        skills / "triage/local-notes.md",
        skills / "reframe/local-notes.md",
        skills / "manual-local-copy/SKILL.md",
    )
    for path in sentinels:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"user-owned, untouched")
    sample_skill.write_bytes(b"user edited managed file")
    blocked, _ = standalone(test_env, "refresh", *args, *runtime_args)
    assert blocked.returncode != 0 and "HARNESS_CONFLICT" in blocked.stderr
    assert sample_skill.read_bytes() == b"user edited managed file"
    assert receipt.read_bytes() == receipt_before
    assert sample_skill.is_file()

    sample_skill.write_bytes(original)
    plan = checked(test_env, "plan", *args, "--operation", "refresh")
    assert sample_owned <= {codex / name for name in plan["changes"]}
    assert all(path.is_file() for path in sample_owned), "plan removed files"
    checked(test_env, "refresh", *args, *runtime_args)
    assert (skills / "refine-prompt/SKILL.md").is_file()
    assert not any(path.exists() for path in sample_owned)
    assert all(not (skills / name / "SKILL.md").exists() for name in retired)
    assert all(path.read_bytes() == b"user-owned, untouched" for path in sentinels)
    assert checked(test_env, "refresh", *args, *runtime_args)["changed"] == 0

    checked(test_env, "refresh", *args, *runtime_args, "--source", source)
    assert not (skills / "refine-prompt/SKILL.md").exists()
    assert all(path.is_file() for path in sample_owned)
    assert all((skills / name / "SKILL.md").is_file() for name in retired)
    assert all(path.read_bytes() == b"user-owned, untouched" for path in sentinels)


def main():
    with tempfile.TemporaryDirectory(prefix="OMH_TEST_ONLY_standalone_") as directory:
        temp = Path(directory).resolve()
        home = temp / "user"
        home.mkdir()
        skills = home / ".codex/skills"
        state = temp / "manager home"
        env = {
            k: v
            for k, v in os.environ.items()
            if not k.startswith(("OH_MY_HARNESS_", "OMH_")) and k != "COPILOT_HOME"
        }
        env.update(
            HOME=str(home),
            USERPROFILE=str(home),
            CODEX_HOME=str(home / ".codex"),
            PATH="",
            PYTHONDONTWRITEBYTECODE="1",
            PYTHONNOUSERSITE="1",
        )
        python = str(Path(sys.executable).absolute())

        # Read-only planning creates neither a target nor manager state.
        plan = checked(env, "plan", "--home", state, "--skills-root", skills, "--json")
        assert plan["changes"] and not state.exists() and not skills.parent.exists()

        install = checked(
            env,
            "install",
            "--home",
            state,
            "--skills-root",
            skills,
            "--python",
            python,
            "--offline",
            "--json",
        )
        assert set(install["runtimes"]) == {"maintenance", "workflow"}
        status, payload = standalone(
            env, "status", "--home", state, "--skills-root", skills, "--json"
        )
        target = payload["targets"][0]
        assert (
            status.returncode == 0 and target["state"] == "installed" and target["owner"] == "omh"
        )
        assert target["modified"] == {} and target["recoveryRequired"] is False
        overview = subprocess.run(
            [
                str(Path(sys.executable).absolute()),
                "-B",
                "-m",
                "omh",
                "status",
                "--home",
                str(state),
            ],
            cwd=ROOT,
            env=env,
            capture_output=True,
            timeout=60,
        )
        assert overview.returncode == 0, overview.stdout + overview.stderr
        overview_text = overview.stdout.decode("utf-8")
        assert "✓".encode("utf-8") in overview.stdout
        assert str(skills.parent) in overview_text and "clean" in overview_text
        assert {"maintenance", "workflow"} <= {item["id"] for item in payload["runtimes"]}
        assert all(item["version"] for item in payload["runtimes"])
        receipt_files = json.loads((home / ".codex/.omh-owner.json").read_text())["files"]
        projected = {
            name.split("/")[1]
            for name in receipt_files
            if name.startswith("skills/") and name.count("/") >= 2
        }
        assert projected == expected_skills()
        # Exercise the entry point the caller receives, including linked resources
        # and explicit-only metadata. Installation does not execute the skill.
        for plugin, task, references in (
            ("workflow", "supervise", ("task-patterns.md",)),
            ("maintenance", "prune-checks", ("artifact-identity.md",)),
        ):
            for relative in (
                "SKILL.md",
                "agents/openai.yaml",
                *(f"references/{name}" for name in references),
            ):
                path = Path(task) / relative
                assert f"skills/{path.as_posix()}" in receipt_files
                source = ROOT / "plugins" / plugin / "skills" / path
                assert (skills / path).read_bytes() == source.read_bytes()
            assert not (skills / task / "scripts").exists()
        assert "supervise" in projected and "refine-prompt" in projected
        assert not {"long-running-task", "orchestrate-subagents", "blast-radius",
                    "triage", "reframe", "sharpen", "grill-with-docs"} & projected
        architecture_review = skills / "codebase-design/ARCHITECTURE-REVIEW.md"
        assert "[MIT license](LICENSE)" in architecture_review.read_text(encoding="utf-8")
        upstream_license = (ROOT / "docs/upstream/mattpocock/LICENSE").read_bytes()
        for name in (
            "grilling", "domain-modeling", "codebase-design", "implement",
            "code-review", "tdd", "diagnosing-bugs", "to-spec", "handoff", "research",
            "prototype", "writing-for-agents", "retro",
        ):
            assert (skills / name / "LICENSE").read_bytes() == upstream_license
        instructions = home / ".codex/AGENTS.md"
        assert instructions.read_bytes() == (ROOT / "agents/global-instructions.md").read_bytes()
        assert b"agents/operating-principles.md" not in instructions.read_bytes()
        assert (skills / "supervise/SKILL.md").is_file()
        assert "AGENTS.md" in receipt_files
        assert (home / ".codex/.omh-owner.json").is_file()
        assert not (home / ".codex/hooks.json").exists()

        # Helpers run through the persisted launcher, without the source checkout.
        check_installed_helpers(home, env)
        helper = temp / "argv helper 空间.py"
        helper.write_text(
            "import json,sys; print(json.dumps({'prefix':sys.prefix,'argv':sys.argv[1:]}))\n"
        )
        arguments = [
            "space arg",
            "中文",
            "",
            '"quote"',
            "single'",
            "$(no shell)",
            "C:\\path with spaces\\",
        ]
        result = launcher(home, env, helper, *arguments)
        assert result.returncode == 0, (result.stdout, result.stderr)
        assert json.loads(result.stdout)["argv"] == arguments
        for override in ("", "python", str(temp / "missing interpreter")):
            result = launcher(home, env, helper, override=override)
            assert result.returncode != 0

        # A lingering native marketplace configuration is never taken over.
        conflicting = temp / "conflicting harness"
        (conflicting / "skills").mkdir(parents=True)
        (conflicting / "config.toml").write_text(
            '[plugins."workflow@oh-my-harness"]\nenabled = true\n'
        )
        result, _ = standalone(
            env,
            "install",
            "--home",
            temp / "second manager",
            "--skills-root",
            conflicting / "skills",
            "--python",
            python,
            "--offline",
        )
        assert result.returncode != 0 and "HARNESS_OWNER_CONFLICT" in result.stdout + result.stderr
        assert not (conflicting / ".omh-owner.json").exists()
        assert not any((conflicting / "skills").iterdir())

        # Unowned instructions fail closed on a fresh target.
        owned_instructions = temp / "unowned instructions harness"
        (owned_instructions / "skills").mkdir(parents=True)
        (owned_instructions / "AGENTS.md").write_text("# user authored\n")
        result, _ = standalone(
            env,
            "install",
            "--home",
            temp / "third manager",
            "--skills-root",
            owned_instructions / "skills",
            "--python",
            python,
            "--offline",
        )
        assert result.returncode != 0 and "HARNESS_CONFLICT" in result.stdout + result.stderr

        assert (
            checked(
                env,
                "refresh",
                "--home",
                state,
                "--skills-root",
                skills,
                "--python",
                python,
                "--offline",
                "--json",
            )["changed"]
            == 0
        )
        shim = home / ".local/bin" / ("omh.cmd" if os.name == "nt" else "omh")
        assert shim.is_file()
        if os.name != "nt":
            assert os.access(shim, os.X_OK)
        else:
            assert (shim.parent / "omh-launcher.ps1").is_file()
        result = subprocess.run(
            [str(shim), "status", "--home", str(state), "--skills-root", str(skills), "--json"],
            cwd=home,
            env={k: v for k, v in env.items() if k != "PYTHONPATH"},
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
        )
        assert result.returncode == 0, (result.stdout, result.stderr)
        assert json.loads(result.stdout)["targets"][0]["owner"] == "omh"
        uninstall = checked(env, "uninstall", "--home", state, "--skills-root", skills, "--json")
        assert uninstall["changed"] > 0 and not (home / ".codex/.omh-owner.json").exists()
        assert not instructions.exists()
        assert shim.is_file()
        removed = checked(env, "self", "uninstall", "--home", state, "--json")
        assert removed["removed"] is True and not shim.exists()
        if os.name == "nt":
            assert not (shim.parent / "omh-launcher.ps1").exists()
        status, payload = standalone(
            env, "status", "--home", state, "--skills-root", skills, "--json"
        )
        assert status.returncode == 1 and payload["targets"][0]["state"] == "missing"
        status, payload = standalone(env, "status", "--home", state, "--json")
        assert status.returncode == 0 and payload["targets"] == []

        # The grok target resolves its own default root and rule filename.
        grok = home / ".grok"
        checked(
            env,
            "install",
            "--home",
            state,
            "--harness",
            "grok",
            "--python",
            python,
            "--offline",
            "--json",
        )
        assert (grok / "skills/sop/SKILL.md").is_file()
        assert (grok / "AGENTS.md").read_bytes() == (
            ROOT / "agents/global-instructions.md"
        ).read_bytes()
        (grok / "Claude.md").write_text("# shadow rules\n")
        blocked, _ = standalone(
            env, "refresh", "--home", state, "--harness", "grok", "--python", python, "--offline"
        )
        assert blocked.returncode != 0 and "HARNESS_CONFLICT" in blocked.stdout + blocked.stderr
        (grok / "Claude.md").unlink()
        checked(env, "uninstall", "--home", state, "--harness", "grok", "--json")
        assert not (grok / "AGENTS.md").exists() and not (grok / "skills/sop").exists()

        # OMH also accepts vscode for the copilot target.
        copilot = home / ".copilot"
        checked(
            env,
            "install",
            "--home",
            state,
            "--harness",
            "vscode",
            "--python",
            python,
            "--offline",
            "--json",
        )
        assert (copilot / "skills/sop/SKILL.md").is_file()
        assert (copilot / "copilot-instructions.md").read_bytes() == (
            ROOT / "agents/global-instructions.md"
        ).read_bytes()
        indexed = json.loads((state / "targets.json").read_text(encoding="utf-8"))
        assert {item["harness"] for item in indexed.values()} == {"copilot"}
        checked(env, "uninstall", "--home", state, "--harness", "copilot-desktop", "--json")
        assert (
            not (copilot / "copilot-instructions.md").exists()
            and not (copilot / "skills/sop").exists()
        )

        check_skill_replacement(temp, env, python)

        print(
            json.dumps(
                {
                    "targets": ["standalone"],
                    "skills": len(expected_skills()),
                    "instructions": "AGENTS.md",
                    "launcher": True,
                    "preparedGroups": ["maintenance", "workflow"],
                    "hooksEnabled": False,
                    "nativeClientInvocation": "not tested",
                }
            )
        )


if __name__ == "__main__":
    main()
