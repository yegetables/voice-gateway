"""FastAPI entrypoint: OpenAI-compatible surface + native + admin + demo page."""
from __future__ import annotations

import base64
import json
import os
import re
import time
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import Depends, FastAPI, Header, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse

from app.adapters.registry import ADAPTER_TYPES
from app.audio import convert, media_type, probe_duration
from app.errors import APIError, api_error_handler
from app.schemas import NativeTTSRequest, SpeechRequest, VoiceCreate
from app.state import state

API_KEY = os.getenv("API_KEY", "").strip()
ADMIN_SECRET = os.getenv("ADMIN_SECRET", "").strip()
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

ALLOWED_FORMATS = {"mp3", "opus", "aac", "flac", "wav", "pcm"}
SENTENCE_RE = re.compile(r"(?<=[。！？!?；;\n])\s*")

app = FastAPI(title="tts-docker", version="0.1.0")
app.add_exception_handler(APIError, api_error_handler)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _token(authorization: Optional[str], x_api_key: Optional[str]) -> str:
    if x_api_key:
        return x_api_key.strip()
    if authorization:
        parts = authorization.strip().split(" ", 1)
        if len(parts) == 2 and parts[0].lower() == "bearer":
            return parts[1].strip()
        return authorization.strip()
    return ""


def verify_api_key(
    authorization: Optional[str] = Header(default=None),
    x_api_key: Optional[str] = Header(default=None),
) -> str:
    token = _token(authorization, x_api_key)
    if API_KEY and token == API_KEY:
        return token
    if state.keys.verify(token):
        return token
    if API_KEY or state.keys.count() > 0:
        raise APIError(401, "Invalid API key", type_="authentication_error", code="invalid_api_key")
    return token


def verify_admin(
    authorization: Optional[str] = Header(default=None),
    x_admin_secret: Optional[str] = Header(default=None),
) -> str:
    if not ADMIN_SECRET:
        raise APIError(503, "ADMIN_SECRET is not set", code="service_unavailable")
    if _token(authorization, x_admin_secret) != ADMIN_SECRET:
        raise APIError(401, "Invalid admin secret", type_="authentication_error", code="invalid_admin_secret")
    return ""


# ---------------------------------------------------------------- basics

@app.get("/", response_class=HTMLResponse)
async def index() -> HTMLResponse:
    page = STATIC_DIR / "index.html"
    if page.exists():
        return HTMLResponse(page.read_text(encoding="utf-8"))
    return HTMLResponse("<h1>tts-docker</h1><p>See /docs for the API.</p>")


@app.get("/health")
async def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "ts": int(time.time()),
        "default_profile": state.cfg.default_profile,
    }


# ---------------------------------------------------------------- models

def _preset_voices(provider_type: str) -> list[str]:
    adapter_cls = ADAPTER_TYPES.get(provider_type)
    return list(getattr(adapter_cls, "preset_voices", []) or [])


def _profile_voices(profile) -> list[str]:
    voices: list[str] = []
    for member in profile.members:
        provider = state.cfg.provider(member.provider)
        if not provider:
            continue
        for voice in _preset_voices(provider.type):
            if voice not in voices:
                voices.append(voice)
    return voices


def _model_entries() -> list[Dict[str, Any]]:
    created = int(time.time())
    data: list[Dict[str, Any]] = []
    for profile in state.cfg.profiles:
        data.append(
            {
                "id": profile.id,
                "object": "model",
                "owned_by": "group",
                "created": created,
                "kind": "tts",
                "x_capabilities": {
                    "kind": "tts",
                    "stream": True,
                    "members": [m.provider for m in profile.members],
                    "voices": _profile_voices(profile),
                },
            }
        )
    for provider in state.cfg.providers:
        if not provider.enabled:
            continue
        model_id = f"{provider.id}/{provider.model}" if provider.model else provider.id
        data.append(
            {
                "id": model_id,
                "object": "model",
                "owned_by": "provider",
                "created": created,
                "kind": "tts",
                "x_capabilities": {
                    "locality": provider.locality,
                    "type": provider.type,
                    "voices": _preset_voices(provider.type),
                },
            }
        )
    return data


@app.get("/v1/models")
async def list_models() -> Dict[str, Any]:
    return {"object": "list", "data": _model_entries()}


@app.get("/v1/models/{model_id:path}")
async def get_model(model_id: str) -> Dict[str, Any]:
    for entry in _model_entries():
        if entry["id"] == model_id:
            return entry
    raise APIError(404, f"model not found: {model_id}", param="model", code="model_not_found")


# ---------------------------------------------------------------- TTS

@app.post("/v1/audio/speech")
async def speech(body: SpeechRequest, api_key: str = Depends(verify_api_key)):
    text = (body.input or "").strip()
    if not text:
        raise APIError(400, "'input' is required", param="input", code="invalid_request")

    fmt = (body.response_format or "mp3").lower()
    if fmt not in ALLOWED_FORMATS:
        raise APIError(
            400,
            f"unsupported response_format: {fmt}",
            param="response_format",
            code="unsupported_audio_format",
        )

    extra: Dict[str, Any] = dict(body.x or {})
    if body.instructions:
        extra["instructions"] = body.instructions

    if (body.stream_format or "").lower() == "sse":
        return StreamingResponse(
            _sse_stream(
                text=text,
                model=body.model,
                voice=body.voice,
                lang=str(extra.get("lang", "")),
                speed=body.speed,
                extra=extra,
                api_key=api_key,
            ),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    result = await state.router.synthesize(
        text=text,
        model=body.model,
        voice=body.voice,
        lang=str(extra.get("lang", "")),
        speed=body.speed,
        extra=extra,
        api_key=api_key,
    )
    data = convert(result.data, fmt) if fmt != result.format else result.data
    return Response(content=data, media_type=media_type(fmt))


@app.post("/tts")
async def native_tts(body: NativeTTSRequest, api_key: str = Depends(verify_api_key)):
    text = (body.text or "").strip()
    if not text:
        raise APIError(400, "'text' is required", param="text", code="invalid_request")

    fmt = (body.format or "wav").lower()
    if fmt not in ALLOWED_FORMATS:
        raise APIError(400, f"unsupported format: {fmt}", param="format", code="unsupported_audio_format")

    extra: Dict[str, Any] = dict(body.x or {})
    if body.lang:
        extra["lang"] = body.lang

    if body.stream or (body.stream_format or "").lower() == "sse":
        return StreamingResponse(
            _sse_stream(
                text=text,
                model=body.model,
                voice=body.voice_id or body.voice,
                lang=body.lang or "",
                speed=body.speed,
                extra=extra,
                api_key=api_key,
            ),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    result = await state.router.synthesize(
        text=text,
        model=body.model,
        voice=body.voice_id or body.voice,
        lang=body.lang or "",
        speed=body.speed,
        sample_rate=body.sample_rate,
        extra=extra,
        api_key=api_key,
    )
    data = convert(result.data, fmt) if fmt != result.format else result.data
    return Response(content=data, media_type=media_type(fmt))


def _sse(event: str, data: Dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


async def _sse_stream(
    *,
    text: str,
    model: Optional[str],
    voice: Optional[str],
    lang: str,
    speed: float,
    extra: Dict[str, Any],
    api_key: str,
):
    sentences = [s.strip() for s in SENTENCE_RE.split(text) if s.strip()] or [text]
    yield _sse("tts.start", {"type": "tts.start", "sentences": len(sentences)})

    total_chars = 0
    total_seconds = 0.0
    for index, sentence in enumerate(sentences):
        yield _sse(
            "tts.sentence.start",
            {"type": "tts.sentence.start", "index": index, "text": sentence},
        )
        try:
            result = await state.router.synthesize(
                text=sentence,
                model=model,
                voice=voice,
                lang=lang,
                speed=speed,
                extra=extra,
                api_key=api_key,
            )
        except APIError as exc:
            yield _sse(
                "tts.error",
                {"type": "tts.error", "error": {"message": exc.message, "code": exc.code}},
            )
            return

        total_chars += len(sentence)
        total_seconds += probe_duration(result.data) or 0.0
        yield _sse(
            "tts.audio.delta",
            {
                "type": "tts.audio.delta",
                "index": index,
                "audio": base64.b64encode(result.data).decode("ascii"),
                "format": result.format,
            },
        )
        yield _sse("tts.sentence.end", {"type": "tts.sentence.end", "index": index})

    yield _sse(
        "tts.done",
        {
            "type": "tts.done",
            "usage": {"characters": total_chars, "audio_seconds": round(total_seconds, 3)},
        },
    )


# ---------------------------------------------------------------- voices

@app.get("/v1/audio/voices")
async def list_voices(_: str = Depends(verify_api_key)) -> Dict[str, Any]:
    return {"object": "list", "data": state.voices.list()}


@app.post("/v1/audio/voices")
async def create_voice(body: VoiceCreate, _: str = Depends(verify_api_key)) -> Dict[str, Any]:
    try:
        voice = state.voices.create(
            name=body.name,
            type=body.type,
            ref_audio=body.ref_audio,
            ref_text=body.ref_text or "",
            lang=body.lang or "",
            description=body.description or "",
            provider=body.provider or "",
            engine_params=body.engine_params,
        )
    except ValueError as exc:
        raise APIError(400, str(exc), code="invalid_request") from exc
    return voice


@app.get("/v1/audio/voices/{voice_id}")
async def get_voice(voice_id: str, _: str = Depends(verify_api_key)) -> Dict[str, Any]:
    voice = state.voices.get(voice_id)
    if not voice:
        raise APIError(404, f"voice not found: {voice_id}", param="voice", code="voice_not_found")
    return voice


@app.delete("/v1/audio/voices/{voice_id}")
async def delete_voice(voice_id: str, _: str = Depends(verify_api_key)) -> Dict[str, Any]:
    if not state.voices.delete(voice_id):
        raise APIError(404, f"voice not found: {voice_id}", param="voice", code="voice_not_found")
    return {"ok": True, "id": voice_id}


# ---------------------------------------------------------------- usage / admin

@app.get("/v1/usage")
async def usage(days: int = Query(default=7, ge=1, le=90), _: str = Depends(verify_api_key)) -> Dict[str, Any]:
    return state.stats.summary(days)


@app.post("/admin/auth/verify")
async def admin_verify(_: str = Depends(verify_admin)) -> Dict[str, Any]:
    return {"ok": True}


@app.get("/admin/state")
async def admin_state(_: str = Depends(verify_admin)) -> Dict[str, Any]:
    snapshot = state.snapshot()
    snapshot["voices"] = state.voices.list()
    snapshot["stats"] = state.stats.summary(7)
    snapshot["api_keys"] = state.keys.list()
    return snapshot


@app.get("/admin/api-keys")
async def admin_list_keys(_: str = Depends(verify_admin)) -> Dict[str, Any]:
    return {"object": "list", "data": state.keys.list()}


@app.post("/admin/api-keys")
async def admin_create_key(request: Request, _: str = Depends(verify_admin)) -> Dict[str, Any]:
    body = await request.json()
    try:
        item = state.keys.create(
            name=str(body.get("name") or ""),
            key=str(body.get("key") or ""),
        )
    except ValueError as exc:
        raise APIError(400, str(exc), code="invalid_request") from exc
    return {"ok": True, "created": item}


@app.post("/admin/api-keys/{key_id}/toggle")
async def admin_toggle_key(
    key_id: str, request: Request, _: str = Depends(verify_admin)
) -> Dict[str, Any]:
    body = await request.json()
    try:
        state.keys.toggle(key_id, bool(body.get("enabled", False)))
    except ValueError as exc:
        raise APIError(404, str(exc), code="key_not_found") from exc
    return {"ok": True}


@app.delete("/admin/api-keys/{key_id}")
async def admin_delete_key(key_id: str, _: str = Depends(verify_admin)) -> Dict[str, Any]:
    state.keys.delete(key_id)
    return {"ok": True}


@app.post("/admin/reload")
async def admin_reload(_: str = Depends(verify_admin)) -> Dict[str, Any]:
    state.reload()
    return {"ok": True, **state.snapshot()}
