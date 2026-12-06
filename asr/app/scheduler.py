"""Strict primary -> optional fallback ASR scheduler + two-stage polisher."""
from __future__ import annotations

import asyncio
import re
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from app.audio_utils import decode_to_pcm16k, pcm_duration_sec
from app.config import AppConfig
from app.offline_manager import offline_manager
from app.online_providers import transcribe_with_provider
from app.polisher import polish_text, rule_clean_text

LAST_DEBUG: Dict[str, Any] = {}


@dataclass
class ModelResult:
    text: str
    segments: List[Dict[str, Any]] = field(default_factory=list)


def _resolve_request_mode(model_name: str, cfg: AppConfig) -> tuple[Optional[str], bool, bool]:
    """Return (explicit_ref_or_None, want_polish, structured).

    - If model_name is an explicit enabled ref like 'online:doubao-ime-free' or
      'offline:sensevoice-int8', run that model directly.
    - Otherwise use configured primary -> optional fallback.
    """
    m = (model_name or "").strip()
    ml = m.lower()
    if m.startswith("online:") or m.startswith("offline:"):
        return m, cfg.polish.enabled, False
    if ml.startswith("group-stt/"):
        alias = ml.split("/", 1)[1]
        if alias in ("auto-raw", "raw"):
            return None, False, False
        if alias in ("structured", "auto-structured", "doubao-structured"):
            return None, True, True
        return None, True, False
    if ml in ("auto-raw", "raw", "whisper-1-raw"):
        return None, False, False
    if ml in ("doubao-structured", "auto-structured", "structured"):
        return None, True, True
    if ml in ("auto-polish", "polish", "whisper-1", ""):
        return None, True, False
    return None, True, False


async def _run_model_ref(ref: str, pcm16k: bytes, prompt: str, cfg: AppConfig) -> ModelResult:
    if not ref or ":" not in ref:
        raise RuntimeError(f"无效的模型标识: {ref}")
    if not cfg.is_model_enabled(ref):
        raise RuntimeError(f"模型 [{ref}] 未启用，禁止调用（请先在控制台启用）")

    kind, mid = ref.split(":", 1)
    if kind == "online":
        provider = next((p for p in cfg.online_providers if p.id == mid), None)
        if not provider:
            raise RuntimeError(f"在线模型不存在: {mid}")
        text = await transcribe_with_provider(pcm16k, provider, prompt=prompt)
        return ModelResult(text=text, segments=[])
    if kind == "offline":
        text, segments = await offline_manager.transcribe(pcm16k, cfg.offline, model_id=mid)
        return ModelResult(text=text, segments=segments)
    raise RuntimeError(f"不支持的模型类型: {kind}")


_TOKEN_RE = re.compile(r"[\u4e00-\u9fff]|[A-Za-z0-9']+|[^\s]")


def _estimate_words(segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Approximate word timestamps by evenly splitting each segment's span."""
    words: List[Dict[str, Any]] = []
    for seg in segments:
        text = (seg.get("text") or "").strip()
        if not text:
            continue
        tokens = _TOKEN_RE.findall(text)
        if not tokens:
            continue
        start = float(seg.get("start") or 0.0)
        end = float(seg.get("end") or start)
        span = max(0.0, end - start)
        step = span / len(tokens)
        for index, token in enumerate(tokens):
            words.append(
                {
                    "word": token,
                    "start": round(start + index * step, 3),
                    "end": round(start + (index + 1) * step, 3),
                }
            )
    return words


async def run_transcription_pipeline(
    audio_bytes: bytes,
    model_name: str,
    prompt: str,
    cfg: AppConfig,
    hotwords: str = "",
) -> Dict[str, Any]:
    global LAST_DEBUG
    t0 = time.perf_counter()

    pcm = await decode_to_pcm16k(audio_bytes)
    dur_sec = round(pcm_duration_sec(pcm), 2)
    t_decode = round((time.perf_counter() - t0) * 1000, 1)

    explicit_ref, want_polish, structured = _resolve_request_mode(model_name, cfg)

    primary_ref = explicit_ref or cfg.routing.primary_model.strip()
    fallback_ref = "" if explicit_ref else cfg.routing.fallback_model.strip()

    if not primary_ref:
        raise RuntimeError("尚未设置主要模型，请在 Web 控制台启用并选择一个主要模型")
    if not cfg.is_model_enabled(primary_ref):
        raise RuntimeError(f"主要模型 [{primary_ref}] 未启用，无法识别")

    has_fallback = bool(fallback_ref and cfg.is_model_enabled(fallback_ref))
    speculative_offline = bool(
        has_fallback
        and fallback_ref.startswith("offline:")
        and cfg.routing.parallel_offline_fallback
    )

    primary_res: Optional[ModelResult] = None
    fallback_res: Optional[ModelResult] = None
    primary_err: Optional[str] = None
    fallback_err: Optional[str] = None
    used_engine = primary_ref
    used_fallback = False
    segments: List[Dict[str, Any]] = []

    t_asr_start = time.perf_counter()
    raw_text = ""

    # 若开启「离线备用同步预跑」，请求到来即同步启动离线推理，主模型超时/失败时直接复用其结果
    pre_fallback_task: Optional[asyncio.Task] = None
    if speculative_offline:
        pre_fallback_task = asyncio.create_task(_run_model_ref(fallback_ref, pcm, prompt, cfg))

    try:
        if has_fallback:
            timeout_sec = cfg.routing.fallback_timeout_ms / 1000.0
            primary_res = await asyncio.wait_for(
                _run_model_ref(primary_ref, pcm, prompt, cfg),
                timeout=timeout_sec,
            )
        else:
            primary_res = await _run_model_ref(primary_ref, pcm, prompt, cfg)

        if primary_res.text:
            raw_text = primary_res.text
            segments = primary_res.segments
        else:
            primary_err = "empty_result"
            if has_fallback:
                used_fallback = True
            else:
                raw_text = ""
    except asyncio.TimeoutError:
        primary_err = f"timeout({cfg.routing.fallback_timeout_ms}ms)"
        if has_fallback:
            used_fallback = True
        else:
            raise RuntimeError(f"主要模型 [{primary_ref}] 超时且未设置备用模型")
    except Exception as e:
        primary_err = str(e)
        if has_fallback:
            used_fallback = True
        else:
            raise RuntimeError(f"主要模型 [{primary_ref}] 失败（未设置备用模型）: {e}")

    if used_fallback:
        try:
            if pre_fallback_task is not None:
                fallback_res = await pre_fallback_task
                used_engine = f"{fallback_ref} (parallel-fallback from {primary_ref})"
            else:
                fallback_res = await _run_model_ref(fallback_ref, pcm, prompt, cfg)
                used_engine = f"{fallback_ref} (fallback from {primary_ref})"
            raw_text = fallback_res.text
            segments = fallback_res.segments
        except Exception as e:
            fallback_err = str(e)
            raise RuntimeError(
                f"主要模型 [{primary_ref}] 失败 ({primary_err})，备用模型 [{fallback_ref}] 也失败 ({e})"
            )
    elif pre_fallback_task is not None:
        # 主模型已成功：如果预跑离线已经算完就记录到 debug，未算完则取消避免浪费资源
        if pre_fallback_task.done():
            try:
                fallback_res = pre_fallback_task.result()
            except Exception as e:
                fallback_err = str(e)
        else:
            pre_fallback_task.cancel()

    t_asr = round((time.perf_counter() - t_asr_start) * 1000, 1)

    t_pol_start = time.perf_counter()
    if want_polish:
        final_text, cleaned_text, polished, polish_note = await polish_text(
            raw_text, cfg.polish, hint_prompt=hotwords, structured=structured
        )
    else:
        cleaned_text = rule_clean_text(raw_text) if cfg.polish.rule_clean_enabled else raw_text
        final_text, polished, polish_note = raw_text, False, "raw_mode"
    t_polish = round((time.perf_counter() - t_pol_start) * 1000, 1)
    t_total = round((time.perf_counter() - t0) * 1000, 1)

    if not segments:
        segments = [{"start": 0.0, "end": dur_sec, "text": raw_text}] if raw_text else []
    for index, segment in enumerate(segments):
        segment["id"] = index
    words = _estimate_words(segments)

    record = {
        "text": final_text,
        "raw_text": raw_text,
        "cleaned_text": cleaned_text,
        "polished": polished,
        "polish_note": polish_note,
        "engine": used_engine,
        "primary_model": primary_ref,
        "fallback_model": fallback_ref or None,
        "used_fallback": used_fallback,
        "primary_result": primary_res.text if primary_res else None,
        "fallback_result": fallback_res.text if fallback_res else None,
        "primary_error": primary_err,
        "fallback_error": fallback_err,
        "model": model_name or "auto-polish",
        "duration_sec": dur_sec,
        "segments": segments,
        "words": words,
        "timestamps_estimated": True,
        "words_estimated": True,
        "timings_ms": {
            "decode": t_decode,
            "asr": t_asr,
            "polish": t_polish,
            "total": t_total,
        },
    }
    LAST_DEBUG = record
    return record
