from __future__ import annotations

import base64
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

if __package__:
    from . import summary_fixture as fixture
else:
    import summary_fixture as fixture
from summary_artifact import artifact_from_data  # noqa: E402


class SummaryRenderingTests(unittest.TestCase):
    def test_documented_nested_artifact_renders_compatibly(self) -> None:
        documented = fixture.SCHEMA_DOC.read_text(encoding="utf-8")
        match = re.search(
            r"A minimal summary input is:\n\n```json\n(?P<payload>.*?)\n```",
            documented,
            flags=re.DOTALL,
        )
        self.assertIsNotNone(match)
        data = json.loads(match.group("payload"))

        artifact = artifact_from_data(data)
        self.assertEqual(artifact.title, "Workflow Plugin Summary")

        with tempfile.TemporaryDirectory() as tmp:
            input_path = Path(tmp) / "summary.json"
            output_path = Path(tmp) / "summary.html"
            input_path.write_text(json.dumps(data), encoding="utf-8")
            completed = subprocess.run(
                [
                    sys.executable,
                    str(fixture.RENDERER),
                    "--input",
                    str(input_path),
                    "--out",
                    str(output_path),
                ],
                capture_output=True,
                check=False,
                text=True,
                encoding="utf-8",
            )
            checked = subprocess.run(
                [sys.executable, str(fixture.CHECKER), str(output_path)],
                capture_output=True,
                check=False,
                text=True,
                encoding="utf-8",
            )
            html = output_path.read_text(encoding="utf-8") if output_path.exists() else ""

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(checked.returncode, 0, checked.stderr)
        self.assertIn("Workflow Plugin Summary", html)
        self.assertNotIn("<img", html)
        self.assertIn("plugins/workflow/README.md", html)
        self.assertIn("python -m unittest", html)
        self.assertIn('<body class="reference-summary">', html)
        self.assertNotIn("data-progress-check", html)
        self.assertNotIn("walkthrough-progress", html)
        self.assertNotIn(".file-list a", html)
        self.assertNotIn(".call-tree", html)
        self.assertNotIn("<script>", html)

    def test_documented_explicit_visual_asset_renders_and_passes_checker(self) -> None:
        documented = fixture.SCHEMA_DOC.read_text(encoding="utf-8")
        minimal_match = re.search(
            r"A minimal summary input is:\n\n```json\n(?P<payload>.*?)\n```",
            documented,
            flags=re.DOTALL,
        )
        visual_match = re.search(
            r"After an explicit visual request.*?```json\n(?P<payload>.*?)\n```",
            documented,
            flags=re.DOTALL,
        )
        self.assertIsNotNone(minimal_match)
        self.assertIsNotNone(visual_match)
        data = json.loads(minimal_match.group("payload"))
        data.update(json.loads(visual_match.group("payload")))

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            asset = root / "assets" / "architecture.png"
            asset.parent.mkdir()
            asset.write_bytes(
                base64.b64decode(
                    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
                )
            )
            input_path = root / "summary.json"
            output_path = root / "summary.html"
            input_path.write_text(json.dumps(data), encoding="utf-8")
            rendered = subprocess.run(
                [
                    sys.executable,
                    str(fixture.RENDERER),
                    "--input",
                    str(input_path),
                    "--out",
                    str(output_path),
                ],
                capture_output=True,
                check=False,
                text=True,
                encoding="utf-8",
            )
            checked = subprocess.run(
                [sys.executable, str(fixture.CHECKER), str(output_path)],
                capture_output=True,
                check=False,
                text=True,
                encoding="utf-8",
            )
            html = output_path.read_text(encoding="utf-8") if output_path.exists() else ""

        self.assertEqual(rendered.returncode, 0, rendered.stderr)
        self.assertEqual(checked.returncode, 0, checked.stderr)
        self.assertIn('<img src="assets/architecture.png" alt="Workflow architecture">', html)
        self.assertIn("Validated workflow structure", html)

    def test_explicit_summary_matches_default_rendering(self) -> None:
        data = {
            "title": "Compatibility",
            "generated_at": "2026-07-30T00:00:00+00:00",
            "sections": [{"title": "Overview", "summary": "Existing summary behavior."}],
        }

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            default_input = root / "default.json"
            explicit_input = root / "explicit.json"
            default_output = root / "default.html"
            explicit_output = root / "explicit.html"
            default_input.write_text(json.dumps(data), encoding="utf-8")
            explicit_input.write_text(
                json.dumps({**data, "document_type": "summary"}),
                encoding="utf-8",
            )
            default = subprocess.run(
                [
                    sys.executable,
                    str(fixture.RENDERER),
                    "--input",
                    str(default_input),
                    "--out",
                    str(default_output),
                ],
                capture_output=True,
                check=False,
                text=True,
                encoding="utf-8",
            )
            explicit = subprocess.run(
                [
                    sys.executable,
                    str(fixture.RENDERER),
                    "--input",
                    str(explicit_input),
                    "--out",
                    str(explicit_output),
                ],
                capture_output=True,
                check=False,
                text=True,
                encoding="utf-8",
            )
            default_html = default_output.read_text(encoding="utf-8")
            explicit_html = explicit_output.read_text(encoding="utf-8")

        self.assertEqual(default.returncode, 0, default.stderr)
        self.assertEqual(explicit.returncode, 0, explicit.stderr)
        self.assertEqual(default_html, explicit_html)

    def test_walkthrough_renders_linked_steps_and_static_progress(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "src" / "handler.py"
            source.parent.mkdir()
            source.write_text("def handle_request():\\n    return 'ok'\\n", encoding="utf-8")
            output = root / "docs" / "walkthrough.html"
            input_path = root / "walkthrough.json"
            data = fixture.walkthrough_artifact(str(root))
            input_path.write_text(json.dumps(data), encoding="utf-8")
            rendered = subprocess.run(
                [
                    sys.executable,
                    str(fixture.RENDERER),
                    "--input",
                    str(input_path),
                    "--out",
                    str(output),
                ],
                capture_output=True,
                check=False,
                text=True,
                encoding="utf-8",
            )
            checked = subprocess.run(
                [sys.executable, str(fixture.CHECKER), str(output)],
                capture_output=True,
                check=False,
                text=True,
                encoding="utf-8",
            )
            html = output.read_text(encoding="utf-8") if output.exists() else ""

        self.assertEqual(rendered.returncode, 0, rendered.stderr)
        self.assertEqual(checked.returncode, 0, checked.stderr)
        self.assertIn('<body class="source-walkthrough">', html)
        self.assertIn("data-progress-count>0 / 1", html)
        self.assertIn('max="1">0 / 1</progress>', html)
        self.assertIn("<noscript>", html)
        self.assertEqual(html.count('class="walkthrough-step"'), 1)
        self.assertEqual(html.count('class="step-number"'), 1)
        self.assertIn(">Step 1</span>", html)
        self.assertIn('href="../src/handler.py"', html)
        self.assertIn('class="call-tree"', html)
        self.assertIn('class="handoff-ledger"', html)
        self.assertIn("<dt>Enter</dt><dd><code>handle_request()</code></dd>", html)
        self.assertIn("<dt>Does</dt>", html)
        self.assertIn("<dt>Hands off to</dt>", html)
        self.assertIn("<dt>Returns</dt>", html)
        self.assertIn("Source revision:", html)
        self.assertIn("current source", html)
        self.assertLess(html.index("Complete route"), html.index("Step 1"))
        self.assertIn("<script>", html)
        self.assertNotIn("<script src", html)

    def test_walkthrough_rejects_missing_source_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_path = root / "walkthrough.json"
            output_path = root / "walkthrough.html"
            data = fixture.walkthrough_artifact(str(root))
            data["title"] = "Missing source"
            data["sections"][1]["files"] = [{"path": "src/missing.py"}]  # type: ignore[index]
            input_path.write_text(json.dumps(data), encoding="utf-8")
            completed = subprocess.run(
                [
                    sys.executable,
                    str(fixture.RENDERER),
                    "--input",
                    str(input_path),
                    "--out",
                    str(output_path),
                ],
                capture_output=True,
                check=False,
                text=True,
                encoding="utf-8",
            )
            output_exists = output_path.exists()

        self.assertEqual(completed.returncode, 1)
        self.assertEqual(completed.stderr.strip(), "source file does not exist: src/missing.py")
        self.assertFalse(output_exists)

    def test_checker_rejects_broken_structure_and_remote_dependencies(self) -> None:
        html = """<!doctype html>
<html>
<head>
  <link rel="stylesheet" href="theme.css">
  <style>@import "remote.css"; .x { background: url(https://example.com/x.png); }</style>
</head>
<body>
  <main>
    <h1>Demo</h1>
    <section id="same"><a href="#missing">Broken</a></section>
    <section id="same"><img src="https://example.com/image.png" alt=""></section>
  </main>
  <script src="app.js"></script>
</body>
</html>
"""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "invalid.html"
            path.write_text(html, encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, str(fixture.CHECKER), str(path)],
                capture_output=True,
                check=False,
                text=True,
                encoding="utf-8",
            )

        self.assertEqual(completed.returncode, 1)
        for expected in [
            "duplicate id: same",
            "external script dependency is not allowed: app.js",
            "external stylesheet dependency is not allowed: theme.css",
            "CSS @import dependency is not allowed",
            "remote CSS url dependency is not allowed",
            "remote image asset is not allowed: https://example.com/image.png",
            "missing local fragment target: #missing",
        ]:
            self.assertIn(expected, completed.stderr)

    def test_renderer_reports_contract_error_without_traceback(self) -> None:
        data = fixture.minimal_artifact()
        data["sections"][0]["files"] = ["README.md"]  # type: ignore[index]

        with tempfile.TemporaryDirectory() as tmp:
            input_path = Path(tmp) / "invalid.json"
            output_path = Path(tmp) / "summary.html"
            input_path.write_text(json.dumps(data), encoding="utf-8")
            completed = subprocess.run(
                [
                    sys.executable,
                    str(fixture.RENDERER),
                    "--input",
                    str(input_path),
                    "--out",
                    str(output_path),
                ],
                capture_output=True,
                check=False,
                text=True,
                encoding="utf-8",
            )
            output_exists = output_path.exists()

        self.assertEqual(completed.returncode, 1)
        self.assertEqual(completed.stderr.strip(), "sections[1].files[1] must be an object")
        self.assertNotIn("Traceback", completed.stderr)
        self.assertFalse(output_exists)


if __name__ == "__main__":
    unittest.main()
