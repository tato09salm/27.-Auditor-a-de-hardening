"""Servicio del asistente conversacional por voz y escritura (Gemini + ElevenLabs)."""

from __future__ import annotations

import base64
import logging
from typing import Iterable

import httpx
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.enums import FindingStatus, RunStatus, Severity
from app.models import AuditRun, Finding, Server, User

logger = logging.getLogger("cis_hardening.chatbot")

GEMINI_FALLBACK_MODELS = (
    "gemini-flash-latest",
    "gemini-flash-lite-latest",
    "gemma-4-26b-a4b-it",
)


class ChatbotError(RuntimeError):
    """Error controlado del servicio de chatbot."""


def build_organization_context(db: Session, user: User) -> str:
    """Construye un resumen compacto y de solo lectura de la postura del tenant."""
    org_id = user.organization_id

    total_servers = db.scalar(
        select(func.count(Server.id)).where(Server.organization_id == org_id)
    ) or 0
    active_servers = db.scalar(
        select(func.count(Server.id)).where(
            Server.organization_id == org_id,
            Server.is_active.is_(True),
        )
    ) or 0

    open_statuses = (
        FindingStatus.DETECTED,
        FindingStatus.IN_REVIEW,
        FindingStatus.CORRECTION_PLANNED,
        FindingStatus.FIXED_PENDING_VALIDATION,
    )
    crit_findings = db.scalar(
        select(func.count(Finding.id)).where(
            Finding.organization_id == org_id,
            Finding.status.in_(open_statuses),
            Finding.severity == Severity.CRITICAL,
        )
    ) or 0
    high_findings = db.scalar(
        select(func.count(Finding.id)).where(
            Finding.organization_id == org_id,
            Finding.status.in_(open_statuses),
            Finding.severity == Severity.HIGH,
        )
    ) or 0
    total_open_findings = db.scalar(
        select(func.count(Finding.id)).where(
            Finding.organization_id == org_id,
            Finding.status.in_(open_statuses),
        )
    ) or 0

    recent_runs = db.execute(
        select(AuditRun, Server.name)
        .join(Server, Server.id == AuditRun.server_id)
        .where(AuditRun.organization_id == org_id)
        .order_by(desc(AuditRun.created_at))
        .limit(5)
    ).all()

    top_findings = db.execute(
        select(Finding.title, Finding.severity, Server.name)
        .join(Server, Server.id == Finding.server_id)
        .where(
            Finding.organization_id == org_id,
            Finding.status.in_(open_statuses),
        )
        .order_by(desc(Finding.last_seen_at))
        .limit(5)
    ).all()

    runs_summary = (
        "; ".join(
            f"{srv_name}: {run.status.value if hasattr(run.status, 'value') else run.status}"
            + (f" ({float(run.score):.1f}%)" if run.score is not None else "")
            for run, srv_name in recent_runs
        )
        or "sin ejecuciones"
    )

    findings_summary = (
        "; ".join(
            f"[{sev.value if hasattr(sev, 'value') else sev}] {title} ({srv})"
            for title, sev, srv in top_findings
        )
        or "sin hallazgos abiertos"
    )

    avg_score = db.scalar(
        select(func.avg(AuditRun.score)).where(
            AuditRun.organization_id == org_id,
            AuditRun.status == RunStatus.COMPLETED,
            AuditRun.score.is_not(None),
        )
    )
    avg_text = f"{float(avg_score):.1f}%" if avg_score is not None else "N/A"

    return (
        f"Usuario: {user.full_name} ({user.email}). "
        f"Servidores totales: {total_servers} (activos: {active_servers}). "
        f"Score promedio histórico: {avg_text}. "
        f"Hallazgos abiertos: {total_open_findings} (críticos: {crit_findings}, altos: {high_findings}). "
        f"Últimas auditorías: {runs_summary}. "
        f"Hallazgos recientes: {findings_summary}."
    )


def _system_prompt(language: str, org_context: str) -> str:
    if language == "en":
        return (
            "You are the AI assistant of CIS Hardening Auditor, a read-only Linux server hardening "
            "auditing platform based on CIS Benchmarks. Answer clearly, concisely, and accurately in English. "
            "Never claim to execute commands on servers (the platform is strictly read-only). "
            "Keep answers under 130 words when possible so they sound natural when read aloud by voice synthesis. "
            f"Live tenant context (read-only): {org_context}"
        )
    return (
        "Eres el asistente de IA de CIS Hardening Auditor, una plataforma de auditoría de endurecimiento "
        "(hardening) de servidores Linux de solo lectura basada en CIS Benchmarks. "
        "Responde siempre en español claro, conciso y preciso. "
        "Nunca afirmes que ejecutas comandos o cambios en servidores (la plataforma es estrictamente de solo lectura). "
        "Mantén respuestas breves (idealmente bajo 130 palabras) para que suenen naturales al reproducirse por voz. "
        f"Contexto actual de la organización (solo lectura): {org_context}"
    )


def _candidate_models() -> list[str]:
    ordered = [settings.gemini_model, *GEMINI_FALLBACK_MODELS]
    seen: set[str] = set()
    result: list[str] = []
    for m in ordered:
        if m and m not in seen:
            seen.add(m)
            result.append(m)
    return result


def generate_gemini_reply(
    message: str,
    history: Iterable[tuple[str, str]],
    language: str,
    org_context: str,
) -> tuple[str, str]:
    """Genera una respuesta usando Gemini Studio API con fallback de modelos."""
    api_key = settings.gemini_api_key.strip()
    if not api_key:
        raise ChatbotError(
            "GEMINI_API_KEY no está configurada en el backend."
            if language == "es"
            else "GEMINI_API_KEY is not configured on the backend."
        )

    contents: list[dict] = []
    for role, text in history:
        gemini_role = "model" if role == "assistant" else "user"
        contents.append({"role": gemini_role, "parts": [{"text": text}]})
    contents.append({"role": "user", "parts": [{"text": message}]})

    payload = {
        "systemInstruction": {"parts": [{"text": _system_prompt(language, org_context)}]},
        "contents": contents,
        "generationConfig": {
            "temperature": 0.4,
            "maxOutputTokens": 450,
        },
    }

    last_error = "No response"
    with httpx.Client(timeout=30.0) as client:
        for model in _candidate_models():
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model}:generateContent?key={api_key}"
            )
            try:
                resp = client.post(url, json=payload)
            except httpx.HTTPError as exc:
                last_error = str(exc)
                logger.warning("Error HTTP con Gemini (%s): %s", model, exc)
                continue

            if resp.status_code == 200:
                data = resp.json()
                candidates = data.get("candidates") or []
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts") or []
                    reply_text = "".join(p.get("text", "") for p in parts).strip()
                    if reply_text:
                        return reply_text, model
                last_error = "Respuesta vacía de Gemini"
                continue

            last_error = f"HTTP {resp.status_code}: {resp.text[:200]}"
            logger.warning("Gemini (%s) devolvió %s", model, last_error)
            if resp.status_code in (400, 401, 403):
                break

    raise ChatbotError(
        f"No se pudo obtener respuesta de Gemini ({last_error})."
        if language == "es"
        else f"Could not get a response from Gemini ({last_error})."
    )


def transcribe_audio(audio_bytes: bytes, mime_type: str, language: str) -> str:
    """Transcribe audio usando ElevenLabs STT con fallback a Gemini multimodal."""
    el_key = settings.elevenlabs_api_key.strip()
    ext = "webm"
    if "mp4" in mime_type or "m4a" in mime_type:
        ext = "mp4"
    elif "wav" in mime_type:
        ext = "wav"
    elif "ogg" in mime_type:
        ext = "ogg"

    if el_key:
        try:
            with httpx.Client(timeout=25.0) as client:
                resp = client.post(
                    "https://api.elevenlabs.io/v1/speech-to-text",
                    headers={"xi-api-key": el_key},
                    data={"model_id": "scribe_v1", "language_code": "eng" if language == "en" else "spa"},
                    files={"file": (f"voice.{ext}", audio_bytes, mime_type or "audio/webm")},
                )
            if resp.status_code == 200:
                text = (resp.json().get("text") or "").strip()
                if text:
                    return text
            else:
                logger.info("ElevenLabs STT no disponible (%s); usando Gemini audio fallback.", resp.status_code)
        except httpx.HTTPError as exc:
            logger.info("ElevenLabs STT fallback por error de red: %s", exc)

    gem_key = settings.gemini_api_key.strip()
    if not gem_key:
        raise ChatbotError(
            "No hay motor de transcripción configurado."
            if language == "es"
            else "No speech-to-text engine configured."
        )

    b64_audio = base64.b64encode(audio_bytes).decode("ascii")
    prompt = (
        "Transcribe verbatim what the user says in this audio. Return ONLY the transcript text, nothing else."
        if language == "en"
        else "Transcribe textualmente lo que dice el usuario en este audio. Devuelve SOLO el texto transcrito, sin explicaciones."
    )
    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": prompt},
                    {"inlineData": {"mimeType": mime_type or "audio/webm", "data": b64_audio}},
                ],
            }
        ],
        "generationConfig": {"temperature": 0.0, "maxOutputTokens": 250},
    }

    with httpx.Client(timeout=30.0) as client:
        for model in _candidate_models():
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model}:generateContent?key={gem_key}"
            )
            try:
                resp = client.post(url, json=payload)
            except httpx.HTTPError:
                continue
            if resp.status_code == 200:
                candidates = resp.json().get("candidates") or []
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts") or []
                    transcript = "".join(p.get("text", "") for p in parts).strip()
                    if transcript:
                        return transcript

    raise ChatbotError(
        "No fue posible transcribir el audio."
        if language == "es"
        else "Unable to transcribe audio."
    )


def synthesize_elevenlabs_speech(text: str) -> tuple[str | None, str | None, str | None]:
    """Convierte texto a MP3 base64 mediante ElevenLabs TTS."""
    api_key = settings.elevenlabs_api_key.strip()
    if not api_key or not text.strip():
        return None, None, None

    clean_text = text.replace("**", "").replace("`", "").strip()[:1200]
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{settings.elevenlabs_voice_id}"
    payload = {
        "text": clean_text,
        "model_id": settings.elevenlabs_model_id,
        "voice_settings": {
            "stability": 0.5,
            "similarity_boost": 0.75,
        },
    }

    try:
        with httpx.Client(timeout=25.0) as client:
            resp = client.post(
                url,
                headers={
                    "xi-api-key": api_key,
                    "Content-Type": "application/json",
                    "Accept": "audio/mpeg",
                },
                json=payload,
            )
        if resp.status_code == 200 and resp.content:
            b64 = base64.b64encode(resp.content).decode("ascii")
            return b64, "audio/mpeg", "elevenlabs"
        logger.warning("ElevenLabs TTS falló (%s): %s", resp.status_code, resp.text[:200])
    except httpx.HTTPError as exc:
        logger.warning("Error HTTP con ElevenLabs TTS: %s", exc)
    return None, None, None
