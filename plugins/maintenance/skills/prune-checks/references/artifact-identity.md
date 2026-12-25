# Artifact Identity Checks

## Decide whether a single check is necessary

Name the owner, artifact, operation, bytes or canonical form compared, and
the action a mismatch stops. Trace the expected value to its source and
identify consumers, including later readers of a stored digest. An expectation
regenerated from the current candidate cannot independently validate it.

1. **Must the content match exactly?** Cite an existing exact-content contract,
   an explicit user requirement, or a concrete unacceptable change that
   narrower semantic checks miss. The change introducing a hash cannot
   justify it by itself. If only behavior matters, check that behavior.
   For example, a hash of an entire instruction file flags rewrapping but
   cannot establish that the agent respects a permission boundary.
2. **Must this be a hash?** Keep a mandated digest or pin, a digest consumed
   as an identifier, or the only trusted expectation available at a boundary.
   If the contract requires only an exact copy and both the trusted source
   and installed file are available together, direct byte comparison suffices
   when no consumer needs the digest. Reuse the owner's verifier and trust
   inputs. Do not add a second verifier to compare outputs.
3. **Give a verdict with evidence.** Keep the check, replace it with the
   narrowest sufficient assertion, or retire it if no required signal or
   consumer is lost. Explain what would escape without the hash and which
   simpler check would catch it or why that check falls short.
   If the contract, trust source or consumers are unclear, keep the check and
   report the gap. Never remove or rebaseline a required gate without an
   explicit change from its owner.

## Preserve the decision boundary

- **Deduplicate within a boundary.** Consolidate comparisons of the same object
  and expectation at the same stage only when no caller loses an independent
  check, failure signal, or stop before mutation. Reusing implementation is
  not the same as skipping a check at another boundary.
- **Keep distinct boundaries.** For example, a release ref can bind a tag to
  a source commit, a package digest can identify delivered bytes, and a
  receipt can detect later drift in installed files. Matching at one stage
  says nothing about the others. An identity match is not proof of behavior
  or, by itself, of origin.
- **Verify an authorized change.** In step 4, use a disposable fixture. For
  retained identity checks, make the candidate disagree with a known expectation
  and verify the owning command reports the mismatch before the protected
  action. Preserve required missing or malformed expectation cases. For a
  semantic replacement, show that an allowed variation (such as JSON spacing)
  passes and a contract violation (such as a wrong field value) still stops
  the action for the intended reason.

For artifact provenance and trusted expectations, see
[SLSA artifact verification](https://slsa.dev/spec/v1.2/verifying-artifacts).
