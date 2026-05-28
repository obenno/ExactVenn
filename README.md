# ExactVenn

ExactVenn turns up to four private lists into a clear Venn diagram, exact overlap table, and publication-ready PNG. It supports browser-only parsing, percentage-scaled labels, an optional figure title, editable styling, and selected-region TSV export.

Source identifiers stay in the browser. Parsing, exact-region analysis, SVG rendering, and PNG export run client-side without uploading user input to the backend or any external service.

## Run With Pixi

Install frontend dependencies once:

```bash
pixi run install-frontend
```

For local development, run these in two terminals:

```bash
pixi run dev-backend
pixi run dev-frontend
```

Open `http://127.0.0.1:5173`.

For a production-style local run:

```bash
pixi run app
```

Open `http://127.0.0.1:8000`.

## Docker

Build and run from the pixi image:

```bash
docker build -t exactvenn .
docker run --rm -p 8000:8000 exactvenn
```

Open `http://127.0.0.1:8000`.

Release images are published to GitHub Container Registry when a GitHub release is published:

```bash
docker pull ghcr.io/obenno/exactvenn:latest
docker run --rm -p 8000:8000 ghcr.io/obenno/exactvenn:latest
```

Tagged releases are also available as `ghcr.io/obenno/exactvenn:<version>`. Prereleases do not update `latest`.

For private repositories, GHCR container image storage and bandwidth are currently free too. GitHub's general private Packages quota table, for example 500 MB storage and 1 GB monthly transfer on GitHub Free, does not currently apply to Container registry image storage/bandwidth. GitHub says it will provide at least one month notice before changing that policy. The release workflow's Buildx cache uses GitHub Actions cache/storage separately from GHCR.

## Privacy

The backend serves the built frontend and `/api/health` only. Do not add routes that upload source identifiers or selected-region items.

The assistant panel has been removed from the UI while that workflow is being revised.

## Data Format

Each source accepts newline, comma, semicolon, or tab separated values. Values are trimmed and deduplicated per source in the browser before plotting.
