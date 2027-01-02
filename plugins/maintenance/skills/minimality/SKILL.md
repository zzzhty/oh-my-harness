---
name: minimality
description: Assess whether requirements, features, implementations or acceptance conditions are necessary. Use for minimality reviews and before adding or expanding connections to existing code, data or execution paths, even within one component. Skip routine local edits that leave interactions unchanged.
---

# Minimality

Preserve the requested outcome. A review and all methods it uses stay read-only. During authorized development decide before integration. The audit adds no permissions, approval or tracking requirement.

## Choose the scope

Judge the combined effect of the work, including indirect consumers.
A small, isolated, low-risk experiment may skip the audit only if it
answers a bounded question and can be undone independently. Learning is
sufficient. For larger, risky or uncertain changes, even in isolation,
assess the affected decisions before proceeding. Scale the depth to cost,
risk and reversibility. Trace uncertain or sensitive effects before acting.

Audit a new or expanded connection in either direction before making it,
even within one component. A standalone sorting demo with synthetic data
can qualify for the exception above. A one-line ranking branch inside the
existing sorter still requires an audit even when disabled. The same goes
for importing a private helper, sharing data, registering the demo behind
a flag or placing it where it is automatically discovered or published.
Include changes to defaults, build, release and acceptance paths.

Routine fixes leaving interactions unchanged need no audit; a new fallback service does.

Only the audit can be skipped; permission, safety and verification still apply. Never hardcode secrets, environment-specific or externally owned values; use existing inputs or configuration. Name by purpose, not draft counters; preserve real version contracts.

Before adding or expanding any exact-content check (hash, checksum,
snapshot, golden file or direct comparison), name its owner and cite an
existing exact-byte contract, an explicit user request or an evidenced gap.
State what field or behavior checks would miss; otherwise check only required properties. The proposal cannot justify itself.

Use direct comparison for exact bytes unless a digest is required or is the only trusted expectation. A hash cannot prove meaning.

## Audit the affected decision

1. Name the specific loss if the item were omitted. What wrong result would
   pass without an acceptance criterion? What cannot be learned or delivered
   while an experiment stays separate?
2. Trace callers, shared state, defaults, failure paths and rollback as
   relevant. Compare omission, reuse, a smaller change and the proposal
   against the same outcomes and constraints.
3. Proceed with the simplest sufficient option when the need is supported
   and its effects are bounded. Otherwise defer the unsupported addition,
   identify the missing evidence or decision and continue independent work.
   Reuse the assessment until its assumptions change.

For existing items, check indirect users, commitments, recovery paths and
experiment status. Low usage, no callers or a negative result alone never
justify deletion. Preserve experiments unless retirement is confirmed.
Remove an item only with clear ownership and authorization, after showing
its purpose ended or a verified alternative covers it without loss to
consumers. Reassess the remaining set after each proposed cut.

Before pruning, check direct readers, incoming links/anchors (including published ones), recovery and required evidence. Retain unique evidence with an authorized durable owner and preserve readers/recovery. If ownership, destination or retention is uncertain, defer only that removal.

Use `prune-checks` for existing checks, `doc-alignment` for guidance/archives and `housekeeping` for authorized disposable cleanup, never experimental source. Report unavailable required methods; continue independent work.

For review, return the decision, evidence, simpler alternative and gaps
without changing anything. For implementation, verify the affected outcome
and any changed failure or recovery boundary. Reuse valid results.
