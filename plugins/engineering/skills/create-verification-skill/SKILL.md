---
name: create-verification-skill
description: Generate a project-local verification skill that launches the real app, drives one user path, and keeps the evidence. Use only when the user explicitly invokes `create-verification-skill` or explicitly asks for a control skill or a scripted way to prove this project's UI, CLI, or service behavior. Ordinary testing is not a trigger.
---

# Create a Verification Skill

Use the project’s own stack to drive a real user path; write for an unfamiliar agent.

## 1. Interview the repository

Inspect first; ask only about unresolved gaps.

- **Surface.** Identify the primary user interface (web, CLI, TUI, desktop, API, mobile or library) and note any others.
- **Run.** Document the native start command, ports, environment, seed data and auth.
- **Drive.** Reuse the native driver; otherwise use browser automation, an isolated terminal or HTTP as appropriate.
- **Observe.** Identify observable evidence: screenshots, transcripts, responses, logs, exit codes or state.
- **Isolate.** Determine separate ports, data and profiles; document isolation limits and protect shared sessions.

Report exact build/start failures. Creating or proving a verification skill does not authorize repairing the application, shared configuration, or service. Only use marked, disposable isolated scaffolding for irrelevant missing startup assets; never overwrite existing files.

## 2. Choose where the skill is written

Use the project-declared or sole existing skill location. If several exist, ask which one to use; if none exists, ask for a directory before writing. Do not invent a product-specific default path.

Create `verify-<slug>/SKILL.md` with matching `name` and a `description` identifying app, surface and trigger.

Use observed details, no placeholders.

- **Launch.** Exact startup, readiness after initialization/migrations/seed, and teardown from an empty data directory. A responsive process alone is insufficient. For a short-lived CLI or TUI, build or install once and start each drive in its own isolated terminal session.
- **Doctor.** One read-only check that answers whether this instance is worth driving: the process is up, the version or build is the one you started, the port is owned by this run, and auth is valid. Run this first whenever anything looks off.
- **Drive.** Real commands/selectors; prefer accessible names, data attributes, prompts and routes over coordinates or tab order.
- **Evidence.** Capture action, resulting state and side effects at a named location. Drive real user paths, not internal setters/test-only endpoints. Use test identities when possible; redact credentials, personal data and sensitive payloads before retention/sharing. Stand-ins require an existing external-system boundary. Verify dry-run effects through files, network activity and refs; dry-run may still contact networks or open windows.
- **Cleanup.** Remove only this run’s instances and scratch state; stop only processes started by this run, never by name. Preserve named evidence.
- **Helpers.** Make every bundled script executable and show its command in the skill body.

## 3. Seed the feature map

Follow [references/feature-map-example/](references/feature-map-example/) to create a `features/README.md` index and one file per identified user-facing feature inside the generated skill. Start with the top three to five from routes, commands, menus, or docs.

Each feature file answers, from the user's point of view, what the feature is, how to reach it, how to drive it, and which observable end state proves it works. Use these four H2 headings, in order: `Sub-features`, `How to get to it (user POV)`, `Driving it with <driver>`, and `Gotchas`. Replace `<driver>` with the name of the driver from the interview. Missing seed preconditions fail the journey; record why in `Gotchas`. Never weaken it to pass. The map owns coverage: one convenient entry cannot establish coverage of other mapped paths.

Update the map in place when behavior changes.

## 4. Prove the generated skill once

Run the generated instructions end to end once: launch, doctor, drive one mapped feature, capture evidence, and clean up. One feature suffices initially. Confirm evidence still exists after cleanup. Fix failures in the generated skill within scope; report application or shared-environment failures unless repair is authorized. Run the generated cleanup after every failed attempt so a broken run does not leave processes or ports behind. An unexecuted skill remains a draft.

List every stand-in setup step absent on the real target; these remain unverified until exercised there.

## Report

Name the skill path, the feature you drove, the evidence path that survived cleanup, and any stand-in steps that remain unverified.
