# AGENTS.md

## Project Shape

- Pixi is the source of truth for setup and task commands; use `pixi.toml`, not ad hoc `pip` or root `npm` commands.
- Backend entrypoint is `backend.app:app` (FastAPI). Core routes live in `backend/app.py`, plotting in `backend/venn.py`, LLM calls in `backend/llm.py`, and local key persistence in `backend/secrets.py`.
- Frontend is a Svelte 4 + Vite app under `frontend/`; `frontend/src/App.svelte` owns most UI state and `frontend/src/api.ts` is the API wrapper.
- Built frontend assets are served by FastAPI from `frontend/dist`; if that directory is missing, the backend serves a placeholder telling users to run `pixi run build-frontend`.

## Branching Policy

- Keep `main` clean, stable, and release-ready at all times.
- Use `dev` as the integration branch for feature hardening, cross-feature testing, and pre-release stabilization.
- Create a dedicated feature branch for every new feature, experiment, or substantial change.
- Develop and validate feature work on its feature branch before merging it into `dev`.
- Merge `dev` into `main` only when the accumulated changes are release-ready.

## Development Tracking

- Keep `DEVELOP.md` current when adding or changing features, implementation details, packaging workflows, validation procedures, or major architecture decisions.
- Record both completed changes and known remaining work so future contributors can resume without rediscovering project context.
- Update `DEVELOP.md` in the same change set as the implementation whenever practical.

## Commands

- Install JS dependencies once: `pixi run install-frontend`.
- Dev mode needs two processes: `pixi run dev-backend` and `pixi run dev-frontend`; open `http://127.0.0.1:5173`.
- Production-style local run: `pixi run app`; it first runs `build-frontend`, then serves on `http://127.0.0.1:8000`.
- Backend-only run: `pixi run serve` serves `backend.app:app` on `0.0.0.0:8000` without rebuilding the frontend.
- Python syntax check: `pixi run check-python` (`python -m compileall backend`).
- Frontend build check: `pixi run build-frontend` or `npm --prefix frontend run build`.
- Docker flow mirrors Pixi: `docker build -t shinyvenn-lab .` then `docker run --rm -p 8000:8000 shinyvenn-lab`.

## Wiring Gotchas

- Vite proxies `/api` to `http://127.0.0.1:8000`; keep local API paths relative in frontend code unless intentionally changing deployment behavior.
- CORS currently allows only localhost/127.0.0.1 on ports `5173` and `8000`.
- Matplotlib is forced to the `Agg` backend in both Docker (`MPLBACKEND=Agg`) and `backend/venn.py`; keep plotting headless-safe.
- Plot inputs support 1-5 sources. Items split on newline, comma, semicolon, or tab and are deduplicated per source in `backend/venn.py`.
- Label percentages use union size as the denominator; the rendered ellipses are an overlap map, not area-optimized geometry.

## Secrets And Generated Files

- Do not put LLM API keys in frontend storage, downloads, logs, or committed files. The browser posts keys to the backend, which stores them via OS keyring or a `0600` fallback file under the user config directory.
- Ignore generated/local directories when editing or searching: `.pixi/`, `frontend/node_modules/`, `frontend/dist/`, `__pycache__/`, `.pytest_cache/`.
- There is no checked-in test suite, linter, formatter, CI, `pyproject.toml`, or `requirements.txt` in this repo; verify changes with the Pixi tasks above.
