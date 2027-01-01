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

Use the target project's existing skill location: the directory its own instructions name, or the single directory that already contains its `SKILL.md` files. If more than one location exists, ask which one to use. If none exists, ask for a directory before writing any file. Do not invent a product-specific default path.

Create `verify-<slug>/SKILL.md` in that location. `<slug>` is a short name for the app. The frontmatter must include `name: verify-<slug>` and a `description` that names the app, the surface, and when to use the skill.

Use observed details throughout. Leave no placeholders.

- **Launch.** Exact startup, readiness after initialization/migrations/seed, and teardown from an empty data directory. A responsive process alone is insufficient. For a short-lived CLI or TUI, build or install once and start each drive in its own isolated terminal session.
- **Doctor.** One read-only check that answers whether this instance is worth driving: the process is up, the version or build is the one you started, the port is owned by this run, and auth is valid. Run this first whenever anything looks off.
- **Drive.** Real commands/selectors; prefer accessible names, data attributes, prompts and routes over coordinates or tab order.
- **Evidence.** What to capture and where it goes. Exercise the real user path, not an internal setter or a test-only endpoint. Capture the action and the resulting state, not only the final screen. Use test identities where possible and redact credentials, personal data, and sensitive request or response content before retaining or sharing evidence. Verify side effects, such as files written, rows inserted, or messages sent, beside what is visible. Use stand-ins only where a production boundary already isolates an external system. When the safe path is a dry-run or test mode, observe files, network activity, and version-control refs to see what it actually skips. A dry-run can still touch the network or open a window.
- **Cleanup.** Tear down instances this run created. Stop the processes you started. Do not kill by process name. Cleanup removes instances and scratch state, and it leaves the evidence in the location the skill names.
- **Helpers.** Make every bundled script executable and show its command in the skill body.

## 3. Seed the feature map

Follow [references/feature-map-example/](references/feature-map-example/) to create a `features/README.md` index and one file per identified user-facing feature inside the generated skill. Start with the top three to five from routes, commands, menus, or docs.

Each feature file answers, from the user's point of view, what the feature is, how to reach it, how to drive it, and which observable end state proves it works. Use these four H2 headings, in order: `Sub-features`, `How to get to it (user POV)`, `Driving it with <driver>`, and `Gotchas`. Replace `<driver>` with the name of the driver from the interview. If the seed data lacks a precondition a journey needs, the journey reports a failure and the reason goes in that feature's `Gotchas`. Do not weaken the journey to make it pass. The map is the project's maintained verification source. A proof that drives one convenient entry point is incomplete when the map lists others.

Update the map in place when behavior changes.

## 4. Prove the generated skill once

Run the generated instructions end to end once: launch, doctor, drive one mapped feature, capture evidence, and clean up. One feature suffices initially. Confirm evidence still exists after cleanup. Fix failures in the generated skill within scope; report application or shared-environment failures unless repair is authorized. Run the generated cleanup after every failed attempt so a broken run does not leave processes or ports behind. An unexecuted skill remains a draft.

If you proved it in a stand-in for the real target, such as a container instead of a fresh machine or a local stack instead of a remote one, list every setup step the stand-in performed that the target will not. Those steps stay unverified until a run on the real target covers them.

## Report

Name the skill path, the feature you drove, the evidence path that survived cleanup, and any stand-in steps that remain unverified.
