# DEVELOP.md

## Current State

- Initialized this directory as a Git repository.
- Renamed the initial branch from `master` to `main`.
- Added project collaboration rules to `AGENTS.md`, including branching and development-tracking policy.
- Created this development log so implementation changes, validation steps, and remaining work can be tracked alongside code changes.

## Branching Status

- Target long-lived branches are `main` for release-ready code and `dev` for integration and pre-release stabilization.
- Feature work should happen on dedicated feature branches before merging into `dev`.
- The repository has no commits yet, so Git cannot persist multiple branch refs until an initial commit exists.
- Current setup work is on `feature/setup-development-policy` and should be committed and merged according to the policy.

## Validation

- No application build or syntax validation has been run for this setup-only change.
- Future code changes should use the Pixi commands documented in `AGENTS.md`.

## Remaining Work

- Create the initial baseline commit when ready.
- Create persistent `dev` and feature branch refs after the initial commit exists.
- Merge feature work into `dev` first, then merge `dev` into `main` only when release-ready.
