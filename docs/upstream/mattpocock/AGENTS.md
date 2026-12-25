## Matt Pocock local edition

This upstream selection is maintained by oh-my-harness. Its selected skills across the functional packages may be revised locally; README.md records the upstream baseline and attribution. [ADR 0002](../../adr/0002-maintain-a-local-mattpocock-selection.md) defines local selection and ownership.

- Edit the owning skill and its references together. Preserve existing invocation policies unless the task explicitly changes them.
- Resolve skill-relative resources from the selected skill directory. If a required resource is missing, report its path rather than substituting another skill's resource.
- For upstream updates, follow [README.md — Upstream updates](README.md#upstream-updates): compare upstream revisions against the local edition, select changes, and record decisions and deferred work. Preserve local adaptations and attribution. Do not import the complete upstream tree.
- Follow the root validation and generation workflow. Installed caches and harness projections remain generated outputs.
