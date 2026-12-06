"""FastAPI server exposing OpenAI-compatible ASR endpoints and an authenticated primary/fallback Web UI."""
from __future__ import annotations

import asyncio
import secrets
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import Cookie, Depends, FastAPI, File, Form, Header, HTTPException, Request, Response, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse

from app.config import OnlineProviderConfig, config_store, get_admin_secret
from app.doubao_online import device_manager
from app.errors import APIError, api_error_handler
from app.offline_manager import OFFLINE_CATALOG, offline_manager
from app.plugins.base import plugin_registry
from app.plugins.corpus_studio import corpus_studio_plugin
from app.scheduler import LAST_DEBUG, run_transcription_pipeline

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="Multi-Model ASR & Corpus Studio", version="0.2.0")
app.add_exception_handler(APIError, api_error_handler)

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
    expected = get_admin_secret()
    if not expected:
        raise HTTPException(status_code=503, detail="服务端未设置 ADMIN_SECRET 环境变量，拒绝访问控制台")
    provided = _extract_token(authorization, x_admin_secret) or (asr_admin_secret or "").strip()
    if not provided or not secrets.compare_digest(provided, expected):
        raise HTTPException(status_code=401, detail="控制台密钥无效或未提供")


def verify_openai_key(
    authorization: Optional[str] = Header(default=None),
    x_api_key: Optional[str] = Header(default=None),
) -> None:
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

@app.get("/v1/models", dependencies=[Depends(verify_openai_key)])
async def list_models() -> Dict[str, Any]:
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
    return {
        "config": cfg.model_dump(),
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
            httponly=False,
        )
    return {"ok": True}


@app.post("/admin/auth/logout")
async def admin_logout(response: Response) -> Dict[str, Any]:
    response.delete_cookie(key=ADMIN_COOKIE_NAME, path="/")
    return {"ok": True}


@app.get("/admin/state", dependencies=[Depends(verify_admin)])
async def admin_get_state() -> Dict[str, Any]:
    return _full_state()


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
