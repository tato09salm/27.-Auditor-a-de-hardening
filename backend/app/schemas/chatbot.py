"""Esquemas Pydantic para el chatbot de voz y texto."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ChatHistoryItem(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(min_length=1, max_length=4000)


class ChatMessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    language: Literal["es", "en"] = "es"
    with_voice: bool = True
    history: list[ChatHistoryItem] = Field(default_factory=list, max_length=20)


class ChatMessageResponse(BaseModel):
    reply: str
    transcript: str | None = None
    audio_base64: str | None = None
    audio_mime: str | None = None
    model: str | None = None
    tts_provider: str | None = None


class ChatbotStatusResponse(BaseModel):
    gemini_configured: bool
    elevenlabs_configured: bool
    model: str
    voice_id: str
