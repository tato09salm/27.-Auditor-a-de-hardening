"""Endpoints de chatbot por voz y escritura (Gemini + ElevenLabs)."""

from __future__ import annotations

import json
from typing import Literal

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.api.deps import CurrentUser, DbSession
from app.config import settings
from app.schemas.chatbot import (
    ChatbotStatusResponse,
    ChatHistoryItem,
    ChatMessageRequest,
    ChatMessageResponse,
)
from app.services.chatbot import (
    ChatbotError,
    build_organization_context,
    generate_gemini_reply,
    synthesize_elevenlabs_speech,
    transcribe_audio,
)

router = APIRouter(prefix="/chatbot", tags=["Chatbot"])

MAX_AUDIO_BYTES = 8 * 1024 * 1024  # 8 MB


@router.get("/status", response_model=ChatbotStatusResponse)
def chatbot_status(_user: CurrentUser) -> ChatbotStatusResponse:
    return ChatbotStatusResponse(
        gemini_configured=bool(settings.gemini_api_key.strip()),
        elevenlabs_configured=bool(settings.elevenlabs_api_key.strip()),
        model=settings.gemini_model,
        voice_id=settings.elevenlabs_voice_id,
    )


@router.post("/message", response_model=ChatMessageResponse)
def send_chat_message(
    payload: ChatMessageRequest,
    user: CurrentUser,
    db: DbSession,
) -> ChatMessageResponse:
    org_context = build_organization_context(db, user)
    history = [(item.role, item.text) for item in payload.history]
    try:
        reply, used_model = generate_gemini_reply(
            message=payload.message.strip(),
            history=history,
            language=payload.language,
            org_context=org_context,
        )
    except ChatbotError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "chatbot_unavailable", "message": str(exc)},
        ) from exc

    audio_b64 = None
    audio_mime = None
    tts_provider = None
    if payload.with_voice:
        audio_b64, audio_mime, tts_provider = synthesize_elevenlabs_speech(reply)

    return ChatMessageResponse(
        reply=reply,
        audio_base64=audio_b64,
        audio_mime=audio_mime,
        model=used_model,
        tts_provider=tts_provider,
    )


@router.post("/voice", response_model=ChatMessageResponse)
async def send_voice_message(
    user: CurrentUser,
    db: DbSession,
    audio: UploadFile = File(...),
    language: Literal["es", "en"] = Form("es"),
    with_voice: bool = Form(True),
    history: str = Form("[]"),
) -> ChatMessageResponse:
    raw = await audio.read(MAX_AUDIO_BYTES + 1)
    if not raw:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "empty_audio", "message": "No se recibió audio."},
        )
    if len(raw) > MAX_AUDIO_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail={"code": "audio_too_large", "message": "El audio supera el límite de 8 MB."},
        )

    parsed_history: list[tuple[str, str]] = []
    try:
        loaded = json.loads(history)
        if isinstance(loaded, list):
            for entry in loaded[-12:]:
                item = ChatHistoryItem.model_validate(entry)
                parsed_history.append((item.role, item.text))
    except Exception:  # noqa: BLE001
        parsed_history = []

    try:
        transcript = transcribe_audio(raw, audio.content_type or "audio/webm", language)
        org_context = build_organization_context(db, user)
        reply, used_model = generate_gemini_reply(
            message=transcript,
            history=parsed_history,
            language=language,
            org_context=org_context,
        )
    except ChatbotError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "chatbot_unavailable", "message": str(exc)},
        ) from exc

    audio_b64 = None
    audio_mime = None
    tts_provider = None
    if with_voice:
        audio_b64, audio_mime, tts_provider = synthesize_elevenlabs_speech(reply)

    return ChatMessageResponse(
        transcript=transcript,
        reply=reply,
        audio_base64=audio_b64,
        audio_mime=audio_mime,
        model=used_model,
        tts_provider=tts_provider,
    )
