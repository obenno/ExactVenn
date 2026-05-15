from __future__ import annotations

import asyncio
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import keyring
from platformdirs import user_config_path


APP_NAME = "ShinyVennLab"
SERVICE_NAME = "shinyvenn-lab"
KEY_USERNAME = "llm-api-key"
CONFIG_DIR = Path(user_config_path(APP_NAME, ensure_exists=True))
SETTINGS_FILE = CONFIG_DIR / "llm-settings.json"
FALLBACK_SECRET_FILE = CONFIG_DIR / "llm-secret.json"


@dataclass(frozen=True)
class LlmSettings:
    api_base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o-mini"
    has_key: bool = False
    storage: str | None = None


def _chmod_user_only(path: Path) -> None:
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    _chmod_user_only(path)


def _get_key_from_keyring() -> str | None:
    try:
        return keyring.get_password(SERVICE_NAME, KEY_USERNAME)
    except Exception:
        return None


def _set_key_in_keyring(api_key: str) -> bool:
    try:
        keyring.set_password(SERVICE_NAME, KEY_USERNAME, api_key)
        return True
    except Exception:
        return False


def _get_key_from_fallback() -> str | None:
    payload = _read_json(FALLBACK_SECRET_FILE)
    key = payload.get("api_key")
    return key if isinstance(key, str) and key else None


def _set_key_in_fallback(api_key: str) -> None:
    _write_json(FALLBACK_SECRET_FILE, {"api_key": api_key})


def _save_settings(api_base_url: str, model: str, api_key: str) -> LlmSettings:
    storage = "keyring" if _set_key_in_keyring(api_key) else "file"
    if storage == "file":
        _set_key_in_fallback(api_key)
    _write_json(SETTINGS_FILE, {"api_base_url": api_base_url, "model": model, "storage": storage})
    return LlmSettings(api_base_url=api_base_url, model=model, has_key=True, storage=storage)


def _load_settings() -> LlmSettings:
    payload = _read_json(SETTINGS_FILE)
    api_base_url = str(payload.get("api_base_url") or "https://api.openai.com/v1")
    model = str(payload.get("model") or "gpt-4o-mini")
    storage = payload.get("storage") if isinstance(payload.get("storage"), str) else None
    has_key = bool(_get_key_from_keyring() or _get_key_from_fallback())
    return LlmSettings(api_base_url=api_base_url, model=model, has_key=has_key, storage=storage)


def _load_api_key() -> str | None:
    return _get_key_from_keyring() or _get_key_from_fallback()


async def save_settings(api_base_url: str, model: str, api_key: str) -> LlmSettings:
    return await asyncio.to_thread(_save_settings, api_base_url, model, api_key)


async def load_settings() -> LlmSettings:
    return await asyncio.to_thread(_load_settings)


async def load_api_key() -> str | None:
    return await asyncio.to_thread(_load_api_key)
