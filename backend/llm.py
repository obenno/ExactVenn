from __future__ import annotations

import httpx
from fastapi import HTTPException

from .models import ChatMessage, ChatRequest


SYSTEM_PROMPT = """You analyze Venn diagram results for a user.
Use the supplied result context as ground truth. Keep answers concise, quantify claims,
and call out when a question requires raw item-level data that was not provided."""


def _build_messages(request: ChatRequest) -> list[dict[str, str]]:
    context = request.result_context.strip() or "No Venn result context was provided."
    messages: list[dict[str, str]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "system", "content": f"Current Venn result context:\n\n{context}"},
    ]
    messages.extend({"role": message.role, "content": message.content} for message in request.messages)
    return messages


async def request_chat_completion(request: ChatRequest, api_key: str, api_base_url: str, model: str) -> str:
    url = f"{api_base_url.rstrip('/')}/chat/completions"
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    payload = {
        "model": model,
        "messages": _build_messages(request),
        "temperature": request.temperature,
    }
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(url, headers=headers, json=payload)
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"LLM request failed: {exc}") from exc

    if response.status_code >= 400:
        detail = response.text[:800]
        raise HTTPException(status_code=502, detail=f"LLM provider returned {response.status_code}: {detail}")

    try:
        data = response.json()
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="LLM provider returned an unsupported response shape") from exc
