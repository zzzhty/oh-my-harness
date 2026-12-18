---
status: accepted
---

# Use content-derived plugin distribution identities

Use `<VERSION>+codex.<generation>` so a package changes identity when its contents change within a release. Compare content, never the largest version number. [Target drift](0004-sole-standalone-distribution.md) is a separate check.

The [canonical hash](../../scripts/plugin_package_identity.py) supplies the first 16 SHA-256 hex digits. It covers sorted POSIX paths, directories and payloads, normalizes UTF-8 CRLF, preserves binary bytes and substitutes a base-version placeholder in the manifest. It excludes modes, timestamps and transient caches and rejects links, reparse points, unsupported entries and case collisions.

[Generate and verify](../../README.md#versions-and-validation) the manifests and ledger together. The ledger records full digests, versions and bundle identity.
