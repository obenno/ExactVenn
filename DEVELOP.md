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

- Architecture requirement: all source parsing, deduplication, exact-region analysis, SVG plotting, label layout, selected-region TSV export, and PNG export must execute client-side in the browser. The FastAPI backend must stay limited to static asset serving plus `/api/health` and must not receive source lists or plot payloads.
- Updated the Venn renderer to use a cleaner journal-style white canvas instead of a warm app-branded background.
- Switched set colors to a colorblind-safe scientific palette based on blue, vermillion, green, purple, and orange.
- Removed embedded title, subtitle, and technical footnote from the downloaded PNG so exports remain figure-only.
- Added direct exact-region value labels inside 1-, 2-, and 3-set diagrams where geometry has stable label positions.
- Added 4- and 5-set schematic label maps so dense high-order diagrams can expose all exact-region labels directly on the SVG while the table remains the complete audit trail.
- Temporarily disabled 5-set Venn output in the UI and client renderer, capping supported plots at four sources while retaining the previous 5-set work in history for a future revisit.
- Added an optional figure title input. Blank title remains the default; nonblank titles render into the client-generated SVG/PNG export.
- Removed the redundant exact-region table from the exported plot because the app already displays the same data in the `Intersection Table`.

## UI Polish

- Replaced implementation-focused hero copy with scientific-workflow messaging centered on exact intersections, auditable summaries, and manuscript-ready exports.
- Clarified input labels, placeholders, buttons, and table headings so users understand deduplication, accepted delimiters, export resolution, and the purpose of the intersection table.
- Aligned UI colors with the publication plot palette and shifted the app shell toward a restrained manuscript-preparation visual tone.
- Removed user-facing references to framework/runtime details and avoided technical marketing copy in primary descriptions.
- Fixed `Render figure` and PNG download to build the plot payload at action time instead of using a stale reactive payload object.
- Added a plot-frame spinner overlay during rendering and an `Updated HH:MM:SS` status pill after each successful figure refresh.
- Added an intersection inspector: selecting a row in the intersection table shows that exact region's item list in a separate table.
- Added invisible plot hotspots for legacy area inspection where stable; inline SVG region labels are the primary plot-selection mechanism for dense 4- and 5-source diagrams.
- Added an in-app interaction hint telling users to click a Venn diagram area or an `Intersection Table` row to inspect exact items.
- Added selected-region item pagination at 10 items per page, shown only when the selected region has more than 10 items.
- Added headerless selected-region TSV export in pasteable one-item-per-line format.
- Moved figure context into a web caption below the preview: source count, union size, percentage denominator, and schematic-geometry caveat.
- Added figure style customization for publication output, including scientific color presets, editable fill colors, fill opacity, stroke color, stroke width, set-label visibility, region-label visibility, and label font sizes.
- Replaced the region-label dropdown with a three-option switch for count, percentage, or both.
- Made exact-region labels explicit by listing excluded sources, so pairwise areas in 3+ set diagrams read as small exclusive regions such as `A ∩ B, excluding C`.
- Updated Venn SVG labels to use plain text without white boxes or borders, split count-and-percentage labels across two rows with bracketed percentages, place region values more tightly inside their exact regions, and move source labels farther outside the circles.
- Adjusted two-source Venn source label positions closer to the circles while keeping the three-source spacing unchanged.
- Show zero-count exact regions in the Venn labels, plot hotspots, intersection table, selected-region inspector, and assistant aggregate context.
- Retuned three-source pairwise-only label and hotspot positions so `A ∩ B, excluding C` and the other pairwise-exclusive regions sit away from the central all-set overlap.
- Added hover-only black SVG label borders for intersection/region labels only while keeping source labels borderless.
- Rendered the SVG inline instead of through an `<img>` tag so hover-only intersection label borders can work in the browser; region labels now carry `data-region-id` for click/keyboard selection.
- Removed focusable SVG group roles from region labels to avoid browser focus artifacts after clicking labels; table rows remain keyboard-selectable.
- Added explicit transparent/none fills to SVG label hitboxes and borders so Chrome cannot repaint hover rectangles as black filled shapes after clicking.
- Switched inline SVG region label selection to delegated container click handling so clicks continue to update the `Intersection Table` and `Selected Region Items` after SVG re-renders.
- Encoded SVG `data-region-id` attributes with `encodeURIComponent()` and decode them on click so hidden control characters used in internal region IDs do not make the SVG invalid during browser PNG export.
- Verified SVG region-label click selection in Chrome for 2-, 3-, 4-, and 5-source inputs with deterministic datasets. Two-source plots expose 3 clickable exact-region labels, three-source plots expose 7, four-source plots expose 15, and five-source plots expose 31 while all exact regions remain selectable from the `Intersection Table`.
- Updated the plot interaction hint to say region labels, not arbitrary diagram areas, are directly clickable; the table remains the complete selector for every exact region.
- Expanded the 4-/5-source SVG viewBox and moved 4-source set labels into an outer label gutter so four-input plots have enough room for source labels instead of placing labels on top of ellipse edges.
- Reworked 4-source plots to use a ggvenn/Datanovia-style four-ellipse flower layout with all 15 exact-region labels rendered directly on the SVG, including zero-count regions and clickable label hitboxes.
- Tuned the 4-source ellipse centers, tilt, and aspect ratio closer to the Datanovia ggvenn reference: wider left/right lobes, flatter side ellipses, and a broader top pair.
- Replaced the hand-tuned 4-source ellipse approximation with scaled coordinates from ggvenn's `gen_circle_4()`/`gen_text_pos_4()` geometry so the circle placement matches the Datanovia reference much more closely.
- Reworked 5-source plots to follow the provided `venn.png` organization: one upper vertical ellipse, one right-side tilted ellipse, one broad upper-left side ellipse, and two lower diagonal ellipses centered around a shared five-way overlap. Five-source exports use the normal landscape figure canvas and all 31 exact-region labels remain rendered and selectable client-side using the app's existing color styles.
- Retuned the 5-source label layout so the source labels sit outside the ellipses and the exact-region labels stay inside the overlap map, matching the reference image's organization more closely.
- Added a `Datanovia ggvenn` scientific preset using the reference image palette (`#0073C2`, `#EFC000`, `#868686`, `#CD534C`) with black outlines.
- Improved cross-browser SVG text consistency by removing `dominant-baseline`, using explicit multiline baseline positions, switching labels to a metric-stable sans-serif stack, and slightly enlarging hover hitboxes.
- Moved source parsing, exact-region counting, SVG preview rendering, and PNG export to browser-side TypeScript so user source identifiers are not posted to the backend.
- Replaced the LLM interpretation panel with a privacy panel because raw source identifiers must not be uploaded to external APIs.
- Added a browser-only BYOK assistant that loads provider/model metadata from `https://models.dev/api.json` for OpenAI, Anthropic, Google Gemini, Kimi/Moonshot, MiniMax, DeepSeek, and GLM/Zhipu. It also supports one custom/local endpoint with an OpenAI-compatible vs Anthropic-compatible API type switch, supports OpenAI-compatible, Anthropic Messages, and Gemini `generateContent` API shapes, builds anonymized aggregate prompts, and automatically attaches an anonymized locally generated PNG for image-capable models.
- Removed the AI assistant panel from the UI while the workflow is being revised.
- Renamed the user-facing product from `ShinyVenn` to `ExactVenn` to avoid implying a relationship with the Python/R Shiny framework.
- Polished the visible app copy around list comparison, exact overlaps, browser-local privacy, and export-focused wording.

## Docker Packaging

- Hardened the Dockerfile for production-style image builds: it now pins a Pixi image version compatible with the current lockfile, dependency layers are cached from lockfiles, frontend dependencies install with `npm ci`, runtime copies only the backend and built frontend assets, the app runs as a non-root `exactvenn` user, and the image includes a `/api/health` container health check.
- Expanded `.dockerignore` so local reference images, logs, generated frontend assets, virtual environments, and secrets do not enter the Docker build context.
- Added a GitHub Actions release workflow that builds the Dockerfile with Buildx and publishes images to GitHub Container Registry at `ghcr.io/obenno/exactvenn` when a GitHub release is published. Release tags get version tags; non-prerelease releases also update `latest`.
- Documented the current GHCR billing note in `README.md`: container image storage and bandwidth are currently free for private repositories too, while the workflow's Buildx cache uses GitHub Actions cache/storage separately.

## Identity Assets

- Added an ExactVenn app icon system based on four translucent scientific-palette ellipses converging on a precise central overlap. The editable source is `frontend/public/icon.svg`, with generated PNG variants for favicon, app icon, and manifest use.
- Linked the icon assets and web manifest from `frontend/index.html`; documented the visual direction in `docs/design/icon-philosophy.md`.
- Added the ExactVenn logo to the visible app hero and tightened the main page UX with a workflow step rail, clearer action grouping, list-count affordance, skip link, improved focus/touch states, more descriptive ARIA labels, responsive control stacking, and safer table overflow on narrow screens.
- Fixed FastAPI static serving so dist-root files such as `/icon.svg`, `/favicon.png`, `/icon-192.png`, and `/site.webmanifest` return their actual assets instead of the SPA fallback HTML.

## Remaining Work

- Privacy requirement: source list data and user inputs must remain fully client-side. Do not upload source identifiers to the FastAPI backend or any LLM endpoint. BYOK assistant requests may send only anonymized aggregate summaries and anonymized locally rendered figures unless the privacy design is explicitly revised.
- Merge feature work into `dev` first, then merge `dev` into `main` only when release-ready.
