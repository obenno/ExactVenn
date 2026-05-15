# ShinyVenn Lab

ShinyVenn Lab is a Python-backed Venn analysis app with a Svelte frontend. It supports 1-5 input sources, exact intersection summaries, percentage-scaled labels, 300+ DPI PNG export, and an LLM chat panel that analyzes the current result.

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
docker build -t shinyvenn-lab .
docker run --rm -p 8000:8000 shinyvenn-lab
```

Open `http://127.0.0.1:8000`.

## LLM Key Safety

The frontend never stores API keys in `localStorage` or embeds them in download files. When a user saves a key, the browser sends it to the local backend over the app connection. The backend stores it with the OS keyring when available. If keyring storage is unavailable, it falls back to a user-only permissions file under the local user config directory.

The chat endpoint does not return stored keys, and requests avoid logging secrets. The LLM receives only the result summary by default; users can opt in to include raw source item samples in chat context.

## Data Format

Each source accepts newline, comma, semicolon, or tab separated values. Values are trimmed and deduplicated per source before plotting.
