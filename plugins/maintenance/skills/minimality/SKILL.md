---
name: minimality
description: Assess whether requirements, features, implementations or acceptance conditions are necessary. Use for minimality reviews and before adding or expanding connections to existing code, data or execution paths, even within one component. Skip routine local edits that leave interactions unchanged.
---

# Minimality

Start with what the user needs to achieve or learn. Preserve agreed outcomes.
A review and all methods it uses stay read-only. During authorized development,
decide before integration and continue within scope. The audit grants no
permissions and adds no approval or tracking requirement.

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

Routine local fixes that leave interactions unchanged need no extra audit.
Restoring the expected error message is one example. Calling a new fallback
service on that same error requires an audit before adding the call.

Only the audit can be skipped. Keep permission, safety and verification
gates. Never hardcode secrets, host settings or values owned elsewhere.
Use existing inputs. Real constants and sample data can stay local. Name
work by purpose instead of draft numbers. Preserve real version contracts.

Before adding or expanding any exact-content check (hash, checksum,
snapshot, golden file or direct comparison), name its owner and cite an
existing exact-byte contract, an explicit user request or an evidenced gap.
The proposal cannot justify itself. State what field or behavior checks
would miss. Without that basis, check only the required properties, such as
order and item preservation for the sorting demo.

When exact bytes matter, compare them directly if that meets the contract.
Use a digest only when required by a contract or consumer, or when it is
the only trusted expectation. Preserve required checks. A hash cannot
prove meaning.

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

Before pruning or classifying anything as disposable, check direct readers,
incoming links and anchors (including published ones), rollback dependencies
and required evidence. Leave unique evidence in place unless an authorized
owner retains it durably and readers and recovery paths still work. If any
of this is uncertain, including the destination or retention period, defer
only that removal.

Load only the applicable installed method for requested specialist work.
Use `prune-checks` for audits of existing checks, `doc-alignment`
for guidance and archives, and `housekeeping` only for authorized cleanup
of disposable artifacts. Keep experimental source out of that cleanup.
If a required method is unavailable, report the blocked step and continue
independent work.

For review, return the decision, evidence, simpler alternative and gaps
without changing anything. For implementation, verify the affected outcome
and any changed failure or recovery boundary. Reuse valid results.
