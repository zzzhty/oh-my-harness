# Matt Pocock upstream review results

Source: [mattpocock/skills](https://github.com/mattpocock/skills). The local edition derives from `v1.2.3` at `6acc160e4e0cd062dbbbd7a1b26ae92855edf07e`. The latest fully reviewed release is `v1.3.2`. See the [local catalog](README.md#entry-points) for shipped skills.

| Upstream range | Target commit | Paths | Adopt | Adapt | Skip | Defer |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| [v1.2.3 → v1.3.1](https://github.com/mattpocock/skills/compare/v1.2.3...v1.3.1) | `24fe0ef7737efae15c87225755e9f6f5965e4888` | 114 | 4 | 18 | 89 | 3 |
| [v1.3.1 → v1.3.2](https://github.com/mattpocock/skills/compare/v1.3.1...v1.3.2) | `d1478fcb140db0b93c0c8df17bcfd311844749d0` | 72 | 2 | 9 | 60 | 1 |

## Open decisions

`implement-spec` remains deferred for the three v1.3.1 paths marked `defer` and the follow-up change to its skill at `7739eaed7f8f3915437a8def198a6d0d7206dbc7`. Adoption requires a demonstrated multi-worktree task graph use case, blocker and cycle diagnosis, isolated writes, safe integration of dirty worktrees, explicit authorization and separate reporting of skipped and passed checks.

## v1.3.1

| Upstream path | Change | Decision |
| --- | --- | --- |
| `.agents/adr/0001-explicit-setup-pointer-only-for-hard-dependencies.md` | modified | skip |
| `.agents/adr/0002-ship-as-a-claude-code-plugin.md` | modified | skip |
| `.agents/install-block.md` | modified | skip |
| `.agents/invocation.md` | modified | adapt |
| `.agents/writing-docs.md` | modified | skip |
| `.claude-plugin/marketplace.json` | modified | skip |
| `.claude-plugin/plugin.json` | modified | skip |
| `.gitignore` | modified | skip |
| `.out-of-scope/mainstream-issue-trackers-only.md` | modified | skip |
| `.out-of-scope/question-limits.md` | modified | skip |
| `.out-of-scope/setup-skill-verify-mode.md` | modified | skip |
| `CHANGELOG.md` | modified | skip |
| `CLAUDE.md` | modified | skip |
| `GLOSSARY.md` (from `CONTEXT.md`) | renamed | skip |
| `README.md` | modified | adapt |
| `docs/engineering/ask-matt.md` | modified | skip |
| `docs/engineering/code-review.md` | modified | skip |
| `docs/engineering/codebase-design.md` | modified | skip |
| `docs/engineering/diagnosing-bugs.md` | modified | skip |
| `docs/engineering/domain-modeling.md` | modified | skip |
| `docs/engineering/grill-with-docs.md` | modified | skip |
| `docs/engineering/implement-spec.md` | added | defer |
| `docs/engineering/implement.md` | modified | skip |
| `docs/engineering/improve-codebase-architecture.md` | modified | skip |
| `docs/engineering/pr.md` | added | adapt |
| `docs/engineering/prototype.md` | modified | skip |
| `docs/engineering/research.md` | modified | skip |
| `docs/engineering/resolving-merge-conflicts.md` | modified | adapt |
| `docs/engineering/retro.md` | added | adapt |
| `docs/engineering/setup-matt-pocock-skills.md` | modified | skip |
| `docs/engineering/tdd.md` | modified | skip |
| `docs/engineering/to-spec.md` | modified | skip |
| `docs/engineering/to-tickets.md` | modified | skip |
| `docs/engineering/triage.md` | modified | skip |
| `docs/engineering/wayfinder.md` | modified | skip |
| `docs/engineering/wizard.md` | modified | skip |
| `docs/productivity/grill-me.md` | modified | skip |
| `docs/productivity/grilling.md` | modified | skip |
| `docs/productivity/handoff.md` | modified | skip |
| `docs/productivity/teach.md` | modified | skip |
| `docs/productivity/to-questionnaire.md` | modified | skip |
| `docs/productivity/wait-what.md` | modified | skip |
| `docs/productivity/writing-for-agents.md` | modified | skip |
| `package.json` | modified | skip |
| `scripts/link-skills.sh` | modified | skip |
| `scripts/sync-plugin-version.mjs` | modified | skip |
| `skills/deprecated/README.md` | modified | skip |
| `skills/engineering/README.md` | modified | skip |
| `skills/engineering/ask-matt/PHASE-BOUNDARIES.md` | modified | skip |
| `skills/engineering/ask-matt/SKILL.md` | modified | adapt |
| `skills/engineering/code-review/SKILL.md` | modified | skip |
| `skills/engineering/codebase-design/DEEPENING.md` | modified | skip |
| `skills/engineering/codebase-design/DESIGN-IT-TWICE.md` | modified | adapt |
| `skills/engineering/codebase-design/SKILL.md` | modified | skip |
| `skills/engineering/diagnosing-bugs/SKILL.md` | modified | adapt |
| `skills/engineering/diagnosing-bugs/scripts/hitl-loop.template.sh` | modified | skip |
| `skills/engineering/domain-modeling/ADR-FORMAT.md` | modified | skip |
| `skills/engineering/domain-modeling/GLOSSARY-FORMAT.md` (from `skills/engineering/domain-modeling/CONTEXT-FORMAT.md`) | renamed | adapt |
| `skills/engineering/domain-modeling/SKILL.md` | modified | adapt |
| `skills/engineering/grill-with-docs/SKILL.md` | modified | adapt |
| `skills/engineering/implement-spec/SKILL.md` | added | defer |
| `skills/engineering/implement-spec/agents/openai.yaml` | added | defer |
| `skills/engineering/improve-codebase-architecture/HTML-REPORT.md` | modified | skip |
| `skills/engineering/improve-codebase-architecture/SKILL.md` | modified | adapt |
| `skills/engineering/pr/CREDITS.md` | added | adopt |
| `skills/engineering/pr/SKILL.md` | added | adapt |
| `skills/engineering/pr/agents/openai.yaml` | added | adopt |
| `skills/engineering/prototype/LOGIC.md` | modified | skip |
| `skills/engineering/prototype/SKILL.md` | modified | skip |
| `skills/engineering/prototype/UI.md` | modified | skip |
| `skills/engineering/research/SKILL.md` | modified | skip |
| `skills/engineering/resolving-merge-conflicts/SKILL.md` | removed | adopt |
| `skills/engineering/resolving-merge-conflicts/agents/openai.yaml` | removed | adopt |
| `skills/engineering/retro/SKILL.md` | added | adapt |
| `skills/engineering/retro/agents/openai.yaml` | added | adapt |
| `skills/engineering/setup-matt-pocock-skills/SKILL.md` | modified | skip |
| `skills/engineering/setup-matt-pocock-skills/domain.md` | modified | skip |
| `skills/engineering/setup-matt-pocock-skills/issue-tracker-github.md` | modified | skip |
| `skills/engineering/setup-matt-pocock-skills/issue-tracker-gitlab.md` | modified | skip |
| `skills/engineering/setup-matt-pocock-skills/issue-tracker-local.md` | modified | skip |
| `skills/engineering/tdd/SKILL.md` | modified | adapt |
| `skills/engineering/to-spec/SKILL.md` | modified | skip |
| `skills/engineering/to-tickets/SKILL.md` | modified | skip |
| `skills/engineering/triage/AGENT-BRIEF.md` | modified | skip |
| `skills/engineering/triage/OUT-OF-SCOPE.md` | modified | skip |
| `skills/engineering/triage/SKILL.md` | modified | adapt |
| `skills/engineering/wayfinder/SKILL.md` | modified | skip |
| `skills/engineering/wizard/SKILL.md` | modified | skip |
| `skills/engineering/wizard/template.sh` | modified | skip |
| `skills/in-progress/README.md` | modified | skip |
| `skills/in-progress/claude-handoff/SKILL.md` | modified | skip |
| `skills/in-progress/loop-me/SKILL.md` | modified | skip |
| `skills/in-progress/setup-ts-deep-modules/SKILL.md` | modified | skip |
| `skills/in-progress/setup-ts-deep-modules/dependency-cruiser.config.cjs` | modified | skip |
| `skills/in-progress/writing-beats/SKILL.md` | modified | skip |
| `skills/in-progress/writing-fragments/SKILL.md` | modified | skip |
| `skills/in-progress/writing-shape/SKILL.md` | modified | skip |
| `skills/misc/README.md` | modified | skip |
| `skills/misc/git-guardrails-claude-code/SKILL.md` | modified | skip |
| `skills/misc/setup-pre-commit/SKILL.md` | modified | skip |
| `skills/productivity/README.md` | modified | skip |
| `skills/productivity/grill-me/SKILL.md` | modified | adapt |
| `skills/productivity/grilling/SKILL.md` | modified | skip |
| `skills/productivity/handoff/SKILL.md` | modified | skip |
| `skills/productivity/teach/GLOSSARY-FORMAT.md` | modified | skip |
| `skills/productivity/teach/LEARNING-RECORD-FORMAT.md` | modified | skip |
| `skills/productivity/teach/MISSION-FORMAT.md` | modified | skip |
| `skills/productivity/teach/RESOURCES-FORMAT.md` | modified | skip |
| `skills/productivity/teach/SKILL.md` | modified | skip |
| `skills/productivity/to-questionnaire/SKILL.md` | modified | skip |
| `skills/productivity/wait-what/SKILL.md` | modified | skip |
| `skills/productivity/wait-what/agents/openai.yaml` | modified | skip |
| `skills/productivity/writing-for-agents/SKILL-MECHANICS.md` | modified | skip |
| `skills/productivity/writing-for-agents/SKILL.md` | modified | skip |

## v1.3.2

| Upstream path | Change | Decision |
| --- | --- | --- |
| `.agents/adr/0002-ship-as-a-claude-code-plugin.md` | modified | skip |
| `.agents/install-block.md` | modified | skip |
| `.claude-plugin/plugin.json` | modified | skip |
| `.github/ISSUE_TEMPLATE/bug.yml` | added | skip |
| `.github/ISSUE_TEMPLATE/config.yml` | added | skip |
| `.github/ISSUE_TEMPLATE/idea.yml` | added | skip |
| `.github/workflows/needs-info.yml` | added | skip |
| `.github/workflows/triage-label.yml` | added | skip |
| `.out-of-scope/frozen-misc-skills.md` | added | skip |
| `.out-of-scope/harness-name-collisions.md` | added | skip |
| `.out-of-scope/lazy-load-writing-for-agents.md` | added | skip |
| `.out-of-scope/mainstream-issue-trackers-only.md` | modified | skip |
| `.out-of-scope/native-question-tool.md` | added | skip |
| `.out-of-scope/new-skills.md` | added | skip |
| `.out-of-scope/subagent-recursion.md` | added | skip |
| `CHANGELOG.md` | modified | skip |
| `CLAUDE.md` | modified | skip |
| `CONTRIBUTING.md` | added | skip |
| `README.md` | modified | skip |
| `SCOPE.md` | added | skip |
| `docs/agents/triage-labels.md` | added | skip |
| `docs/engineering/ask-matt.md` | modified | skip |
| `docs/engineering/code-review.md` | modified | skip |
| `docs/engineering/codebase-design.md` | modified | skip |
| `docs/engineering/diagnosing-bugs.md` | modified | skip |
| `docs/engineering/domain-modeling.md` | modified | skip |
| `docs/engineering/grill-with-docs.md` | modified | skip |
| `docs/engineering/implement-spec.md` | modified | skip |
| `docs/engineering/implement.md` | modified | skip |
| `docs/engineering/improve-codebase-architecture.md` | modified | skip |
| `docs/engineering/pr.md` | modified | skip |
| `docs/engineering/prototype.md` | modified | skip |
| `docs/engineering/research.md` | modified | skip |
| `docs/engineering/resolving-merge-conflicts.md` | modified | skip |
| `docs/engineering/retro.md` | modified | skip |
| `docs/engineering/setup-matt-pocock-skills.md` | modified | skip |
| `docs/engineering/tdd.md` | modified | skip |
| `docs/engineering/to-spec.md` | modified | skip |
| `docs/engineering/to-tickets.md` | modified | skip |
| `docs/engineering/triage.md` | modified | skip |
| `docs/engineering/wayfinder.md` | modified | skip |
| `docs/engineering/wizard.md` | modified | skip |
| `docs/productivity/grill-me.md` | modified | skip |
| `docs/productivity/grilling.md` | modified | skip |
| `docs/productivity/handoff.md` | modified | skip |
| `docs/productivity/teach.md` | modified | skip |
| `docs/productivity/to-questionnaire.md` | modified | skip |
| `docs/productivity/wait-what.md` | modified | skip |
| `docs/productivity/writing-for-agents.md` | modified | skip |
| `package.json` | modified | skip |
| `skills/engineering/ask-matt/SKILL.md` | modified | adopt |
| `skills/engineering/code-review/SKILL.md` | modified | adapt |
| `skills/engineering/codebase-design/DESIGN-IT-TWICE.md` | modified | adapt |
| `skills/engineering/diagnosing-bugs/SKILL.md` | modified | adopt |
| `skills/engineering/implement-spec/SKILL.md` | modified | defer |
| `skills/engineering/implement/SKILL.md` | modified | adapt |
| `skills/engineering/improve-codebase-architecture/SKILL.md` | modified | adapt |
| `skills/engineering/research/SKILL.md` | modified | adapt |
| `skills/engineering/setup-matt-pocock-skills/SKILL.md` | modified | skip |
| `skills/engineering/setup-matt-pocock-skills/issue-tracker-github.md` | modified | skip |
| `skills/engineering/setup-matt-pocock-skills/issue-tracker-gitlab.md` | modified | skip |
| `skills/engineering/setup-matt-pocock-skills/triage-labels.md` | modified | skip |
| `skills/engineering/tdd/SKILL.md` | modified | adapt |
| `skills/engineering/to-tickets/SKILL.md` | modified | skip |
| `skills/engineering/wayfinder/SKILL.md` | modified | skip |
| `skills/engineering/wizard/template.sh` | modified | skip |
| `skills/in-progress/chief-of-staff/SKILL.md` | added | skip |
| `skills/in-progress/chief-of-staff/agents/openai.yaml` | added | skip |
| `skills/in-progress/claude-handoff/SKILL.md` | modified | skip |
| `skills/productivity/grilling/SKILL.md` | modified | adapt |
| `skills/productivity/handoff/SKILL.md` | modified | adapt |
| `skills/productivity/teach/SKILL.md` | modified | adapt |
