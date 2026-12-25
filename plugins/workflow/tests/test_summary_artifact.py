from __future__ import annotations

import unittest


if __package__:
    from . import summary_fixture as fixture
else:
    import summary_fixture as fixture
from summary_artifact import SummaryArtifactError, artifact_from_data, validate_summary_artifact  # noqa: E402


class SummaryArtifactTests(unittest.TestCase):
    def test_walkthrough_contract_errors_are_deterministic(self) -> None:
        invalid_type = {
            "title": "Demo",
            "document_type": "unknown",
            "sections": [{"title": "Overview"}],
        }
        missing_root = fixture.walkthrough_artifact()
        del missing_root["source_root"]
        missing_revision = fixture.walkthrough_artifact()
        del missing_revision["source_revision"]
        missing_current_source = fixture.walkthrough_artifact()
        missing_current_source["evidence"] = [
            {
                "label": "Historical note",
                "path": "history.md",
                "role": "historical_context",
            }
        ]
        completion_in_summary = {
            "title": "Demo",
            "sections": [{"title": "Entry", "completion_check": "I can find it."}],
        }
        blank_completion = fixture.walkthrough_artifact()
        blank_completion["sections"][1]["completion_check"] = " "  # type: ignore[index]
        missing_route = fixture.walkthrough_artifact()
        missing_route["sections"] = missing_route["sections"][1:]  # type: ignore[index]
        late_route = fixture.walkthrough_artifact()
        late_route["sections"][0], late_route["sections"][1] = (  # type: ignore[index]
            late_route["sections"][1],  # type: ignore[index]
            late_route["sections"][0],  # type: ignore[index]
        )
        cases = [
            (invalid_type, ["root.document_type must be one of: summary, walkthrough"]),
            (missing_root, ["root.source_root must be a non-empty string"]),
            (missing_revision, ["root.source_revision must be a non-empty string"]),
            (
                missing_current_source,
                ["walkthrough must include current_source evidence"],
            ),
            (
                completion_in_summary,
                ["section completion_check requires root.document_type walkthrough"],
            ),
            (
                blank_completion,
                ["sections[2].completion_check must be a non-empty string"],
            ),
            (
                missing_route,
                [
                    "walkthrough must include a call-tree code block "
                    "before the first completion_check"
                ],
            ),
            (
                late_route,
                [
                    "walkthrough must include a call-tree code block "
                    "before the first completion_check"
                ],
            ),
        ]
        for data, expected in cases:
            with self.subTest(data=data):
                self.assertEqual(validate_summary_artifact(data), expected)

    def test_walkthrough_step_title_rejects_manual_ordinals(self) -> None:
        for title in [
            "1. Enter the handler",
            "Step 1. Enter the handler",
            "Step 1: Enter the handler",
            "Step 1 Enter the handler",
        ]:
            with self.subTest(title=title):
                data = fixture.walkthrough_artifact()
                data["sections"][1]["title"] = title  # type: ignore[index]
                self.assertEqual(
                    validate_summary_artifact(data),
                    ["sections[2].title must not start with a step ordinal"],
                )

    def test_walkthrough_step_requires_complete_handoff_fields(self) -> None:
        cases = [
            ("title", "sections[2].title must be a non-empty string"),
            ("entry_symbol", "sections[2].entry_symbol must be a non-empty string"),
            ("receives", "sections[2].receives must be a non-empty list"),
            ("does", "sections[2].does must be a non-empty list"),
            ("hands_off_to", "sections[2].hands_off_to must be a non-empty list"),
            ("returns", "sections[2].returns must be a non-empty list"),
            ("files", "sections[2].files must be a non-empty list"),
        ]
        for field, expected in cases:
            with self.subTest(field=field):
                data = fixture.walkthrough_artifact()
                del data["sections"][1][field]  # type: ignore[index]
                self.assertEqual(validate_summary_artifact(data), [expected])

    def test_walkthrough_entry_does_not_require_a_cli(self) -> None:
        data = fixture.walkthrough_artifact()
        data["sections"][0]["code"][0]["text"] = (  # type: ignore[index]
            "framework caller\\n  -> exported Client.send()\\n  <- result"
        )
        data["sections"][1]["entry_symbol"] = "Client.send()"  # type: ignore[index]
        data["sections"][1]["hands_off_to"] = ["The transport adapter."]  # type: ignore[index]

        self.assertEqual(validate_summary_artifact(data), [])

    def test_record_lists_reject_non_object_members(self) -> None:
        cases = [
            ("files", "sections[1].files[1] must be an object"),
            ("code", "sections[1].code[1] must be an object"),
            ("evidence", "root.evidence[1] must be an object"),
            ("assets", "root.assets[1] must be an object"),
        ]
        for field, expected in cases:
            with self.subTest(field=field):
                data = fixture.minimal_artifact()
                if field in {"files", "code"}:
                    data["sections"][0][field] = ["invalid"]  # type: ignore[index]
                else:
                    data[field] = ["invalid"]

                self.assertEqual(validate_summary_artifact(data), [expected])
                with self.assertRaises(SummaryArtifactError) as raised:
                    artifact_from_data(data)
                self.assertEqual(str(raised.exception), expected)

    def test_root_and_section_shape_errors_remain_deterministic(self) -> None:
        self.assertEqual(
            validate_summary_artifact({"title": "Demo"}),
            ["summary JSON must include a non-empty sections list"],
        )
        self.assertEqual(
            validate_summary_artifact({"sections": [{"title": ["not", "text"]}]}),
            ["sections[1].title must be a string"],
        )

    def test_nested_errors_are_aggregated_in_schema_order(self) -> None:
        data = {
            "sections": [
                {
                    "paragraphs": ["valid", 2],
                    "bullets": [{}],
                    "files": [{}, {"path": "README.md", "note": 3}],
                    "code": [{}, {"text": "print('ok')", "language": 4}],
                }
            ],
            "evidence": [{}, {"path": "report.json", "label": 5}],
            "assets": [{}],
            "blind_spots": [False],
        }

        self.assertEqual(
            validate_summary_artifact(data),
            [
                "sections[1].paragraphs[2] must be a string",
                "sections[1].bullets[1] must be a string",
                "sections[1].files[1].path must be a non-empty string",
                "sections[1].files[2].note must be a string",
                "sections[1].code[1].text must be a string",
                "sections[1].code[2].language must be a string",
                "root.evidence[1].path must be a non-empty string",
                "root.evidence[2].label must be a string",
                "root.assets[1].path must be a non-empty string",
                "root.assets[1].alt must be a non-empty string",
                "root.assets[1].caption must be a non-empty string",
                "root.blind_spots[1] must be a string",
            ],
        )

    def test_visual_fields_must_be_present_and_non_empty(self) -> None:
        data = fixture.minimal_artifact()
        data["assets"] = [{"path": " ", "alt": "", "caption": None}]

        self.assertEqual(
            validate_summary_artifact(data),
            [
                "root.assets[1].path must be a non-empty string",
                "root.assets[1].alt must be a non-empty string",
                "root.assets[1].caption must be a non-empty string",
            ],
        )
