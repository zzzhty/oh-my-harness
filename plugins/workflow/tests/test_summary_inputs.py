from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[1]
SKILL = WORKFLOW / "skills" / "summary-in-html"
sys.path.insert(0, str(WORKFLOW / "scripts"))

from summary_artifact import SummaryArtifactError, artifact_from_data  # noqa: E402


class SummaryInputTests(unittest.TestCase):
    def test_retired_or_invalid_types_do_not_select_summary(self):
        data = {"sections": [{"title": "Overview"}]}
        self.assertEqual(artifact_from_data(data).sections, data["sections"])
        for kind in ("lesson", "source_walkthrough", "", None, []):
            with (
                self.subTest(kind=kind),
                self.assertRaisesRegex(SummaryArtifactError, "document_type"),
            ):
                artifact_from_data(dict(data, document_type=kind))

    def test_reject_fields_that_would_silently_drop_content(self):
        for field in ("entry_symbol", "practice"):
            with self.subTest(field=field), self.assertRaises(SummaryArtifactError):
                artifact_from_data({"sections": [{"title": "Entry", field: "unrenderable"}]})
        with self.assertRaisesRegex(SummaryArtifactError, "learning_objective"):
            artifact_from_data({"sections": [{"title": "Entry"}], "learning_objective": "Read"})

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.page = Path(folder.name) / "summary.html"

    def run_script(self, script, *args, ok=True):
        result = subprocess.run(
            [sys.executable, "-B", SKILL / "scripts" / script, *args],
            capture_output=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(result.returncode, 0 if ok else 1, result.stderr)
        return result.stderr

    def render(self, data, ok=True, template=None):
        source = self.page.with_suffix(".json")
        source.write_text(json.dumps(data), encoding="utf-8")
        extra = ["--template", template] if template else []
        return self.run_script(
            "render_summary_html.py", "--input", source, "--out", self.page, *extra, ok=ok
        )

    def test_blind_spots_preserves_existing_deep_link_unless_appendix_uses_it(self):
        for items, anchor in (([], "blind-spots"), (["Pending"], "blind-spots-2")):
            with self.subTest(items=items):
                self.render({"sections": [{"title": "Blind Spots"}], "blind_spots": items})
                self.run_script("check_summary_html.py", self.page)
                html = self.page.read_text(encoding="utf-8")
                self.assertIn(f'href="#{anchor}"', html)
                self.assertEqual(html.count('id="blind-spots"'), 1)

    def test_custom_template_keeps_language_and_can_omit_the_appendix(self):
        template = self.page.with_name("custom.html")
        template.write_text(
            '<!doctype html><html lang="{{lang}}"><title>{{title}}</title>'
            "<main><h1>{{heading}}</h1>{{nav}}{{sections}}</main></html>",
            encoding="utf-8",
        )
        self.render(
            {"sections": [{"title": "Blind Spots"}], "blind_spots": ["Extra"]}, template=template
        )
        self.run_script("check_summary_html.py", self.page)
        html = self.page.read_text(encoding="utf-8")
        self.assertIn('lang="en"', html)
        self.assertIn('href="#blind-spots"', html)

    def test_markdown_sop_steps_must_resolve_outside_examples(self):
        sop = self.page.with_name("release notes.md")
        sop.write_text(
            "# Deploy\n## Verify `build`!\n## Verify build\n### 核对版本\n"
            "Release plan\n------------\n"
            '<a name="published"></a>\n```md\n## Example\n```\n<!--\n## Hidden\n-->\n',
            encoding="utf-8",
        )
        links = [
            "release-plan",
            "verify-build",
            "verify-build-1",
            "%E6%A0%B8%E5%AF%B9%E7%89%88%E6%9C%AC",
            "published",
        ]
        data = {
            "sections": [{"title": "Decision"}],
            "evidence": [
                {"path": "Release SOP", "href": f"release%20notes.md#{name}"} for name in links
            ],
        }
        self.render(data)
        self.run_script("check_summary_html.py", self.page)
        sop.write_text(
            sop.read_text(encoding="utf-8").replace("## Verify build", "## Inspect"),
            encoding="utf-8",
        )
        for name in ("example", "hidden"):
            data["evidence"].append({"path": "Release SOP", "href": f"release%20notes.md#{name}"})
        self.render(data)
        errors = self.run_script("check_summary_html.py", self.page, ok=False)
        for name in ("verify-build-1", "example", "hidden"):
            self.assertIn(f"missing Markdown reference anchor: release%20notes.md#{name}", errors)
        self.assertEqual(errors.count("missing Markdown reference anchor"), 3)

    def test_supplied_findings_can_link_to_an_sop_step(self):
        data = {
            "sections": [
                {
                    "title": "Build identity",
                    "paragraphs": ["Compare IDs. </script><img> {{script}}"],
                }
            ],
            "evidence": [
                {"path": "Release SOP", "href": "release.html#verify"},
                {"path": "Context", "href": "https://example.org#context"},
            ],
        }
        self.render(data)
        html = self.page.read_text(encoding="utf-8")
        self.assertIn('href="release.html#verify">Release SOP</a>', html)
        self.assertIn("&lt;/script&gt;&lt;img&gt;", html)
        self.assertNotIn("<script", html)
        self.assertIn(
            "missing local link", self.run_script("check_summary_html.py", self.page, ok=False)
        )
        sop = self.page.with_name("release.html")
        sop.write_text("Release", encoding="utf-8")
        self.assertIn(
            "missing HTML reference anchor",
            self.run_script("check_summary_html.py", self.page, ok=False),
        )
        sop.write_text('<h2 id="verify">Verify build</h2>', encoding="utf-8")
        self.run_script("check_summary_html.py", self.page)
        for href in ("file:///notes", "//example.org", "javascript:alert(1)", "java\nscript:x"):
            with self.subTest(href=href):
                data["evidence"][0]["href"] = href
                self.assertIn("href", self.render(data, ok=False))
                self.assertEqual(self.page.read_text(encoding="utf-8"), html)
