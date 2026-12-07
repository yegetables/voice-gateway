"""FastAPI entrypoint: OpenAI-compatible surface + native + admin + demo page."""
from __future__ import annotations

import base64
import json
import logging
import os
import re
import secrets
import time
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import Cookie, Depends, FastAPI, Header, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from app.adapters.base import SynthRequest, VoiceRef
from app.adapters.registry import ADAPTER_TYPES
from app.audio import convert, media_type, probe_duration
from app.config import AppConfig, save_config
from app.errors import APIError, api_error_handler
from app.schemas import NativeTTSRequest, SpeechRequest, VoiceCreate
from app.state import state
from voice_sdk.runtime import data_dir, log_files, read_log_tail, resolve_access_token, setup_logging

API_KEY = os.getenv("API_KEY", "").strip()
ACCESS_TOKEN, ACCESS_TOKEN_SOURCE = resolve_access_token(prefix="sk-admin")
LOG_PATH = setup_logging(service="tts")
ADMIN_COOKIE = "tts_admin_secret"
ADMIN_COOKIE_MAX_AGE = 10 * 365 * 24 * 3600
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
SHARED_WEB_DIR = Path(
    os.getenv("SHARED_WEB_DIR")
    or (Path(__file__).resolve().parents[2] / "shared" / "web")
)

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
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
if SHARED_WEB_DIR.is_dir():
    app.mount("/shared", StaticFiles(directory=SHARED_WEB_DIR), name="shared")

logging.getLogger("tts").info("tts-docker %s starting", app.version)
print(f"[tts-docker] v{app.version} starting  data={data_dir()}  logs={LOG_PATH}", flush=True)
print(f"[tts-docker] access token source: {ACCESS_TOKEN_SOURCE}", flush=True)
if ACCESS_TOKEN_SOURCE == "generated":
    print(f"[tts-docker] generated access token: {ACCESS_TOKEN}", flush=True)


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
    tts_admin_secret: Optional[str] = Cookie(default=None),
) -> str:
    token = _token(authorization, x_admin_secret) or (tts_admin_secret or "").strip()
    if not token:
        raise APIError(401, "Access token required", type_="authentication_error", code="invalid_access_token")
    if secrets.compare_digest(token, ACCESS_TOKEN):
        return token
    if state.keys.verify_admin_key(token):
        return token
    raise APIError(401, "Invalid access token", type_="authentication_error", code="invalid_access_token")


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
async def list_voices() -> Dict[str, Any]:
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
async def admin_verify(
    response: Response, token: str = Depends(verify_admin)
) -> Dict[str, Any]:
    response.set_cookie(
        key=ADMIN_COOKIE,
        value=token,
        max_age=ADMIN_COOKIE_MAX_AGE,
        httponly=True,
        samesite="lax",
        path="/",
    )
    return {"ok": True}


@app.post("/admin/auth/logout")
async def admin_logout(response: Response) -> Dict[str, Any]:
    response.delete_cookie(ADMIN_COOKIE, path="/")
    return {"ok": True}


@app.get("/admin/auth/check")
async def admin_check(_: str = Depends(verify_admin)) -> Dict[str, Any]:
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


# ------------------------------------------------------------- admin keys / logs

@app.get("/admin/access-token")
async def admin_access_token_info(_: str = Depends(verify_admin)) -> Dict[str, Any]:
    return {
        "source": ACCESS_TOKEN_SOURCE,
        "hint": "…" + ACCESS_TOKEN[-4:] if len(ACCESS_TOKEN) > 4 else "…",
        "file": str(data_dir() / "access_token"),
    }


@app.get("/admin/admin-keys")
async def admin_list_admin_keys(_: str = Depends(verify_admin)) -> Dict[str, Any]:
    return {"object": "list", "data": state.keys.list_admin()}


@app.post("/admin/admin-keys")
async def admin_create_admin_key(request: Request, _: str = Depends(verify_admin)) -> Dict[str, Any]:
    body = await request.json()
    try:
        item = state.keys.create_admin(
            name=str(body.get("name") or ""),
            key=str(body.get("key") or ""),
        )
    except ValueError as exc:
        raise APIError(400, str(exc), code="invalid_request") from exc
    return {"ok": True, "created": item}


@app.post("/admin/admin-keys/{key_id}/toggle")
async def admin_toggle_admin_key(
    key_id: str, request: Request, _: str = Depends(verify_admin)
) -> Dict[str, Any]:
    body = await request.json()
    try:
        state.keys.toggle_admin(key_id, bool(body.get("enabled", False)))
    except ValueError as exc:
        raise APIError(404, str(exc), code="key_not_found") from exc
    return {"ok": True}


@app.delete("/admin/admin-keys/{key_id}")
async def admin_delete_admin_key(key_id: str, _: str = Depends(verify_admin)) -> Dict[str, Any]:
    state.keys.delete_admin(key_id)
    return {"ok": True}


@app.get("/admin/logs")
async def admin_logs(
    lines: int = Query(default=200, ge=1, le=2000),
    level: str = Query(default=""),
    q: str = Query(default=""),
    _: str = Depends(verify_admin),
) -> Dict[str, Any]:
    payload = read_log_tail(LOG_PATH, lines=lines, level=level, query=q)
    payload["files"] = log_files(LOG_PATH)
    return payload


@app.post("/admin/reload")
async def admin_reload(_: str = Depends(verify_admin)) -> Dict[str, Any]:
    state.reload()
    return {"ok": True, **state.snapshot()}


# ---------------------------------------------------------------- admin CRUD

def _provider_public(provider) -> Dict[str, Any]:
    return {
        "id": provider.id,
        "type": provider.type,
        "locality": provider.locality,
        "enabled": provider.enabled,
        "base_url": provider.base_url,
        "model": provider.model,
        "voice": provider.voice,
        "command": provider.command,
        "options": provider.options,
        "has_key": bool(provider.api_key),
        "key_hint": ("…" + provider.api_key[-4:]) if provider.api_key else "",
        "voices": _preset_voices(provider.type),
    }


def _profile_public(profile) -> Dict[str, Any]:
    return profile.model_dump()


def _save_and_reload(raw: Dict[str, Any]) -> None:
    cfg = AppConfig.model_validate(raw)
    save_config(cfg)
    state.reload()


@app.get("/admin/overview")
async def admin_overview(_: str = Depends(verify_admin)) -> Dict[str, Any]:
    return {
        "version": "0.1.0",
        "default_profile": state.cfg.default_profile,
        "providers": [_provider_public(p) for p in state.cfg.providers],
        "profiles": [_profile_public(p) for p in state.cfg.profiles],
        "voices": len(state.voices.list()),
        "keys": state.keys.count(),
        "stats": state.stats.summary(7),
    }


@app.get("/admin/providers")
async def admin_list_providers(_: str = Depends(verify_admin)) -> Dict[str, Any]:
    return {"object": "list", "data": [_provider_public(p) for p in state.cfg.providers]}


@app.post("/admin/providers")
async def admin_upsert_provider(
    request: Request, _: str = Depends(verify_admin)
) -> Dict[str, Any]:
    body = await request.json()
    pid = str(body.get("id") or "").strip()
    if not pid:
        raise APIError(400, "provider id is required", param="id", code="invalid_request")
    ptype = str(body.get("type") or "").strip()
    if ptype not in ADAPTER_TYPES:
        raise APIError(400, f"unknown adapter type: {ptype}", param="type", code="invalid_request")

    raw = state.cfg.model_dump()
    providers = raw.get("providers", [])
    existing = next((p for p in providers if p.get("id") == pid), {})
    api_key = body.get("api_key")
    if api_key in (None, ""):
        api_key = existing.get("api_key", "")
    new = {
        "id": pid,
        "type": ptype,
        "locality": str(body.get("locality") or existing.get("locality") or "local"),
        "enabled": bool(body.get("enabled", existing.get("enabled", True))),
        "base_url": str(
            body.get("base_url")
            if body.get("base_url") is not None
            else existing.get("base_url", "")
        ),
        "api_key": str(api_key),
        "model": str(
            body.get("model") if body.get("model") is not None else existing.get("model", "")
        ),
        "voice": str(
            body.get("voice") if body.get("voice") is not None else existing.get("voice", "")
        ),
        "command": body.get("command", existing.get("command")),
        "options": body.get("options", existing.get("options", {})),
    }
    if any(p.get("id") == pid for p in providers):
        providers = [new if p.get("id") == pid else p for p in providers]
    else:
        providers.append(new)
    raw["providers"] = providers
    _save_and_reload(raw)
    return {
        "ok": True,
        "provider": _provider_public(next(p for p in state.cfg.providers if p.id == pid)),
    }


@app.delete("/admin/providers/{provider_id}")
async def admin_delete_provider(
    provider_id: str, _: str = Depends(verify_admin)
) -> Dict[str, Any]:
    raw = state.cfg.model_dump()
    providers = raw.get("providers", [])
    kept = [p for p in providers if p.get("id") != provider_id]
    if len(kept) == len(providers):
        raise APIError(404, f"provider not found: {provider_id}", code="provider_not_found")
    raw["providers"] = kept
    _save_and_reload(raw)
    return {"ok": True, "id": provider_id}


@app.post("/admin/providers/{provider_id}/toggle")
async def admin_toggle_provider(
    provider_id: str, request: Request, _: str = Depends(verify_admin)
) -> Dict[str, Any]:
    body = await request.json()
    raw = state.cfg.model_dump()
    found = False
    for provider in raw.get("providers", []):
        if provider.get("id") == provider_id:
            provider["enabled"] = bool(body.get("enabled", False))
            found = True
            break
    if not found:
        raise APIError(404, f"provider not found: {provider_id}", code="provider_not_found")
    _save_and_reload(raw)
    return {"ok": True}


@app.post("/admin/providers/{provider_id}/test")
async def admin_test_provider(
    provider_id: str, _: str = Depends(verify_admin)
) -> Dict[str, Any]:
    adapter = state.registry.get(provider_id)
    if adapter is None:
        raise APIError(404, f"provider not enabled: {provider_id}", code="provider_not_found")
    started = time.perf_counter()
    try:
        result = await adapter.synthesize(
            SynthRequest(
                text="测试",
                voice=VoiceRef(name=adapter.provider.voice or "", type="preset"),
                lang="zh",
                speed=1.0,
            )
        )
        return {
            "ok": True,
            "latency_ms": round((time.perf_counter() - started) * 1000, 1),
            "bytes": len(result.data),
            "format": result.format,
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


@app.get("/admin/profiles")
async def admin_list_profiles(_: str = Depends(verify_admin)) -> Dict[str, Any]:
    return {"object": "list", "data": [_profile_public(p) for p in state.cfg.profiles]}


@app.post("/admin/profiles")
async def admin_upsert_profile(
    request: Request, _: str = Depends(verify_admin)
) -> Dict[str, Any]:
    body = await request.json()
    pid = str(body.get("id") or "").strip()
    if not pid:
        raise APIError(400, "profile id is required", param="id", code="invalid_request")
    members = body.get("members") or []
    if not isinstance(members, list) or not members:
        raise APIError(
            400, "members must be a non-empty list", param="members", code="invalid_request"
        )
    known = {p.id for p in state.cfg.providers}
    clean_members = []
    for member in members:
        provider_id = str(member.get("provider") or "").strip()
        if provider_id not in known:
            raise APIError(
                400, f"unknown provider: {provider_id}", param="members", code="invalid_request"
            )
        clean_members.append(
            {
                "provider": provider_id,
                "model": str(member.get("model") or ""),
                "role": str(member.get("role") or "primary"),
            }
        )

    raw = state.cfg.model_dump()
    profiles = raw.get("profiles", [])
    new = {
        "id": pid,
        "kind": "tts",
        "members": clean_members,
        "voices": body.get("voices") or {},
    }
    if any(p.get("id") == pid for p in profiles):
        profiles = [new if p.get("id") == pid else p for p in profiles]
    else:
        profiles.append(new)
    raw["profiles"] = profiles
    _save_and_reload(raw)
    return {"ok": True, "profile": new}


@app.delete("/admin/profiles")
async def admin_delete_profile(
    id: str = Query(...), _: str = Depends(verify_admin)
) -> Dict[str, Any]:
    raw = state.cfg.model_dump()
    profiles = raw.get("profiles", [])
    kept = [p for p in profiles if p.get("id") != id]
    if len(kept) == len(profiles):
        raise APIError(404, f"profile not found: {id}", code="profile_not_found")
    raw["profiles"] = kept
    _save_and_reload(raw)
    return {"ok": True, "id": id}


@app.post("/admin/profiles/test")
async def admin_test_profile(
    id: str = Query(...), _: str = Depends(verify_admin)
) -> Dict[str, Any]:
    if not state.cfg.profile(id):
        raise APIError(404, f"profile not found: {id}", code="profile_not_found")
    started = time.perf_counter()
    try:
        result = await state.router.synthesize(
            text="测试",
            model=id,
            voice=None,
            lang="zh",
            speed=1.0,
            extra={},
            api_key="admin-test",
        )
        return {
            "ok": True,
            "latency_ms": round((time.perf_counter() - started) * 1000, 1),
            "bytes": len(result.data),
            "format": result.format,
            "provider": result.provider,
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


@app.get("/admin/voices")
async def admin_list_voices(_: str = Depends(verify_admin)) -> Dict[str, Any]:
    return {"object": "list", "data": state.voices.list()}


@app.post("/admin/voices")
async def admin_create_voice(
    body: VoiceCreate, _: str = Depends(verify_admin)
) -> Dict[str, Any]:
    try:
        return state.voices.create(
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


@app.delete("/admin/voices/{voice_id}")
async def admin_delete_voice(voice_id: str, _: str = Depends(verify_admin)) -> Dict[str, Any]:
    if not state.voices.delete(voice_id):
        raise APIError(404, f"voice not found: {voice_id}", code="voice_not_found")
    return {"ok": True, "id": voice_id}


@app.get("/admin/usage")
async def admin_usage(
    days: int = Query(default=7, ge=1, le=90), _: str = Depends(verify_admin)
) -> Dict[str, Any]:
    return state.stats.summary(days)


@app.get("/admin/plugins")
async def admin_plugins(_: str = Depends(verify_admin)) -> Dict[str, Any]:
    return {
        "object": "list",
        "data": [
            {
                "id": adapter_id,
                "class": adapter_cls.__name__,
                "voices": list(getattr(adapter_cls, "preset_voices", []) or []),
            }
            for adapter_id, adapter_cls in ADAPTER_TYPES.items()
        ],
    }
