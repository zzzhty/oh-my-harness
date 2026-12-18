---
status: accepted
---

# Pin source acquisition before refreshing targets

Bootstrap scripts require Git and a [validated interpreter](0010-venv-seeding-strategy.md). They acquire source and delegate projection to the CLI so all installs share ownership checks.

## Stable and development sources

- Stable defaults to the latest formal release. Verify the selected tag against `omh-<tag>.ref` and check out that exact commit. Local and non-GitHub sources require an explicit tag and pin.
- Development trusts the configured remote’s fetched `refs/heads/main`. Never fall back to a release. Fresh dev installs reject existing checkouts and release pins.
- Serialize managed updates per home in `<home>/repo`. Development updates use its `origin` unless `OMH_REPO` overrides one invocation. Persist explicit mode changes in `<home>/update-mode` only after successful verification. `--to` alone preserves mode and conflicts with `--dev`. See [installation, mode selection and older clients](../../README.md#standalone-installation).

## Source cleanliness

Reject staged, unstaged, untracked and ignored files before fetch and after checkout. Never reset, stash or clean user work. Before switching, check the pinned tree against the index and reject malformed state or unsupported harnesses.

Refresh and verify every indexed target. On failure, exit nonzero and identify the target. Committed writes remain. Failed dev bootstrap must explain how to finish installation before selecting dev mode.
