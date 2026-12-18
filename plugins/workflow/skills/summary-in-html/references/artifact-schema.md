# Summary Artifact Schema

Read this before writing the JSON consumed by `render_summary_html.py`.

## Location

Use the requested output path. For a custom HTML path, keep the JSON beside it and assets in a sibling `assets/` directory unless the user specifies otherwise. For supplied findings outside a repository, confirm the authorized artifact directory before writing. For repository work without a requested path, place the HTML and JSON under `docs/summaries/` with the same scope-based stem and generated assets under `docs/summaries/assets/`.

## Common Object

Required or useful top-level fields:

- `title`
- optional `subtitle`, `scope_label`, and absolute `source_root`
- `evidence`: a list of `{path, label?, role?, href?}` objects
- `assets`: a list of `{path, alt, caption}` objects
- `sections`: a list of section objects
- `blind_spots`: a list of strings

Each section has a `title` and may include:

- `summary`
- `paragraphs` and `bullets` as string lists
- `files`: a list of `{path, note?}` objects
- `code`: a list of `{text, language?}` objects
- `completion_check` where the document contract requires one

To point to an existing SOP, put a safe display name in `evidence[].path` and its verified HTTPS URL or file link relative to the HTML page in `href`. Link only to material the audience may access. A reference does not authorize running the procedure.

For a local Markdown SOP, use an explicit anchor or a heading fragment such as `release.md#verify-build` for `## Verify build`. The checker recognizes hash and underlined headings, lowercases text, removes punctuation except hyphens and underscores, and replaces spaces with hyphens. Repeated headings take `-1`, `-2` and so on. Check the intended viewer separately if it uses other anchor rules. The checker does not fetch external URLs.

Omit empty optional fields. Paths and required asset fields are non-empty. The renderer validates member types before writing HTML.

A minimal summary input is:

```json
{
  "title": "Workflow Plugin Summary",
  "scope_label": "plugins/workflow",
  "source_root": "/workspace/oh-my-harness",
  "evidence": [{"path": "workflow.inputs.json", "label": "Inventory"}],
  "sections": [
    {
      "title": "Purpose",
      "summary": "What this scope owns.",
      "files": [{"path": "plugins/workflow/README.md"}],
      "code": [{"text": "python -m unittest", "language": "bash"}]
    }
  ],
  "blind_spots": ["Tests were not run."]
}
```

## Document type

Omission selects `summary`. Supply `walkthrough` for source handoffs. Unknown values fail validation.

## Walkthrough

Read `walkthrough_contract.md`, set `document_type` to `walkthrough`, and record `source_revision`. Only complete handoff steps receive `completion_check`; overview and follow-up sections remain unnumbered. Include at least one evidence item with role `current_source`.

## Assets And Rendering

Include assets only when generated visuals were requested and the files exist; follow `visual_asset_contract.md`. The rendered page remains standalone with inline CSS, no remote fonts, and no external scripts.

After an explicit visual request and after the generated file exists, add this shape to the common object:

```json
{
  "assets": [
    {
      "path": "assets/architecture.png",
      "alt": "Workflow architecture",
      "caption": "Validated workflow structure"
    }
  ]
}
```
