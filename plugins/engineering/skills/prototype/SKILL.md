---
name: prototype
description: Build a throwaway prototype to answer a design question. Use when the user wants to sanity-check whether a state model or logic feels right, or explore what a UI should look like.
---

# Prototype

A prototype is **throwaway code that answers a question**. The question decides the shape.

## Pick a branch

Identify which question is being answered — from the user's prompt, the surrounding code, or by asking if the user is around:

- **"Does this logic / state model feel right?"** → [LOGIC.md](LOGIC.md). Build an interactive demo with free-play actions and guided scenarios for the state model.
- **"What should this look like?"** → [UI.md](UI.md). Build the smallest UI prototype that answers the design question. Use multiple variants and a switcher only when comparing materially different designs is part of the question.

Choose the branch before choosing the presentation surface. If the question is genuinely ambiguous and the user isn't reachable, default to whichever branch better matches the surrounding code (a backend module → logic; a page or component → UI) and state the assumption at the top of the prototype.

## Choose the presentation surface

For an in-conversation exploration, prefer the current harness's native interactive visualization capability (in Codex, `visualize` when exposed and usable in this session). Follow its own rendering instructions. Do not create an additional standalone HTML page or UI framework merely to present the same demo. A harness name alone does not establish capability; do not install plugins or assume undocumented renderers.

For an explicitly requested standalone artifact, a prototype requiring the actual project page, or when the native capability is unavailable or cannot demonstrate the required behavior, use the selected branch's file-based workflow. An inline visualization is not evidence that a real project route works.

In either surface, reuse composable controls and their styling defaults; show the state and actions that answer the question first, with secondary details on demand. In standalone HTML without an existing design system, use system typography, semantic colors, a responsive layout and native controls. Add custom controls only when needed for the experiment; do not import a separate report template or UI library just for styling.

## Rules that apply to both

1. **Local and isolated by default.** Use fake or sanitized data in the current conversation, a local scratch artifact or an isolated development surface. Do not expose an existing route on a shared instance, deploy, publish or send an artifact without authorization. A shareable file or URL is a format, not permission to share it. Production integration requires its own authorized scope.
2. **Throwaway from day one, and clearly marked as such.** For project files, locate the prototype code close to where it will actually be used (next to the module or page it's prototyping for) so context is obvious — but name it so a casual reader can see it's a prototype, not production. For throwaway UI routes, obey whatever routing convention the project already uses; don't invent a new top-level structure.
3. **Trivial to run.** An inline prototype is usable in the conversation. A project UI prototype starts from one command in the project's task runner — `pnpm <name>`, `python <path>`, `bun <path>`, etc. A standalone logic demo is a single HTML file the user double-clicks. Either way, no thinking required to start it.
4. **No persistence by default.** State lives in memory. Persistence is the thing the prototype is _checking_, not something it should depend on. If the question explicitly involves a database, hit a scratch DB or a local file with a clear "PROTOTYPE — wipe me" name.
5. **Skip the polish.** No tests, no error handling beyond what makes the prototype _runnable_, no abstractions. The point is to learn something fast.
6. **Surface the state.** After every action (logic) or on every variant switch (UI), print or render the full relevant state so the user can see what changed.
7. **Capture the answer.** Record the question, verdict and runnable evidence location (artifact path or accessible conversation reference); preserve available evidence within the authorized scope; if the inline result cannot be replayed, say so and retain the chosen behavior without inventing an evidence link. Record the chosen behavior as a replayable condition/action → observable result → verification criterion for implementation, not just a variant label. Create or publish a branch only when that operation is authorized. Update an issue with the result only when that issue update is authorized. Folding a validated decision into production code is separate work unless already in scope; a prototype does not require a new directory or round-trip handoff.
