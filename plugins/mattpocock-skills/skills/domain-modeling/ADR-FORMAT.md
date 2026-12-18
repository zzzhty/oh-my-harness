# ADR Format

Use the repository's existing ADR location, numbering and template first. The conventions below are defaults only when no owner exists; creating a decision record follows the main skill's write scope.

ADRs live in `docs/adr/` and use sequential numbering: `0001-slug.md`, `0002-slug.md`, etc.

Create the `docs/adr/` directory lazily — only when the first ADR is needed.

## Template

```md
# {Short title of the decision}

{1-3 sentences: what's the context, what did we decide, and why.}
```

That's it. An ADR can be a single paragraph. The value is in recording *that* a decision was made and *why* — not in filling out sections.

## Optional sections

Only include these when they add genuine value. Most ADRs won't need them.

- **Considered Options** — only when the rejected alternatives are worth remembering
- **Consequences** — only when non-obvious downstream effects need to be called out

## When a decision is replaced

Keep current decisions in the working tree and historical rationale in Git. For an accepted replacement, record the current choice and why it replaces the previous one. When provenance matters, add one link to the old path at a retained, reader-accessible commit **before** deletion. Do not reproduce the old rationale, create a new archive, leave a placeholder by default, or maintain a chain of replacements. An edit that does not replace a decision can update its existing record.

In an authorized decision update, use `maintenance:doc-alignment` for the scoped deletion checks. Remove a fully replaced ADR from the current tree in the same change once removal is in scope and checks pass; update current navigation and references to the governing record. If a check blocks deletion, keep the affected record rather than forcing migration. Preserve any stricter repository retention or approval rules. This default does not authorize bulk cleanup or change when a team lands its docs relative to code.

## Numbering

Allocate the successor number before removing any old ADRs. Do not reuse a known prior ID.

## When to offer an ADR

Apply the three-part decision gate in [the main skill](SKILL.md#offer-adrs-sparingly). The examples below are candidates, not exceptions to that gate or write authorization.

### What qualifies

- **Architectural shape.** "We're using a monorepo." "The write model is event-sourced, the read model is projected into Postgres."
- **Integration patterns between contexts.** "Ordering and Billing communicate via domain events, not synchronous HTTP."
- **Technology choices that carry lock-in.** Database, message bus, auth provider, deployment target. Not every library — just the ones that would take a quarter to swap out.
- **Boundary and scope decisions.** "Customer data is owned by the Customer context; other contexts reference it by ID only." The explicit no-s are as valuable as the yes-s.
- **Deliberate deviations from the obvious path.** "We're using manual SQL instead of an ORM because X." Anything where a reasonable reader would assume the opposite. These stop the next engineer from "fixing" something that was deliberate.
- **Constraints not visible in the code.** "We can't use AWS because of compliance requirements." "Response times must be under 200ms because of the partner API contract."
- **Rejected alternatives when the rejection is non-obvious.** If you considered GraphQL and picked REST for subtle reasons, record it — otherwise someone will suggest GraphQL again in six months.
