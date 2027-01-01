---
name: skill-guide
description: Choose a skill only when the user explicitly invokes skill-guide or asks which skill fits. Prefer no skill when ordinary ability is enough. Navigation only; it does not run the chosen skill.
disable-model-invocation: true
---

# Skill Guide

Recommend a skill only for a needed constraint; otherwise recommend no skill.

Take candidates from the catalog the active harness has already exposed. If absent, use only an authoritative installed inventory already supplied and readable. Do not search the web, install or scan unrelated files. Remembered names are not availability.

Prefer oh-my-harness skills from `maintenance`, `workflow`, and `engineering` when the catalog or the skill's own instructions identify that origin. Consider an external skill only when it is already in that inventory and its real instructions can be read; otherwise omit it. If no verified candidate exists, say so.

Use names/descriptions to shortlist; read only shortlisted instructions (the authoritative `SKILL.md` when provided) before recommending, skipping or explaining. Reading does not invoke the skill. Omit unreadable candidates.

Recommend the smallest selection that supplies the missing constraint, normally one skill. Name the constraint. Combine skills only when no single skill supplies every constraint the task needs. These are options, not a sequence.

Respect each skill's invocation policy. Recommend an explicit-only skill for the user to invoke. Recommending it does not activate it or grant its execution authority. Stop after the recommendation: do not execute a skill, chain skills, delegate, install, or take a remote action.

Adapted navigation boundaries are attributed in [NOTICE.md](NOTICE.md).
