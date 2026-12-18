from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL_DIR = Path(__file__).resolve().parents[1] / "skills" / "doc-alignment"
SKILL = SKILL_DIR / "SKILL.md"
ALIGNMENT = SKILL_DIR / "references" / "alignment-reference.md"
DOC_AUDIT = SKILL_DIR / "references" / "doc-audit.md"
MAINTENANCE_README = SKILL_DIR.parents[1] / "README.md"
RUNTIME_ROOT = SKILL_DIR
MAINTENANCE_SKILLS = SKILL_DIR.parent
COMPRESSOR = MAINTENANCE_SKILLS / "skill-compressor" / "SKILL.md"
HOUSEKEEPING = MAINTENANCE_SKILLS / "housekeeping" / "SKILL.md"


class DocAlignmentDisclosureTests(unittest.TestCase):
    def test_entry_interface_keeps_mode_safety_and_one_level_pointers(self) -> None:
        text = SKILL.read_text(encoding="utf-8")

        self.assertIn(
            "In implementation mode, update every active path",
            text,
        )
        self.assertIn(
            "In report-only and scheduled modes, inventory drift, collect evidence, "
            "propose bounded fixes",
            text,
        )
        self.assertIn(
            "under an explicit `--state-dir` / `$DOC_ALIGNMENT_STATE_DIR` or output path", text
        )
        self.assertIn("target repositories remain read-only", text)
        self.assertIn(
            "run only non-mutating commands against target repositories",
            text,
        )
        self.assertIn(
            "The only permitted writes are doc-alignment report or audit checkpoint state",
            text,
        )
        self.assertIn("Only implementation mode repairs root causes", text)
        self.assertIn("Use implementation mode when the user asks", text)
        self.assertIn("references/doc-audit.md", text)
        self.assertIn("references/alignment-reference.md", text)
        self.assertIn("[ADR curation](references/adr-curation.md)", text)
        self.assertTrue((SKILL_DIR / "references/adr-curation.md").is_file())
        self.assertIn("unresolved target drift does not prevent completing the audit", text)
        self.assertIn("Leave target repositories unchanged", text)

    def test_adr_replacement_has_one_owner_and_scoped_deletion_checks(self) -> None:
        entry = SKILL.read_text(encoding="utf-8")
        curation = (SKILL_DIR / "references/adr-curation.md").read_text(encoding="utf-8")
        domain = SKILL_DIR.parents[2] / "mattpocock-skills/skills/domain-modeling"
        domain_entry = (domain / "SKILL.md").read_text(encoding="utf-8")
        adr_format = (domain / "ADR-FORMAT.md").read_text(encoding="utf-8")

        self.assertIn("ADR-FORMAT.md#when-a-decision-is-replaced", domain_entry)
        self.assertIn("Remove a fully replaced ADR from the current tree", adr_format)
        self.assertIn("maintenance:doc-alignment", adr_format)
        self.assertIn("references/adr-curation.md#before-deletion", entry)
        self.assertIn("## Before deletion", curation)
        self.assertIn("retained, reader-accessible pre-deletion commit", curation)
        self.assertIn("unreplaced decision or unresolved evidence", curation)
        self.assertIn("A request to consolidate does not itself authorize deleting", curation)
        self.assertNotIn("**Status** frontmatter", adr_format)

    def test_doc_audit_reference_is_complete_for_operations_branch(self) -> None:
        text = DOC_AUDIT.read_text(encoding="utf-8")

        self.assertIn("Trigger:", text)
        self.assertIn("scripts/audit_docs.py doctor", text)
        self.assertIn("scripts/audit_docs.py commit-counter", text)
        self.assertIn("scripts/audit_docs.py report", text)
        self.assertIn("scripts/audit_docs.py audit", text)
        self.assertIn("owner-command", text)
        self.assertIn("authority_paths", text)
        self.assertIn("commit-dependent", text)
        self.assertIn("Completion criterion:", text)
        routing = text.split("## Select The Evidence Branch", 1)[1].split("## Fresh Audit", 1)[0]
        self.assertIn("no fresh audit was requested", routing)
        self.assertIn("do not generate or run fresh audit commands", routing)
        completion = text.split("Completion criterion:", 1)[1]
        review, fresh = completion.split("**Fresh audit:**", 1)
        self.assertIn("report source, applicability, findings, and coverage gaps", review)
        self.assertIn("No new doctor or audit run is required", review)
        self.assertIn("doctor and the selected audit/report command", fresh)
        self.assertIn("exact failures", fresh)

    def test_alignment_reference_owns_classification_surfaces_and_validation(self) -> None:
        text = ALIGNMENT.read_text(encoding="utf-8")

        for role in (
            "**Overview**",
            "**Guide**",
            "**Architecture / Contract**",
            "**Archive**",
            "**Script / Runner**",
            "**Skill**",
        ):
            self.assertIn(role, text)
        for severity in ("`High`", "`Medium`", "`Low`"):
            self.assertIn(severity, text)
        for semantic in (
            "runtime checks: `check_<target>`",
            "Root docs are current overview and execution entry points only",
            "Active index files are navigation and execution posture",
            "Preserve the target skill's current invocation mode",
            "For a model-invoked skill",
            "For a user-invoked skill",
            "preserve `disable-model-invocation: true`",
            "human-facing one-line summary",
            "Match validation to the changed surface",
        ):
            self.assertIn(semantic, text)
        self.assertNotIn("compileall", text)
        self.assertIn('omh_runtime="<harness-root>/.omh-runtime/run.sh"', text)
        self.assertIn('compile(source.read_bytes(), str(source), "exec")', text)
        self.assertIn("In report-only mode, use the alignment rules as audit criteria", text)

    def test_documented_python_syntax_check_does_not_write_bytecode(self) -> None:
        text = ALIGNMENT.read_text(encoding="utf-8")
        match = re.search(
            r'sh "\$omh_runtime" maintenance - <<\'PY\'\n(?P<program>.*?)\nPY',
            text,
            flags=re.DOTALL,
        )
        self.assertIsNotNone(match)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = root / "scripts" / "doc_alignment"
            package.mkdir(parents=True)
            source = package / "example.py"
            source.write_text("value = 1\n", encoding="utf-8")
            before = sorted(path.relative_to(root) for path in root.rglob("*"))
            completed = subprocess.run(
                [sys.executable, "-c", match.group("program")],
                cwd=root,
                capture_output=True,
                check=False,
                text=True,
            )
            after = sorted(path.relative_to(root) for path in root.rglob("*"))

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(after, before)

    def test_audit_entry_with_documented_no_bytecode_flag_writes_no_cache(self) -> None:
        alignment = ALIGNMENT.read_text(encoding="utf-8")
        audit = DOC_AUDIT.read_text(encoding="utf-8")
        self.assertIn('sh "$omh_runtime" maintenance scripts/audit_docs.py', alignment)
        self.assertIn('sh "$omh_runtime" maintenance scripts/audit_docs.py', audit)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scripts = root / "scripts"
            scripts.mkdir()
            shutil.copy2(RUNTIME_ROOT / "scripts" / "audit_docs.py", scripts / "audit_docs.py")
            shutil.copytree(
                RUNTIME_ROOT / "scripts" / "doc_alignment",
                scripts / "doc_alignment",
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
            )
            completed = subprocess.run(
                [sys.executable, "-B", str(scripts / "audit_docs.py"), "--help"],
                cwd=root,
                capture_output=True,
                check=False,
                text=True,
            )
            cache_paths = [
                path
                for path in root.rglob("*")
                if path.name == "__pycache__" or path.suffix == ".pyc"
            ]

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(cache_paths, [])

    def test_technical_prose_links_resolve_to_retention_rules(self) -> None:
        entry = SKILL.read_text(encoding="utf-8")
        reference = ALIGNMENT.read_text(encoding="utf-8")
        prose = reference.split("## Technical Prose Alignment\n", 1)[1].split("\n## ", 1)[0]

        self.assertIn("(references/alignment-reference.md#technical-prose-alignment)", entry)
        self.assertIn("](#closure-and-retention)", prose)
        self.assertIn("## Closure And Retention\n", reference)

    def test_callable_identity_and_invocation_mode_remain_unchanged(self) -> None:
        skill = SKILL.read_text(encoding="utf-8")
        self.assertIn("name: doc-alignment", skill)
        self.assertNotIn("disable-model-invocation", skill)


class MaintenanceSkillInstructionContractTests(unittest.TestCase):
    def test_skill_compressor_delegates_meaning_changes_to_one_review_owner(self) -> None:
        text = COMPRESSOR.read_text(encoding="utf-8")

        self.assertIn("stop this behavior-preserving workflow", text)
        self.assertIn("route the candidate through `workflow:prompt-strategy-loop`", text)
        self.assertIn("Core Rule is the single owner", text)
        self.assertIn("keep the candidate explicitly unverified", text)
        self.assertIn("Before mutation, ensure a recoverable baseline", text)
        self.assertIn("may continue without creating a backup", text)
        self.assertIn("plugin guidance", text.split("---", 2)[1])
        self.assertIn("freeze this affected-meaning inventory as the equivalence oracle", text)
        self.assertNotIn("independent evaluation is required when compression changes", text)

    def test_maintenance_skills_keep_distinct_seams_and_ui_metadata(self) -> None:
        housekeeping = HOUSEKEEPING.read_text(encoding="utf-8")
        readme = MAINTENANCE_README.read_text(encoding="utf-8")
        self.assertIn("removal of physical disposable artifacts", housekeeping)
        self.assertIn("Keep it unchanged in this workflow", housekeeping)
        self.assertNotIn("Repair active semantic drift", housekeeping)
        self.assertIn('sh "$omh_runtime" maintenance scripts/audit_docs.py', readme)

        doc_alignment_metadata = (
            MAINTENANCE_SKILLS / "doc-alignment" / "agents" / "openai.yaml"
        ).read_text(encoding="utf-8")
        self.assertIn("report-only audit mode", doc_alignment_metadata)
        self.assertIn("Do not modify target files", doc_alignment_metadata)

        for skill_name in (
            "doc-alignment",
            "housekeeping",
            "lessons",
            "skill-compressor",
        ):
            metadata = MAINTENANCE_SKILLS / skill_name / "agents" / "openai.yaml"
            self.assertTrue(metadata.is_file(), metadata)
            self.assertIn(f"${skill_name}", metadata.read_text(encoding="utf-8"))

    def test_archive_scope_routes_to_doc_alignment_before_inventory(self) -> None:
        housekeeping = HOUSEKEEPING.read_text(encoding="utf-8")
        entry = SKILL.read_text(encoding="utf-8")
        reference = ALIGNMENT.read_text(encoding="utf-8")
        global_rules = (SKILL_DIR.parents[3] / "agents" / "global-instructions.md").read_text(
            encoding="utf-8",
        )

        self.assertIn("before inventorying those objects", housekeeping)
        self.assertIn(
            "Do not scan archives, classify redundancy, or propose pruning candidates", housekeeping
        )
        self.assertIn("continue the physical cleanup", housekeeping)
        self.assertIn("not to inventory archives", global_rules)
        self.assertIn("own the inventory and disposition", entry)
        self.assertIn("(references/alignment-reference.md#closure-and-retention)", entry)
        self.assertIn("without edits in report-only mode", reference)
        self.assertIn("rewriting, moving, or deleting them requires explicit scope", reference)

    @unittest.skipIf(os.name == "nt", "POSIX Bash housekeeping example")
    def test_housekeeping_inventory_example_is_executable_bounded_and_read_only(self) -> None:
        text = HOUSEKEEPING.read_text(encoding="utf-8")
        match = re.search(r"```bash\n(?P<script>.*?)\n```", text, flags=re.DOTALL)
        self.assertIsNotNone(match)
        script = match.group("script")

        self.assertNotIn("<target>", script)
        self.assertIn(
            'git --no-optional-locks -C "$housekeeping_target" status --short -- "${inventory_paths[@]}"',
            script,
        )
        self.assertIn(
            'git --no-optional-locks -C "$housekeeping_target" status --ignored --short -- "${inventory_paths[@]}"',
            script,
        )
        self.assertIn('find "$housekeeping_target"', script)
        self.assertNotIn("stale_pattern", script)
        self.assertNotIn("grep", script)
        self.assertNotIn("rg ", script)

        with (
            tempfile.TemporaryDirectory() as temp_dir,
            tempfile.TemporaryDirectory() as outside_dir,
        ):
            repo = Path(temp_dir).resolve()
            target = repo / "scope"
            target.mkdir()
            outside = Path(outside_dir).resolve()
            subprocess.run(
                ["git", "init", "-q", str(repo)],
                check=True,
                capture_output=True,
                text=True,
            )
            (repo / ".gitignore").write_text(
                "__pycache__/\n.pytest_cache/\nnode_modules/\n.venv/\n",
                encoding="utf-8",
            )
            (repo / "outside.txt").write_text("outside-scope\n", encoding="utf-8")
            for relative in (
                "src/__pycache__",
                ".pytest_cache",
                "node_modules/pkg/__pycache__",
                ".venv/lib/__pycache__",
                "docs/decision records [retired]/__pycache__",
                "archives/.pytest_cache",
                "src/archive/__pycache__",
            ):
                (target / relative).mkdir(parents=True)
            (target / "guidance.md").write_text("semantic guidance\n", encoding="utf-8")
            archived = target / "docs" / "decision records [retired]" / "decision.md"
            archived.write_text("historical decision\n", encoding="utf-8")
            outside_marker = "outside-target"
            (outside / "outside.md").write_text(
                outside_marker + "\n",
                encoding="utf-8",
            )
            outside_link = target / "outside-link"
            archive_alias = target / "old-decisions"
            try:
                outside_link.symlink_to(outside, target_is_directory=True)
                archive_alias.symlink_to(archived.parent, target_is_directory=True)
            except (NotImplementedError, OSError):
                outside_link = None

            def target_state() -> list[tuple[str, bool, bytes | None]]:
                return sorted(
                    (
                        str(path.relative_to(target)),
                        path.is_dir(),
                        None if path.is_dir() else path.read_bytes(),
                    )
                    for path in target.rglob("*")
                    if ".git" not in path.relative_to(target).parts
                )

            subprocess.run(
                [
                    "git",
                    "-C",
                    str(repo),
                    "add",
                    "scope/guidance.md",
                    str(archived.relative_to(repo)),
                ],
                check=True,
            )
            index = repo / ".git" / "index"
            index_before = index.read_bytes(), index.stat().st_mtime_ns
            # Make cached stat data stale without changing tracked bytes.
            os.utime(target / "guidance.md", (1000000000, 1000000000))
            archived.write_text("historical decision with an uncommitted edit\n", encoding="utf-8")
            before = target_state()

            env = os.environ.copy()

            env["HOUSEKEEPING_TARGET"] = str(target)
            env["HOUSEKEEPING_ARCHIVE_ROOTS"] = f"{archived.parent}\n{target / 'archives'}"
            result = subprocess.run(
                ["bash", "-c", script],
                cwd=target,
                env=env,
                capture_output=True,
                text=True,
            )

            env["HOUSEKEEPING_TARGET_KIND"] = "git"
            failed = subprocess.run(
                [
                    "bash",
                    "-c",
                    "git() { printf 'Git inventory unavailable\\n' >&2; return 77; }\n" + script,
                ],
                cwd=target,
                env=env,
                capture_output=True,
                text=True,
            )
            archive_targets = [archived.parent]
            case_alias = archived.parent.with_name(archived.parent.name.upper())
            if case_alias.is_dir():
                archive_targets.extend((case_alias, case_alias / "__pycache__"))
            if archive_alias.is_symlink():
                archive_targets.extend((archive_alias, archive_alias / "__pycache__"))
            for archive_target in archive_targets:
                with self.subTest(archive_target=archive_target):
                    rejected = subprocess.run(
                        ["bash", "-c", script],
                        cwd=target,
                        env=env | {"HOUSEKEEPING_TARGET": str(archive_target)},
                        capture_output=True,
                        encoding="utf-8",
                    )
                    self.assertEqual(rejected.returncode, 2)
                    self.assertIn("archive target belongs to doc-alignment", rejected.stderr)
                    self.assertEqual(rejected.stdout, "")
            self.assertEqual(failed.returncode, 77)
            self.assertIn("Git inventory unavailable", failed.stderr)
            self.assertNotIn(str(target / "src" / "__pycache__"), failed.stdout)

            after = target_state()
            self.assertEqual((index.read_bytes(), index.stat().st_mtime_ns), index_before)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(after, before)
        self.assertIn(str(target / "src" / "__pycache__"), result.stdout)
        self.assertIn(str(target / ".pytest_cache"), result.stdout)
        self.assertNotIn(str(target / "node_modules" / "pkg" / "__pycache__"), result.stdout)
        self.assertNotIn(str(target / ".venv" / "lib" / "__pycache__"), result.stdout)
        self.assertIn(str(target / "src" / "archive" / "__pycache__"), result.stdout)
        self.assertNotIn("decision records", result.stdout)
        self.assertNotIn("archives/", result.stdout)
        self.assertNotIn("semantic guidance", result.stdout)
        self.assertNotIn("../outside.txt", result.stdout)
        self.assertNotIn("outside-scope", result.stdout)
        if outside_link is not None:
            self.assertNotIn(outside_marker, result.stdout)

    @unittest.skipIf(os.name == "nt", "POSIX Bash housekeeping example")
    def test_housekeeping_inventory_reads_a_non_git_cache_without_mutation(self) -> None:
        text = HOUSEKEEPING.read_text(encoding="utf-8")
        match = re.search(r"```bash\n(?P<script>.*?)\n```", text, flags=re.DOTALL)
        self.assertIsNotNone(match)
        script = match.group("script")

        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir).resolve()
            cache = target / "__pycache__"
            cache.mkdir()
            marker = cache / "generated.pyc"
            marker.write_bytes(b"cache")
            env = os.environ.copy()
            env["HOUSEKEEPING_TARGET"] = str(target)
            env["HOUSEKEEPING_TARGET_KIND"] = "cache"
            result = subprocess.run(
                ["bash", "-c", script],
                cwd=target,
                env=env,
                capture_output=True,
                text=True,
            )

            self.assertEqual(marker.read_bytes(), b"cache")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(str(cache), result.stdout)
        self.assertNotIn("fatal:", result.stderr)


if __name__ == "__main__":
    unittest.main()
