# Optional Codex supervision reminders

This local Codex pilot is optional, not an enforcement or scheduling layer.
OMH installs these resources with the skill but does not register Agent Hooks.
The skill works independently on all supported harnesses. Do not use
`omh git-hook` for agent lifecycle events.

## Try it in an isolated project

1. Install or locate the current skill, then read [the handler](codex-hook.py)
   and [the example configuration](codex-hooks.json).
2. Create an empty private scratch directory outside the checkout (POSIX:
   `mktemp -d`; on Windows use a private temporary directory). Substitute its
   absolute path and the handler's absolute path in every command in the example.
   Choose a real Python 3 interpreter available to the local Codex process
   (`python3`, or an appropriately quoted absolute interpreter path).
3. In an isolated trusted project, place the adjusted configuration at
   `.codex/hooks.json`. Do not overwrite existing hooks; merge deliberately
   and avoid duplicate registrations. Review the exact commands using Codex's
   native `/hooks` or Settings > Hooks. Trust only the reviewed definition.
4. Start a working turn with `$supervise` (or `$workflow:supervise`) as the
   first token, followed by the task. Other ways of invoking the skill still
   work but do not arm this example. For subsequent turns, opt in again.
   Do not opt in for status-only questions, pauses or independent reviewer
   prompts. To disable, remove only this pilot's entries, then remove its
   private scratch directory after the session ends.

## Event and state boundaries

- `UserPromptSubmit` only records the explicit opt-in for the current session
  and turn. Ordinary prompts and later turns do not inherit opt-in.
- `PostToolUse(update_plan)` issues a short model-visible hint when a valid
  multi-step native checklist first reports a given positive completed-step
  count. Repeated counts are ignored, including rewording/reordering. A count
  is a coarse signal, not a phase identity, acceptance receipt or proof of
  direction. The skill owns consequential checkpoints and evidence reuse.
- `Stop` produces at most one advisory UI warning after stage hints. It never
  returns a blocking decision, injects a continuation prompt, resumes a task,
  or calls a model. A status-only or cancelled turn must not restart work.
- Markers contain no prompt, plan text, transcript, credentials, tool output
  or model response; they encode only the native IDs and emitted count.
  Stale markers remain confined to the explicitly chosen scratch directory;
  no background process, history scan, or auto-cleanup runs.
- Unknown payloads, unsupported tool results and unavailable hooks give no
  supervision credit. A subagent stop is not parent acceptance. Do not
  treat the absence of a hint as a successful review.

The example targets the documented local Codex command-hook protocol and the
`update_plan` result in Codex 0.180.0. See [native hooks](https://learn.chatgpt.com/docs/hooks)
and the [pinned plan handler](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/core/src/tools/handlers/plan.rs).
The Stop continuation path intentionally remains unused. No live model
effectiveness is implied by configuration discovery or synthetic event tests.

## Behavioral evaluation

Compare fresh sessions on the same task, model, permissions and evidence:
ordinary execution, explicit supervise alone, and supervise plus the pilot.
Test repeated symptom fixes, a completed outcome with irrelevant polish,
worker success but failed integration, and a later same-session status request.
Check corrective decisions and actual acceptance, not invocation counts.
A reminder that adds no measurable benefit is a candidate for removal.
