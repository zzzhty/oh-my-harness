---
status: accepted
---

# Pin source acquisition before refreshing targets

Bootstrap scripts require Git and a [validated interpreter](0010-venv-seeding-strategy.md). They acquire source and delegate projection to the CLI so all installs share ownership checks.

## Stable and development sources

- Stable defaults to the latest formal release. Verify the selected tag against `omh-<tag>.ref` and check out that exact commit. Local and non-GitHub sources require an explicit tag and pin.
- Development trusts the configured remote’s fetched `refs/heads/main`. Never fall back to a release. Fresh dev installs reject existing checkouts and release pins.
- Serialize managed updates per home in `<home>/repo`. Development updates use its `origin` unless `OMH_REPO` overrides one invocation. Persist explicit mode changes in `<home>/update-mode` only after successful verification. `--to` alone preserves mode and conflicts with `--dev`. See [installation and update modes](../../README.md#standalone-installation).

## Source cleanliness

Reject staged, unstaged, untracked and ignored files before fetch and after checkout. Never reset, stash or clean user work. Before switching, check the pinned tree against the index and reject malformed state or unsupported harnesses.

On POSIX, preflight target support and explicit shell setup in staging before publishing a fresh checkout. This keeps preflight failures retryable. Apply a requested PATH change on the last target and retain that option in recovery commands.

After fetch and pin verification, the installer delegates all target lifecycle work to the pinned tree's `omh/bootstrap.py`. This is the required entrypoint for every supported source. Reject sources without it before publishing or switching the checkout. The invoking installer does not import private Python symbols from the destination. Forward `--force` across the entrypoint.

Refresh and verify every indexed target. On failure, exit nonzero and identify the target. Committed writes remain. Failed dev bootstrap must explain how to finish installation before selecting dev mode.
