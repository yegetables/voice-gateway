"""Unified online ASR provider dispatcher: Doubao IME WS, OpenAI-compatible HTTP, and Deepgram."""
from __future__ import annotations

import io
import wave
from typing import Optional

import httpx

from app.audio_utils import CHANNELS, SAMPLE_RATE
from app.config import OnlineProviderConfig
from app.doubao_online import transcribe_doubao_online


def _pcm_to_wav_bytes(pcm: bytes) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm)
    return buf.getvalue()


async def _transcribe_openai_compat(pcm16k: bytes, p: OnlineProviderConfig, prompt: str = "") -> str:
    if not p.api_base:
        raise RuntimeError(f"在线渠道 [{p.name}] 未配置 api_base")
    base = p.api_base.rstrip("/")
    url = base if base.endswith("/audio/transcriptions") else f"{base}/audio/transcriptions"
    headers = {}
    if p.api_key:
        headers["Authorization"] = f"Bearer {p.api_key}"

    wav_bytes = _pcm_to_wav_bytes(pcm16k)
    data = {"model": p.model or "whisper-1", "response_format": "json"}
    if p.language:
        data["language"] = p.language
    if prompt:
        data["prompt"] = prompt

    async with httpx.AsyncClient(timeout=max(3.0, p.timeout_ms / 1000.0)) as client:
        resp = await client.post(
            url,
            headers=headers,
            data=data,
            files={"file": ("audio.wav", wav_bytes, "audio/wav")},
        )
        resp.raise_for_status()
        ct = resp.headers.get("content-type", "")
        if "application/json" in ct:
            j = resp.json()
            return (j.get("text") or "").strip()
        return resp.text.strip()


async def _transcribe_deepgram(pcm16k: bytes, p: OnlineProviderConfig) -> str:
    if not p.api_key:
        raise RuntimeError(f"在线渠道 [{p.name}] 未配置 Deepgram api_key")
    url = (p.api_base or "https://api.deepgram.com/v1/listen").rstrip("/")
    params = {
        "model": p.model or "nova-3",
        "smart_format": "true",
        "punctuate": "true",
    }
    if p.language:
        params["language"] = p.language
    wav_bytes = _pcm_to_wav_bytes(pcm16k)
    async with httpx.AsyncClient(timeout=max(3.0, p.timeout_ms / 1000.0)) as client:
        resp = await client.post(
            url,
            params=params,
            headers={"Authorization": f"Token {p.api_key}", "Content-Type": "audio/wav"},
            content=wav_bytes,
        )
        resp.raise_for_status()
        j = resp.json()
        return (
            j.get("results", {})
            .get("channels", [{}])[0]
            .get("alternatives", [{}])[0]
            .get("transcript", "")
            .strip()
        )


async def transcribe_with_provider(
    pcm16k: bytes,
    provider: OnlineProviderConfig,
    prompt: str = "",
) -> str:
    if provider.type == "doubao_ime":
        return await transcribe_doubao_online(pcm16k, provider)
    if provider.type == "openai_compat":
        return await _transcribe_openai_compat(pcm16k, provider, prompt=prompt)
    if provider.type == "deepgram":
        return await _transcribe_deepgram(pcm16k, provider)
    raise RuntimeError(f"不支持的在线渠道类型: {provider.type}")
