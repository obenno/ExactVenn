from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SourceInput(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    items: str = Field(default="", max_length=500_000)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if not cleaned:
            raise ValueError("Source name cannot be empty")
        return cleaned


class PlotRequest(BaseModel):
    sources: list[SourceInput] = Field(..., min_length=1, max_length=5)
    label_mode: Literal["count", "percent", "count_percent"] = "count_percent"
    dpi: int = Field(default=300, ge=300, le=600)

    model_config = ConfigDict(populate_by_name=True)

    @field_validator("sources")
    @classmethod
    def validate_sources(cls, sources: list[SourceInput]) -> list[SourceInput]:
        names = [source.name.casefold() for source in sources]
        if len(names) != len(set(names)):
            raise ValueError("Source names must be unique")
        return sources


class LlmKeyRequest(BaseModel):
    api_key: str = Field(..., min_length=1, max_length=20_000)
    api_base_url: str = Field(default="https://api.openai.com/v1", max_length=500)
    model: str = Field(default="gpt-4o-mini", min_length=1, max_length=200)

    @field_validator("api_base_url")
    @classmethod
    def clean_base_url(cls, value: str) -> str:
        cleaned = value.strip().rstrip("/")
        if not cleaned.startswith(("http://", "https://")):
            raise ValueError("API base URL must start with http:// or https://")
        return cleaned


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=20_000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(..., min_length=1, max_length=24)
    result_context: str = Field(default="", max_length=80_000)
    api_base_url: str | None = Field(default=None, max_length=500)
    model: str | None = Field(default=None, max_length=200)
    temperature: float = Field(default=0.2, ge=0.0, le=1.5)
