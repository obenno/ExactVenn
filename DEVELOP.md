# DEVELOP.md

## Current State

- Initialized this directory as a Git repository.
- Renamed the initial branch from `master` to `main`.
- Created persistent `main`, `dev`, and `feature/setup-development-policy` branches after the initial commit existed.
- Merged `feature/setup-development-policy` into `dev` and deleted the merged feature branch.
- Added project collaboration rules to `AGENTS.md`, including branching and development-tracking policy.
- Created this development log so implementation changes, validation steps, and remaining work can be tracked alongside code changes.
- Started `feature/publication-vennplot` from `dev` to polish generated Venn diagrams for scientific-publication style output.

## Branching Status

- Target long-lived branches are `main` for release-ready code and `dev` for integration and pre-release stabilization.
- Feature work should happen on dedicated feature branches before merging into `dev`.
- Current setup policy work is integrated on `dev`; `main` remains the release-ready baseline until `dev` is promoted.

## Validation

- `pixi run check-python` passes after the publication Venn plot renderer changes.
- `pixi run build-frontend` passes after the publication Venn plot renderer changes.
- A direct render smoke test with three sources produced PNG bytes and the expected seven exact regions.
- Browser verification confirmed that editing a source and clicking `Render figure` posts the edited payload and updates the union count.
- Future code changes should continue to use the Pixi commands documented in `AGENTS.md`.

## Venn Plot Polish

- Updated the matplotlib Venn renderer to use a cleaner journal-style white canvas instead of a warm app-branded background.
- Switched set colors to a colorblind-safe scientific palette based on blue, vermillion, green, purple, and orange.
- Added a publication-style title, subtitle, and technical footnote.
- Added direct exact-region value labels inside 1-, 2-, and 3-set diagrams where geometry has stable label positions.
- Kept 4- and 5-set diagrams focused on set labels and the all-set overlap value because other schematic high-order overlaps are too crowded for reliable direct labels.
- Removed the redundant exact-region table from the exported plot because the app already displays the same data in the `Non-empty exact regions` table.

## UI Polish

- Replaced implementation-focused hero copy with scientific-workflow messaging centered on exact intersections, auditable summaries, and manuscript-ready exports.
- Clarified input labels, placeholders, buttons, and table headings so users understand deduplication, accepted delimiters, export resolution, and the purpose of the intersection table.
- Aligned UI colors with the publication plot palette and shifted the app shell toward a restrained manuscript-preparation visual tone.
- Removed user-facing references to framework/runtime details and avoided technical marketing copy in primary descriptions.
- Fixed `Render figure` and PNG download to build the plot payload at action time instead of using a stale reactive payload object.
- Added a plot-frame spinner overlay during rendering and an `Updated HH:MM:SS` status pill after each successful figure refresh.

## Remaining Work

- Merge feature work into `dev` first, then merge `dev` into `main` only when release-ready.
