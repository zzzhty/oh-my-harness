# Matt Pocock Skills — OMH edition

OMH maintains 15 skills derived from Matt Pocock, distributed by current responsibility rather than upstream origin. This document owns source attribution and review policy, not the runtime catalog.

## Source and attribution

Derived from [mattpocock/skills](https://github.com/mattpocock/skills), release `v1.2.3`, commit `6acc160e4e0cd062dbbbd7a1b26ae92855edf07e`. Matt Pocock's original work remains attributed under the included [MIT license](LICENSE). Local revisions are maintained in this repository. Selected changes from `v1.3.1` (`24fe0ef7737efae15c87225755e9f6f5965e4888`) and `v1.3.2` (`d1478fcb140db0b93c0c8df17bcfd311844749d0`) are applied to the maintained source as recorded in the [upstream review record](UPSTREAM-REVIEW.md); this does not replace the original derivation baseline or mean the complete release was adopted.

`diagnosing-bugs` includes a local repeated-premise check adapted from Lauren Tan's pstack principle `principle-attack-the-premise` (https://github.com/cursor/plugins/tree/main/pstack/skills), under the MIT License, Copyright (c) 2026 Lauren Tan. The notice travels with the skill at [skills/diagnosing-bugs/NOTICE.md](../../../plugins/engineering/skills/diagnosing-bugs/NOTICE.md). That addition does not add a catalog skill and does not change the skill's invocation policy.

[ADR 0002](../../adr/0002-maintain-a-local-mattpocock-selection.md) records the ownership and distribution rules. Local versioning follows the repository `VERSION` plus the package content generation; the upstream revisions above record provenance and review coverage, not the current package version.

The current-decision ADR lifecycle adapts Matt Pocock’s [ADR replacement rule](https://github.com/mattpocock/skills/pull/1507), with OMH checks for live dependencies and recoverable history. This targeted adaptation does not advance the reviewed release baseline.

## Entry points

The current catalog is defined by the [functional packages](../../../README.md#whats-included). Skill choice for the whole catalog is `workflow:skill-guide`. The 15 derived skills are mapped below. The source names are retained for upstream comparison; the installed skill names remain unchanged.

| Upstream skill | Current owner |
| --- | --- |
| `grilling` | [`engineering:grilling`](../../../plugins/engineering/skills/grilling/SKILL.md) |
| `grill-with-docs` | [`engineering:grill-with-docs`](../../../plugins/engineering/skills/grill-with-docs/SKILL.md) |
| `domain-modeling` | [`engineering:domain-modeling`](../../../plugins/engineering/skills/domain-modeling/SKILL.md) |
| `codebase-design` | [`engineering:codebase-design`](../../../plugins/engineering/skills/codebase-design/SKILL.md) |
| `implement` | [`engineering:implement`](../../../plugins/engineering/skills/implement/SKILL.md) |
| `code-review` | [`engineering:code-review`](../../../plugins/engineering/skills/code-review/SKILL.md) |
| `tdd` | [`engineering:tdd`](../../../plugins/engineering/skills/tdd/SKILL.md) |
| `diagnosing-bugs` | [`engineering:diagnosing-bugs`](../../../plugins/engineering/skills/diagnosing-bugs/SKILL.md) |
| `triage` | [`workflow:triage`](../../../plugins/workflow/skills/triage/SKILL.md) |
| `to-spec` | [`engineering:to-spec`](../../../plugins/engineering/skills/to-spec/SKILL.md) |
| `handoff` | [`workflow:handoff`](../../../plugins/workflow/skills/handoff/SKILL.md) |
| `research` | [`engineering:research`](../../../plugins/engineering/skills/research/SKILL.md) |
| `prototype` | [`engineering:prototype`](../../../plugins/engineering/skills/prototype/SKILL.md) |
| `writing-for-agents` | [`maintenance:writing-for-agents`](../../../plugins/maintenance/skills/writing-for-agents/SKILL.md) |
| `retro` | [`maintenance:retro`](../../../plugins/maintenance/skills/retro/SKILL.md) |

Skills and their referenced resources live under `skills/`; `agents/openai.yaml` retains native Codex metadata, and existing frontmatter flags support the other harnesses that consume them.

`grill-with-docs` remains an explicit user entrypoint. Its underlying `grilling` and `domain-modeling` methods do not confer implementation authority; document creation follows existing ownership and value rules.

Adding a skill requires a scope and attribution review.

The standalone `pr` skill is not a catalog entry. Writing a pull request description is ordinary model work, not a skill. Standalone `implement-spec` remains deferred.

`grill-me` is not a catalog entry. An interview uses `grilling`. A working directory does not by itself write a glossary or ADR.

`improve-codebase-architecture` is not a catalog entry. An explicit review of existing architectural friction lives in `codebase-design` ([skills/codebase-design/ARCHITECTURE-REVIEW.md](../../../plugins/engineering/skills/codebase-design/ARCHITECTURE-REVIEW.md)), under the included MIT license. Loading `codebase-design` for vocabulary does not start that review.

`retro` is an explicit-only session retrospective adapted from Matt Pocock's v1.3.1 [skill](https://github.com/mattpocock/skills/blob/24fe0ef7737efae15c87225755e9f6f5965e4888/skills/engineering/retro/SKILL.md) and [guide](https://github.com/mattpocock/skills/blob/24fe0ef7737efae15c87225755e9f6f5965e4888/docs/engineering/retro.md), under the included MIT license. Invoke `/retro` to propose environment or process improvements from authorized session evidence. It can conclude no change is needed; it does not modify the environment, expand access, or become a mandatory delivery step. The existing `writing-for-agents` skill owns agent-guidance authoring.

`domain-modeling` follows existing glossary and context-map owners, including `GLOSSARY.md`, `CONTEXT.md`, and custom paths. New owners default to `GLOSSARY.md` / `GLOSSARY-MAP.md`; existing user documents are not renamed by this update.

## Maintenance

Edit the owning skill and its references directly. The local edition is the maintained source; upstream updates follow the comparison workflow below.

Follow the root [source validation and lifecycle instructions](../../../README.md). Complete source edits and owning tests before generating the current plugin identity once. Install released content through the OMH standalone `python -m omh` distributor rather than copying skills into another discovery root. Source changes alone do not publish a release or update an installed Home.

## Upstream updates

1. Start an upstream assessment only when a new formal upstream release is published, not for intervening commits, main changes or unreleased features. Read the [upstream review record](UPSTREAM-REVIEW.md). Resolve the last fully reviewed release and the target published release to exact commits in a separate inspection checkout. Compare that upstream range, then compare relevant changes with the current local skills, references and metadata so local adaptations remain visible.
2. Classify changes as **adopt**, **adapt**, **skip** or **defer**, with the affected paths/commits and a short reason. Review additions, removals and previously unresolved changes too. New upstream skills and changes to unselected skills are candidates for selection; they do not automatically enter the catalog.
3. When a source update is requested, apply the selected changes to their local owners within the existing authorization. Preserve local behavior and invocation policies unless their revision is part of the requested update. A comparison-only request produces findings without changing source skills. Do not replace the complete tree, replay an upstream release wholesale or introduce a patch overlay.
4. Keep only results in the review record: compared commits, per-path decisions, applied changes, validation outcomes and unresolved items. Advance the last fully reviewed revision only when the entire upstream range has been classified. Carry all unresolved items forward with their original paths/commits, including deferred changes and selected changes not yet applied or not passing validation. This records review coverage, not adoption of the whole release. A partial or unavailable comparison leaves that revision unchanged.
5. Validate applied changes and generate their distribution identity through the root maintenance workflow. Publication and installation use the ordinary local-edition lifecycle; a release is a tagged source checkout installed through OMH’s standalone `python -m omh` distributor, the sole distribution channel. It does not pull skills directly from Matt's repository.
