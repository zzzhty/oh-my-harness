# Artifact Identity Checks

Apply this only when curation touches a digest, checksum, pinned revision, or
artifact identity comparison. Reuse the repository's verifier and trust inputs;
do not introduce a second verifier just to compare the outputs.

- **Identify the comparison.** Name the actual object (for example, a Git
  commit, rendered package, or installed file), where the expected identity
  comes from, and the stage that makes the decision. An expectation generated
  from the very object being checked cannot independently verify that object.
- **Deduplicate within a boundary.** Consolidate comparisons of the same object
  and expectation at the same stage only when no caller loses an independent
  check, failure signal, or stop before mutation. Reusing implementation is
  not the same as skipping a check at another boundary.
- **Keep distinct boundaries.** For example, a release ref can bind a tag to
  a source commit, a package digest can identify delivered bytes, and a
  receipt can detect later drift in installed files. Matching at one stage
  says nothing about the others. An identity match is not proof of behavior
  or, by itself, of origin.
- **Prove rejection, not just success.** In a disposable fixture, make the
  candidate and a known expectation disagree. Verify that the owning command
  reports the mismatch and preserves its stop boundary. Preserve missing or
  malformed expectation cases when they have their own contract.

For artifact provenance and trusted expectations, see
[SLSA artifact verification](https://slsa.dev/spec/v1.2/verifying-artifacts).
