---
name: codebase-design
description: Shared vocabulary for deep-module design. Use for interface and seam decisions, testability, or when another skill needs this vocabulary. When the user explicitly asks to find architectural friction in existing code, follow ARCHITECTURE-REVIEW.md. Loading this skill for vocabulary does not start that review or an HTML report.
---

# Codebase Design

Design deep modules: substantial behaviour behind a small interface at a clean, testable seam.

## Glossary

- **Module:** implementation plus interface, at any scale.
- **Interface:** everything a caller must know: types, invariants, ordering, errors, configuration and performance, not just public methods or a TypeScript keyword.
- **Implementation:** internals. **Adapter:** a concrete implementation of an interface at a seam; describes role, not depth.
- **Seam** (Michael Feathers): where behavior can vary without editing that location. Distinguish internal/private seams, external seams and domain bounded contexts.
- **Depth:** behaviour per unit of interface a caller or test must learn, not a ratio of lines. Depth is a property of the interface, not the implementation; shallow interfaces expose nearly all implementation complexity. A deep module may compose small swappable internals.
- **Leverage:** more capability per unit of interface. **Locality:** concentrate knowledge, change, bugs and verification in one place.

## Principles

- Deletion test: if removing a module makes complexity vanish, it was a pass-through; if complexity reappears across callers, it earns its keep.
- Prefer tests through the caller's interface; use a private seam for a distinct contract higher-level tests miss.
- Justify indirection by real variation or test needs, not adapter quotas. Accept dependencies rather than constructing them inside operations when a seam is needed, separate computation from effects where it clarifies the contract, and keep observable integration coverage.
- Reduce interface methods and parameters; hide complexity from callers without ignoring the repository's own domain terminology.

## Going deeper

- [DEEPENING.md](DEEPENING.md): dependency categories, seam choices and regression coverage.
- [DESIGN-IT-TWICE.md](DESIGN-IT-TWICE.md): compare materially different interfaces by depth, locality and seam placement; independent designs only when useful and authorized.
- [ARCHITECTURE-REVIEW.md](ARCHITECTURE-REVIEW.md): only when explicitly asked to review existing architectural friction. Loading vocabulary does not start that review or an HTML report.
