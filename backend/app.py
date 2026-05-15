from __future__ import annotations

import asyncio
import base64
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from .llm import request_chat_completion
from .models import ChatRequest, LlmKeyRequest, PlotRequest
from .secrets import load_api_key, load_settings, save_settings
from .venn import render_plot_png


ROOT_DIR = Path(__file__).resolve().parents[1]
DIST_DIR = ROOT_DIR / "frontend" / "dist"


app = FastAPI(title="ShinyVenn Lab", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173", "http://127.0.0.1:8000", "http://localhost:8000"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/plot")
async def plot(request: PlotRequest) -> dict[str, object]:
    try:
        png_bytes, summary = await asyncio.to_thread(render_plot_png, request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    encoded = base64.b64encode(png_bytes).decode("ascii")
    return {"image_png": f"data:image/png;base64,{encoded}", "summary": summary}


@app.post("/api/download")
async def download(request: PlotRequest) -> StreamingResponse:
    try:
        png_bytes, _summary = await asyncio.to_thread(render_plot_png, request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    headers = {"Content-Disposition": 'attachment; filename="shinyvenn-result.png"'}
    return StreamingResponse(iter([png_bytes]), media_type="image/png", headers=headers)


@app.get("/api/llm-settings")
async def get_llm_settings() -> dict[str, object]:
    settings = await load_settings()
    return {
        "api_base_url": settings.api_base_url,
        "model": settings.model,
        "has_key": settings.has_key,
        "storage": settings.storage,
    }


@app.post("/api/llm-key")
async def set_llm_key(request: LlmKeyRequest) -> dict[str, object]:
    settings = await save_settings(request.api_base_url, request.model, request.api_key)
    return {
        "api_base_url": settings.api_base_url,
        "model": settings.model,
        "has_key": settings.has_key,
        "storage": settings.storage,
    }


@app.post("/api/chat")
async def chat(request: ChatRequest) -> dict[str, str]:
    settings = await load_settings()
    api_key = await load_api_key()
    if not api_key:
        raise HTTPException(status_code=400, detail="Save an LLM API key before chatting")
    api_base_url = (request.api_base_url or settings.api_base_url).rstrip("/")
    model = request.model or settings.model
    answer = await request_chat_completion(request, api_key=api_key, api_base_url=api_base_url, model=model)
    return {"content": answer}


if DIST_DIR.exists():
    assets_dir = DIST_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")


@app.get("/{full_path:path}", include_in_schema=False)
async def serve_spa(full_path: str) -> Response:
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not found")
    index_file = DIST_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return HTMLResponse(
        "<h1>ShinyVenn Lab backend is running</h1>"
        "<p>Build the Svelte frontend with <code>pixi run build-frontend</code>.</p>",
        status_code=200,
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.app:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
    )
