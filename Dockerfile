FROM ghcr.io/prefix-dev/pixi:0.68.1 AS frontend-build

WORKDIR /app

COPY pixi.toml pixi.lock ./
COPY frontend/package.json frontend/package-lock.json ./frontend/
RUN pixi install --locked
RUN pixi run npm --prefix frontend ci

COPY frontend ./frontend
RUN pixi run build-frontend

FROM ghcr.io/prefix-dev/pixi:0.68.1

WORKDIR /app

COPY pixi.toml pixi.lock ./
RUN pixi install --locked
RUN groupadd --system exactvenn && useradd --system --gid exactvenn --home-dir /app exactvenn

COPY backend ./backend
COPY --from=frontend-build /app/frontend/dist ./frontend/dist

ENV HOST=0.0.0.0 \
    PORT=8000 \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    MPLBACKEND=Agg \
    PATH=/app/.pixi/envs/default/bin:$PATH

EXPOSE 8000

USER exactvenn

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import json, os, urllib.request; response = urllib.request.urlopen(f'http://127.0.0.1:{os.getenv(\"PORT\", \"8000\")}/api/health', timeout=3); raise SystemExit(0 if json.load(response).get('status') == 'ok' else 1)"

CMD ["sh", "-c", "exec uvicorn backend.app:app --host \"${HOST}\" --port \"${PORT}\""]
