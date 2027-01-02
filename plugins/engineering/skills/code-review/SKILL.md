---
name: code-review
description: Review a PR, commit range or work-in-progress changes against repository standards and the requested behavior, including staged, unstaged and untracked work in scope.
---

# Code Review

Review read-only along two axes: **Standards** (repository rules) and **Spec** (requested behavior). Keep both visible; missing tracker configuration grants no setup or external-write authority.

## Scope and evidence

- Resolve and record the requested refs, starting commit, HEAD, target/merge-base and worktree status. Use endpoint diff for a commit range and merge-base diff for a PR/branch. Read linked commits for intent; infer the base from an unambiguous target. Ask only if ambiguity changes scope; distinguish an empty diff from invalid refs.
- For uncommitted or implementation review, inspect committed changes since the task's starting commit, staged and unstaged diffs separately, and relevant untracked files. Do not infer ownership from status or conceal pre-existing changes in a combined diff.
- Read the request/spec, originating PR/issue and applicable repository rules (including scoped AGENTS, CODING_STANDARDS.md and CONTRIBUTING.md if present). Follow existing tracker instructions; review against the stated request and disclose missing requirements rather than inventing them. Repository rules outrank preferences.
- Trace changed behavior through actual callers, dependencies and relevant tests. Check missing, incorrect and out-of-scope requirements. Use duplication, misplaced ownership or speculative abstractions as leads; report design smells only with concrete consequences and avoid repeating tooling findings; distinguish documented violations, judgment calls and pre-existing defects.

For explicitly requested change-impact analysis, trace plausible consequential effects beyond the diff (indirect consumers, pinned dependencies, timing/teardown, wire/data formats and failure paths). Identify the key safety assumption; prefer a small executable check of the actual interface when authorized, otherwise report it unproven. Record evidence and cleared risks.

Use independent read-only reviewers only when warranted and authorized. Give them exact scope, raw diff/spec/rules and a ban on writes. Collect actual reports; disclose incomplete or unavailable coverage.

## Report

Deduplicate and rank actionable findings by impact with Standards/Spec labels, location, trigger, consequence and supporting requirement or code path. Report scope changes and validation limits on both axes. No findings on one axis do not clear the other.
