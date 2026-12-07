"""FastAPI server exposing OpenAI-compatible ASR endpoints and an authenticated primary/fallback Web UI."""
from __future__ import annotations

import asyncio
import io
import logging
import os
import secrets
import time
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import Cookie, Depends, FastAPI, File, Form, Header, HTTPException, Request, Response, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from app.config import OnlineProviderConfig, config_store
from app.doubao_online import device_manager
from app.errors import APIError, api_error_handler
from app.offline_manager import OFFLINE_CATALOG, offline_manager
from app.plugins.base import plugin_registry
from app.plugins.corpus_studio import corpus_studio_plugin
from app.scheduler import LAST_DEBUG, run_transcription_pipeline
from voice_sdk.runtime import data_dir, log_files, read_log_tail, resolve_access_token, setup_logging

STATIC_DIR = Path(__file__).parent / "static"
ACCESS_TOKEN, ACCESS_TOKEN_SOURCE = resolve_access_token(prefix="sk-admin")
LOG_PATH = setup_logging(service="asr")
SHARED_WEB_DIR = Path(
    os.getenv("SHARED_WEB_DIR")
    or (Path(__file__).resolve().parents[2] / "shared" / "web")
)

app = FastAPI(title="asr-docker", version="0.2.0")
app.add_exception_handler(APIError, api_error_handler)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
if SHARED_WEB_DIR.is_dir():
    app.mount("/shared", StaticFiles(directory=SHARED_WEB_DIR), name="shared")

logging.getLogger("asr").info("asr-docker %s starting", app.version)
print(f"[asr-docker] v{app.version} starting  data={data_dir()}  logs={LOG_PATH}", flush=True)
print(f"[asr-docker] access token source: {ACCESS_TOKEN_SOURCE}", flush=True)
if ACCESS_TOKEN_SOURCE == "generated":
    print(f"[asr-docker] generated access token: {ACCESS_TOKEN}", flush=True)

# Register built-in plugins
plugin_registry.register(corpus_studio_plugin)

STT_CAPABILITIES = {
    "kind": "stt",
    "stream": False,
    "timestamps": ["segment", "word"],
    "srt": True,
    "vtt": True,
    "translations": False,
    "diarize": False,
    "hotwords": True,
}

BASE_OPENAI_MODELS = [
    {"id": "auto-polish", "object": "model", "owned_by": "asr-server", "kind": "stt", "x_capabilities": STT_CAPABILITIES},
    {"id": "auto-raw", "object": "model", "owned_by": "asr-server", "kind": "stt", "x_capabilities": STT_CAPABILITIES},
    {"id": "doubao-structured", "object": "model", "owned_by": "asr-server", "kind": "stt", "x_capabilities": STT_CAPABILITIES},
    {"id": "whisper-1", "object": "model", "owned_by": "openai-compat", "kind": "stt", "x_capabilities": STT_CAPABILITIES},
    {"id": "group-stt/auto-polish", "object": "model", "owned_by": "asr-server", "kind": "stt", "x_capabilities": STT_CAPABILITIES},
    {"id": "group-stt/auto-raw", "object": "model", "owned_by": "asr-server", "kind": "stt", "x_capabilities": STT_CAPABILITIES},
    {"id": "group-stt/structured", "object": "model", "owned_by": "asr-server", "kind": "stt", "x_capabilities": STT_CAPABILITIES},
]


def _extract_token(authorization: Optional[str], x_admin_secret: Optional[str]) -> str:
    if x_admin_secret:
        return x_admin_secret.strip()
    if authorization:
        parts = authorization.strip().split(" ", 1)
        if len(parts) == 2 and parts[0].lower() == "bearer":
            return parts[1].strip()
        return authorization.strip()
    return ""


ADMIN_COOKIE_NAME = "asr_admin_secret"
COOKIE_MAX_AGE = 10 * 365 * 24 * 3600  # 10 years


def verify_admin(
    authorization: Optional[str] = Header(default=None),
    x_admin_secret: Optional[str] = Header(default=None),
    asr_admin_secret: Optional[str] = Cookie(default=None),
) -> None:
    provided = _extract_token(authorization, x_admin_secret) or (asr_admin_secret or "").strip()
    if not provided:
        raise APIError(
            401,
            "需要 access token 才能访问控制台",
            type_="authentication_error",
            code="invalid_access_token",
        )
    if secrets.compare_digest(provided, ACCESS_TOKEN):
        return
    if config_store.verify_admin_key(provided):
        return
    raise APIError(
        401,
        "access token 无效",
        type_="authentication_error",
        code="invalid_access_token",
    )


def verify_openai_key(
    authorization: Optional[str] = Header(default=None),
    x_api_key: Optional[str] = Header(default=None),
) -> None:
    # Same rule as tts-docker: with no keys configured the gateway is open;
    # once at least one key exists every call must present an enabled one.
    if not config_store.get().api_keys:
        return
    provided = _extract_token(authorization, x_api_key)
    if not provided or not config_store.verify_and_touch_api_key(provided):
        raise APIError(
            401,
            "OpenAI API Key 无效、已停用或未创建（请在 Web 控制台创建）",
            type_="authentication_error",
            code="invalid_api_key",
        )


# ---- Web UI ----

@app.get("/", response_class=HTMLResponse)
async def index_page() -> HTMLResponse:
    return HTMLResponse(content=(STATIC_DIR / "index.html").read_text(encoding="utf-8"))


@app.get("/health")
async def health() -> Dict[str, Any]:
    return {"status": "ok", "ts": int(time.time())}


# ---- OpenAI-compatible Endpoints (Protected by Web-managed OpenAI API Keys) ----

def _models_payload() -> Dict[str, Any]:
    now = int(time.time())
    cfg = config_store.get()
    items: List[Dict[str, Any]] = [{**m, "created": now} for m in BASE_OPENAI_MODELS]
    for p in cfg.online_providers:
        if p.enabled:
            items.append(
                {
                    "id": f"online:{p.id}",
                    "object": "model",
                    "owned_by": p.type,
                    "created": now,
                    "kind": "stt",
                    "x_capabilities": {
                        **STT_CAPABILITIES,
                        "locality": "online",
                        "type": p.type,
                    },
                }
            )
    for mid, on in cfg.offline.enabled_models.items():
        if on and mid in OFFLINE_CATALOG:
            items.append(
                {
                    "id": f"offline:{mid}",
                    "object": "model",
                    "owned_by": "offline",
                    "created": now,
                    "kind": "stt",
                    "x_capabilities": {
                        **STT_CAPABILITIES,
                        "locality": "local",
                        "engine": mid,
                    },
                }
            )
    return {"object": "list", "data": items}


@app.get("/v1/models")
async def list_models() -> Dict[str, Any]:
    return _models_payload()


def _subtitle_timestamp(seconds: float, comma: bool) -> str:
    seconds = max(0.0, float(seconds or 0.0))
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    whole = int(seconds % 60)
    millis = int(round((seconds - int(seconds)) * 1000))
    if millis >= 1000:
        whole += 1
        millis = 0
    sep = "," if comma else "."
    return f"{hours:02d}:{minutes:02d}:{whole:02d}{sep}{millis:03d}"


def _render_subtitles(
    segments: List[Dict[str, Any]],
    fmt: str,
    fallback_text: str = "",
    duration: float = 0.0,
) -> str:
    items = segments or (
        [{"start": 0.0, "end": duration, "text": fallback_text}] if fallback_text else []
    )
    if fmt == "vtt":
        lines = ["WEBVTT", ""]
        for seg in items:
            lines.append(
                f"{_subtitle_timestamp(seg.get('start', 0), False)} --> "
                f"{_subtitle_timestamp(seg.get('end', 0), False)}"
            )
            lines.append(str(seg.get("text") or ""))
            lines.append("")
        return "\n".join(lines)

    lines = []
    for index, seg in enumerate(items, 1):
        lines.append(str(index))
        lines.append(
            f"{_subtitle_timestamp(seg.get('start', 0), True)} --> "
            f"{_subtitle_timestamp(seg.get('end', 0), True)}"
        )
        lines.append(str(seg.get("text") or ""))
        lines.append("")
    return "\n".join(lines)


async def _handle_transcription(
    file: UploadFile,
    model: str,
    language: Optional[str],
    prompt: str,
    response_format: str,
    timestamp_granularities: Optional[List[str]] = None,
    hotwords: str = "",
):
    fmt = (response_format or "json").lower()
    if fmt not in ("json", "text", "srt", "vtt", "verbose_json"):
        raise APIError(
            400,
            f"unsupported response_format: {fmt}",
            param="response_format",
            code="unsupported_response_format",
        )

    audio_bytes = await file.read()
    if not audio_bytes:
        raise APIError(400, "上传的音频文件为空", param="file", code="empty_audio")

    cfg = config_store.get()
    effective_hotwords = (hotwords or "").strip() or (prompt or "").strip()
    try:
        res = await run_transcription_pipeline(
            audio_bytes=audio_bytes,
            model_name=model,
            prompt=prompt,
            cfg=cfg,
            hotwords=effective_hotwords,
        )
    except Exception as e:
        raise APIError(500, str(e), type_="provider_error", code="provider_error")

    # Fire plugin hooks in background so ASR latency is unaffected
    asyncio.create_task(
        plugin_registry.dispatch_transcription_complete(
            enabled_map=cfg.plugins,
            audio_bytes=audio_bytes,
            filename=file.filename or "audio.wav",
            result=res,
        )
    )

    segments = res.get("segments") or []
    words = res.get("words") or []
    granularities = {str(g).lower() for g in (timestamp_granularities or [])}
    include_segments = (not granularities) or ("segment" in granularities)
    include_words = (not granularities) or ("word" in granularities)

    if fmt == "text":
        return PlainTextResponse(content=res["text"])
    if fmt in ("srt", "vtt"):
        return PlainTextResponse(
            content=_render_subtitles(segments, fmt, res["text"], res["duration_sec"]),
            media_type="text/plain",
        )
    if fmt == "verbose_json":
        payload = {
            "task": "transcribe",
            "language": language or cfg.offline.language,
            "duration": res["duration_sec"],
            "text": res["text"],
            "segments": segments if include_segments else [],
            "words": words if include_words else [],
            # legacy flat fields (kept for one release)
            "raw_text": res["raw_text"],
            "cleaned_text": res["cleaned_text"],
            "polished": res["polished"],
            "polish_note": res["polish_note"],
            "engine": res["engine"],
            "used_fallback": res["used_fallback"],
            "timings_ms": res["timings_ms"],
            "x": {
                "raw_text": res["raw_text"],
                "cleaned_text": res["cleaned_text"],
                "polished": res["polished"],
                "polish_note": res["polish_note"],
                "engine": res["engine"],
                "used_fallback": res["used_fallback"],
                "timings_ms": res["timings_ms"],
                "timestamps_estimated": res.get("timestamps_estimated", True),
                "words_estimated": res.get("words_estimated", True),
            },
        }
        return JSONResponse(content=payload)
    return JSONResponse(content={"text": res["text"]})


@app.post("/v1/audio/transcriptions", dependencies=[Depends(verify_openai_key)])
async def create_transcription(
    file: UploadFile = File(...),
    model: str = Form(default="auto-polish"),
    language: Optional[str] = Form(default=None),
    prompt: str = Form(default=""),
    response_format: str = Form(default="json"),
    timestamp_granularities: List[str] = Form(default=[], alias="timestamp_granularities[]"),
    x_hotwords: str = Form(default=""),
):
    return await _handle_transcription(
        file, model, language, prompt, response_format, timestamp_granularities, x_hotwords
    )


@app.get("/debug/last", dependencies=[Depends(verify_admin)])
async def debug_last() -> Dict[str, Any]:
    return LAST_DEBUG or {"message": "尚无识别记录"}


# ---- Admin Endpoints (Protected strictly by ADMIN_SECRET) ----

def _full_state() -> Dict[str, Any]:
    cfg = config_store.get()
    plugins_list = [
        {
            "id": p.manifest.id,
            "name": p.manifest.name,
            "version": p.manifest.version,
            "description": p.manifest.description,
            "nav_label": p.manifest.nav_label,
            "enabled": bool(cfg.plugins.get(p.manifest.id, p.manifest.default_enabled)),
        }
        for p in plugin_registry.all()
    ]
    dump = cfg.model_dump()
    dump.pop("admin_keys", None)
    dump["api_keys"] = [
        {**item, "key": ("…" + item["key"][-4:]) if item.get("key") else ""}
        for item in dump.get("api_keys", [])
    ]
    if isinstance(dump.get("polish"), dict) and dump["polish"].get("api_key"):
        dump["polish"]["api_key"] = "…" + dump["polish"]["api_key"][-4:]
    for provider in dump.get("online_providers", []):
        if provider.get("api_key"):
            provider["api_key"] = "…" + provider["api_key"][-4:]
    return {
        "config": dump,
        "offline_status": offline_manager.status_all(
            cfg.offline,
            primary_ref=cfg.routing.primary_model,
            fallback_ref=cfg.routing.fallback_model,
        ),
        "plugins": plugins_list,
        "last_debug": LAST_DEBUG,
    }


@app.post("/admin/auth/verify", dependencies=[Depends(verify_admin)])
async def admin_verify(
    response: Response,
    authorization: Optional[str] = Header(default=None),
    x_admin_secret: Optional[str] = Header(default=None),
    asr_admin_secret: Optional[str] = Cookie(default=None),
) -> Dict[str, Any]:
    token = _extract_token(authorization, x_admin_secret) or (asr_admin_secret or "").strip()
    if token:
        response.set_cookie(
            key=ADMIN_COOKIE_NAME,
            value=token,
            max_age=COOKIE_MAX_AGE,
            path="/",
            samesite="lax",
            httponly=True,
        )
    return {"ok": True}


@app.post("/admin/auth/logout")
async def admin_logout(response: Response) -> Dict[str, Any]:
    response.delete_cookie(key=ADMIN_COOKIE_NAME, path="/")
    return {"ok": True}


@app.get("/admin/auth/check")
async def admin_check(_: None = Depends(verify_admin)) -> Dict[str, Any]:
    return {"ok": True}


@app.get("/admin/state", dependencies=[Depends(verify_admin)])
async def admin_get_state() -> Dict[str, Any]:
    return _full_state()


def _provider_items() -> List[Dict[str, Any]]:
    cfg = config_store.get()
    primary = cfg.routing.primary_model
    fallback = cfg.routing.fallback_model
    items: List[Dict[str, Any]] = []
    for provider in cfg.online_providers:
        ref = f"online:{provider.id}"
        items.append(
            {
                "id": ref,
                "name": provider.name,
                "kind": "online",
                "type": provider.type,
                "enabled": provider.enabled,
                "locality": "online",
                "endpoint": provider.ws_url if provider.type == "doubao_ime" else provider.api_base,
                "ws_url": provider.ws_url,
                "api_base": provider.api_base,
                "app_key": provider.app_key,
                "frame_pace_ms": provider.frame_pace_ms,
                "model": provider.model,
                "language": provider.language,
                "timeout_ms": provider.timeout_ms,
                "has_key": bool(provider.api_key) or provider.type == "doubao_ime",
                "is_primary": primary == ref,
                "is_fallback": fallback == ref,
            }
        )
    status = offline_manager.status_all(cfg.offline, primary_ref=primary, fallback_ref=fallback)
    for model in status["models"]:
        items.append(
            {
                "id": model["ref"],
                "name": model["name"],
                "kind": "offline",
                "type": model["kind"],
                "enabled": model["enabled"],
                "locality": "local",
                "endpoint": model["dir"],
                "model": model["id"],
                "language": cfg.offline.language,
                "size_hint": model["size_hint"],
                "description": model["description"],
                "ready": model["ready"],
                "loaded": model["loaded"],
                "disk_mb": model["disk_mb"],
                "download": model["download"],
                "is_primary": model["is_primary"],
                "is_fallback": model["is_fallback"],
            }
        )
    return items


def _silence_wav(seconds: float = 1.0, rate: int = 16000) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(rate)
        writer.writeframes(b"\x00\x00" * int(rate * seconds))
    return buffer.getvalue()


async def _run_test(model_ref: str) -> Dict[str, Any]:
    cfg = config_store.get()
    started = time.perf_counter()
    try:
        result = await run_transcription_pipeline(
            audio_bytes=_silence_wav(1.0),
            model_name=model_ref,
            prompt="",
            cfg=cfg,
            hotwords="",
        )
    except Exception as exc:  # provider errors are reported, not raised
        return {"ok": False, "error": str(exc), "latency_ms": round((time.perf_counter() - started) * 1000)}
    text = result.get("text") or ""
    return {
        "ok": True,
        "latency_ms": round((time.perf_counter() - started) * 1000),
        "engine": result.get("engine"),
        "chars": len(text),
        "text": text[:60],
        "used_fallback": bool(result.get("used_fallback")),
    }


@app.get("/admin/overview", dependencies=[Depends(verify_admin)])
async def admin_overview() -> Dict[str, Any]:
    cfg = config_store.get()
    status = offline_manager.status_all(
        cfg.offline,
        primary_ref=cfg.routing.primary_model,
        fallback_ref=cfg.routing.fallback_model,
    )
    models = status["models"]
    plugins = plugin_registry.all()
    enabled_plugins = [
        p for p in plugins if cfg.plugins.get(p.manifest.id, p.manifest.default_enabled)
    ]
    return {
        "version": app.version,
        "routing": cfg.routing.model_dump(),
        "online": {
            "total": len(cfg.online_providers),
            "enabled": sum(1 for p in cfg.online_providers if p.enabled),
        },
        "offline": {
            "total": len(models),
            "enabled": sum(1 for m in models if m["enabled"]),
            "ready": sum(1 for m in models if m["ready"]),
            "loaded": status["loaded_model_id"],
            "vad_ready": status["vad_ready"],
        },
        "keys": {
            "total": len(cfg.api_keys),
            "enabled": sum(1 for k in cfg.api_keys if k.enabled),
            "calls": sum(k.usage_count for k in cfg.api_keys),
        },
        "plugins": {"total": len(plugins), "enabled": len(enabled_plugins)},
        "polish": {
            "enabled": cfg.polish.enabled,
            "model": cfg.polish.model,
            "has_key": bool(cfg.polish.api_key),
        },
        "last_debug": LAST_DEBUG or None,
    }


@app.get("/admin/providers", dependencies=[Depends(verify_admin)])
async def admin_providers() -> Dict[str, Any]:
    cfg = config_store.get()
    return {
        "data": _provider_items(),
        "routing": cfg.routing.model_dump(),
        "offline": {
            "loaded_model_id": offline_manager._loaded_model_id,
            "vad_ready": offline_manager.vad_path.exists(),
        },
    }


@app.get("/admin/routing", dependencies=[Depends(verify_admin)])
async def admin_get_routing() -> Dict[str, Any]:
    cfg = config_store.get()
    status = offline_manager.status_all(
        cfg.offline,
        primary_ref=cfg.routing.primary_model,
        fallback_ref=cfg.routing.fallback_model,
    )
    available = [
        {"value": f"online:{p.id}", "label": p.name, "kind": "online"}
        for p in cfg.online_providers
        if p.enabled
    ]
    available += [
        {"value": m["ref"], "label": m["name"], "kind": "offline"}
        for m in status["models"]
        if m["enabled"]
    ]
    return {"data": cfg.routing.model_dump(), "available": available}


@app.get("/admin/models", dependencies=[Depends(verify_admin)])
async def admin_models() -> Dict[str, Any]:
    return _models_payload()


@app.get("/admin/api-keys", dependencies=[Depends(verify_admin)])
async def admin_list_api_keys() -> Dict[str, Any]:
    return {"data": [k.model_dump() for k in config_store.get().api_keys]}


@app.get("/admin/usage", dependencies=[Depends(verify_admin)])
async def admin_usage() -> Dict[str, Any]:
    cfg = config_store.get()
    keys = cfg.api_keys
    enabled = [k for k in keys if k.enabled]
    return {
        "total": {
            "keys": len(keys),
            "enabled_keys": len(enabled),
            "calls": sum(k.usage_count for k in keys),
        },
        "keys": [
            {
                "id": k.id,
                "name": k.name,
                "enabled": k.enabled,
                "usage_count": k.usage_count,
                "last_used_at": k.last_used_at,
                "created_at": k.created_at,
            }
            for k in keys
        ],
        "last_debug": LAST_DEBUG or None,
    }


@app.get("/admin/plugins", dependencies=[Depends(verify_admin)])
async def admin_plugins() -> Dict[str, Any]:
    return {"data": _full_state()["plugins"]}


@app.post("/admin/reload", dependencies=[Depends(verify_admin)])
async def admin_reload() -> Dict[str, Any]:
    config_store.reload()
    offline_manager.unload()
    return {"ok": True}


@app.get("/admin/access-token", dependencies=[Depends(verify_admin)])
async def admin_access_token_info() -> Dict[str, Any]:
    return {
        "source": ACCESS_TOKEN_SOURCE,
        "hint": "…" + ACCESS_TOKEN[-4:] if len(ACCESS_TOKEN) > 4 else "…",
        "file": str(data_dir() / "access_token"),
    }


@app.get("/admin/admin-keys", dependencies=[Depends(verify_admin)])
async def admin_list_admin_keys() -> Dict[str, Any]:
    return {"data": [k.model_dump() for k in config_store.get().admin_keys]}


@app.post("/admin/admin-keys", dependencies=[Depends(verify_admin)])
async def admin_create_admin_key(request: Request) -> Dict[str, Any]:
    body = await request.json()
    try:
        item = config_store.create_admin_key(
            name=str(body.get("name") or ""),
            custom_key=str(body.get("key") or ""),
        )
    except ValueError as exc:
        raise APIError(400, str(exc), code="invalid_request") from exc
    return {"ok": True, "created": item.model_dump()}


@app.post("/admin/admin-keys/{key_id}/toggle", dependencies=[Depends(verify_admin)])
async def admin_toggle_admin_key(key_id: str, request: Request) -> Dict[str, Any]:
    body = await request.json()
    try:
        config_store.toggle_admin_key(key_id, bool(body.get("enabled", False)))
    except ValueError as exc:
        raise APIError(404, str(exc), code="key_not_found") from exc
    return {"ok": True}


@app.delete("/admin/admin-keys/{key_id}", dependencies=[Depends(verify_admin)])
async def admin_delete_admin_key(key_id: str) -> Dict[str, Any]:
    config_store.delete_admin_key(key_id)
    return {"ok": True}


@app.get("/admin/logs", dependencies=[Depends(verify_admin)])
async def admin_logs(
    lines: int = 200,
    level: str = "",
    q: str = "",
) -> Dict[str, Any]:
    payload = read_log_tail(LOG_PATH, lines=lines, level=level, query=q)
    payload["files"] = log_files(LOG_PATH)
    return payload


@app.post("/admin/providers/{provider_id}/test", dependencies=[Depends(verify_admin)])
async def admin_test_provider(provider_id: str) -> Dict[str, Any]:
    raw = provider_id.strip()
    if raw.startswith(("online:", "offline:")):
        ref = raw
    elif raw in OFFLINE_CATALOG:
        ref = f"offline:{raw}"
    else:
        ref = f"online:{raw}"
    return await _run_test(ref)


@app.post("/admin/routing/test", dependencies=[Depends(verify_admin)])
async def admin_test_routing() -> Dict[str, Any]:
    return await _run_test("")


@app.post("/admin/test/transcribe", dependencies=[Depends(verify_admin)])
async def admin_test_transcribe(
    file: UploadFile = File(...),
    model: str = Form(default="auto-polish"),
    language: Optional[str] = Form(default=None),
    prompt: str = Form(default=""),
    response_format: str = Form(default="verbose_json"),
    timestamp_granularities: List[str] = Form(default=[], alias="timestamp_granularities[]"),
    x_hotwords: str = Form(default=""),
):
    return await _handle_transcription(
        file, model, language, prompt, response_format, timestamp_granularities, x_hotwords
    )


@app.post("/admin/api-keys", dependencies=[Depends(verify_admin)])
async def admin_create_api_key(request: Request) -> Dict[str, Any]:
    body = await request.json()
    try:
        item = config_store.create_api_key(
            name=str(body.get("name") or ""),
            custom_key=str(body.get("key") or ""),
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"ok": True, "created": item.model_dump(), **_full_state()}


@app.post("/admin/api-keys/{key_id}/toggle", dependencies=[Depends(verify_admin)])
async def admin_toggle_api_key(key_id: str, request: Request) -> Dict[str, Any]:
    body = await request.json()
    try:
        config_store.toggle_api_key(key_id, bool(body.get("enabled", False)))
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return {"ok": True, **_full_state()}


@app.delete("/admin/api-keys/{key_id}", dependencies=[Depends(verify_admin)])
async def admin_delete_api_key(key_id: str) -> Dict[str, Any]:
    config_store.delete_api_key(key_id)
    return {"ok": True, **_full_state()}


@app.put("/admin/config", dependencies=[Depends(verify_admin)])
async def admin_update_config(request: Request) -> Dict[str, Any]:
    patch = await request.json()
    if not isinstance(patch, dict):
        raise HTTPException(status_code=400, detail="请求体必须为 JSON 对象")
    old_offline = config_store.get().offline.model_dump()
    try:
        new_cfg = config_store.update(patch)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if new_cfg.offline.model_dump() != old_offline:
        offline_manager.unload()
    return {"ok": True, **_full_state()}


@app.put("/admin/routing", dependencies=[Depends(verify_admin)])
async def admin_set_routing(request: Request) -> Dict[str, Any]:
    body = await request.json()
    try:
        config_store.set_routing(
            primary_model=str(body.get("primary_model") or ""),
            fallback_model=str(body.get("fallback_model") or ""),
            fallback_timeout_ms=int(body["fallback_timeout_ms"]) if "fallback_timeout_ms" in body else None,
            parallel_offline_fallback=(
                bool(body["parallel_offline_fallback"]) if "parallel_offline_fallback" in body else None
            ),
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"ok": True, **_full_state()}


@app.post("/admin/online/providers", dependencies=[Depends(verify_admin)])
async def admin_upsert_online_provider(request: Request) -> Dict[str, Any]:
    body = await request.json()
    try:
        provider = OnlineProviderConfig.model_validate(body)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"参数无效: {e}")
    # Blank secrets mean "keep what is stored" so the UI never has to hold them.
    existing = next(
        (p for p in config_store.get().online_providers if p.id == provider.id), None
    )
    if existing:
        if not provider.api_key:
            provider.api_key = existing.api_key
        if not provider.app_key:
            provider.app_key = existing.app_key
    config_store.upsert_online_provider(provider)
    return {"ok": True, **_full_state()}


@app.delete("/admin/online/providers/{provider_id}", dependencies=[Depends(verify_admin)])
async def admin_delete_online_provider(provider_id: str) -> Dict[str, Any]:
    config_store.delete_online_provider(provider_id)
    return {"ok": True, **_full_state()}


@app.post("/admin/online/toggle/{provider_id}", dependencies=[Depends(verify_admin)])
async def admin_toggle_online(provider_id: str, request: Request) -> Dict[str, Any]:
    body = await request.json()
    enabled = bool(body.get("enabled", False))
    try:
        config_store.toggle_online_provider(provider_id, enabled)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return {"ok": True, **_full_state()}


@app.post("/admin/online/reset-device", dependencies=[Depends(verify_admin)])
async def admin_reset_doubao_device() -> Dict[str, Any]:
    device_manager.reset()
    return {"ok": True, "message": "已重置豆包虚拟设备缓存，下次识别自动重新注册"}


@app.post("/admin/offline/toggle/{model_id}", dependencies=[Depends(verify_admin)])
async def admin_toggle_offline(model_id: str, request: Request) -> Dict[str, Any]:
    if model_id not in OFFLINE_CATALOG:
        raise HTTPException(status_code=404, detail=f"未知离线模型: {model_id}")
    body = await request.json()
    enabled = bool(body.get("enabled", False))
    config_store.toggle_offline_model(model_id, enabled)
    if not enabled and offline_manager._loaded_model_id == model_id:
        offline_manager.unload()
    return {"ok": True, **_full_state()}


@app.post("/admin/offline/download/{model_id}", dependencies=[Depends(verify_admin)])
async def admin_download_offline(model_id: str, request: Request) -> Dict[str, Any]:
    body = {}
    try:
        body = await request.json()
    except Exception:
        pass
    mirror = body.get("mirror") if isinstance(body, dict) else None
    if mirror is None:
        mirror = config_store.get().offline.download_mirror
    try:
        state = await offline_manager.start_download(model_id=model_id, mirror=mirror or "")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return {"ok": True, "download": state, **_full_state()}


@app.post("/admin/offline/preload/{model_id}", dependencies=[Depends(verify_admin)])
async def admin_preload_offline(model_id: str) -> Dict[str, Any]:
    cfg = config_store.get()
    if not cfg.is_model_enabled(f"offline:{model_id}"):
        raise HTTPException(status_code=400, detail="请先启用该离线模型再预加载")
    try:
        await asyncio.to_thread(offline_manager._ensure_loaded, cfg.offline, model_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"ok": True, **_full_state()}


@app.post("/admin/offline/unload", dependencies=[Depends(verify_admin)])
async def admin_unload_offline() -> Dict[str, Any]:
    offline_manager.unload()
    return {"ok": True, **_full_state()}


@app.post("/admin/plugins/{plugin_id}/toggle", dependencies=[Depends(verify_admin)])
async def admin_toggle_plugin(plugin_id: str, request: Request) -> Dict[str, Any]:
    if not plugin_registry.get(plugin_id):
        raise HTTPException(status_code=404, detail=f"插件不存在: {plugin_id}")
    body = await request.json()
    config_store.toggle_plugin(plugin_id, bool(body.get("enabled", False)))
    return {"ok": True, **_full_state()}


# Mount all registered plugin routers under /plugins/{plugin_id}
plugin_registry.mount_all(app, verify_admin)
