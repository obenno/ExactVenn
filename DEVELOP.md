# DEVELOP.md

## Current State

- Initialized this directory as a Git repository.
- Renamed the initial branch from `master` to `main`.
- Created persistent `main`, `dev`, and `feature/setup-development-policy` branches after the initial commit existed.
- Merged `feature/setup-development-policy` into `dev` and deleted the merged feature branch.
- Added project collaboration rules to `AGENTS.md`, including branching and development-tracking policy.
- Created this development log so implementation changes, validation steps, and remaining work can be tracked alongside code changes.

## Branching Status

- Target long-lived branches are `main` for release-ready code and `dev` for integration and pre-release stabilization.
- Feature work should happen on dedicated feature branches before merging into `dev`.
- Current setup policy work is integrated on `dev`; `main` remains the release-ready baseline until `dev` is promoted.

## Validation

- No application build or syntax validation has been run for this setup-only change.
- Future code changes should use the Pixi commands documented in `AGENTS.md`.

## Remaining Work

- Merge feature work into `dev` first, then merge `dev` into `main` only when release-ready.
