# Codex Agent Support

The OMH standalone CLI is the sole distribution channel. OMH standalone installs skills, resources and the harness global-instructions file (`AGENTS.md`) from `agents/global-instructions.md`. Root `AGENTS.md` governs this repository.

Edit [the Codex support note](../agents/operating-principles.md) in source. OMH does not install it. Leave any copy at `$CODEX_HOME/agents/operating-principles.md` to its owner. Skills must work independently of this note. See [installation](../README.md#standalone-installation) and [ADR 0005](adr/0005-standalone-instruction-projection.md). Validate native discovery separately from file projection.

## Current Policy

Custom-agent presets are not installed by this support-file path. The `workflow` plugin's `$supervise` skill supervises bounded assignments whose prompts declare read-only permission or an exact disjoint write scope and checks their contribution to the parent outcome. When supervision is explicitly requested, it instantiates independent Planner, Monitor and Verifier assignments through native subagent controls, with shared acceptance criteria and evidence. It does not require persistent agents or fixed document names. Its invocation and delegation authority remain separate. No agent lifecycle hook is distributed; see the [native comparison](todo/subagent-orchestration-follow-up.md#native-comparison).

## Future Custom Agents

The [follow-up plan](todo/subagent-orchestration-follow-up.md) owns the evidence and design requirements for any future custom-agent presets.
