"""Adapter for GPT-SoVITS ``api_v2`` (``POST /tts``)."""
from __future__ import annotations

import httpx

from app.adapters.base import AudioResult, BaseAdapter, SynthRequest
from app.errors import AdapterError


class GptSovitsAdapter(BaseAdapter):
    type = "gpt_sovits"
    preset_voices: list[str] = []

    def _ref_path(self, req: SynthRequest) -> str:
        if req.voice and req.voice.type == "clone" and req.voice.ref_audio_path:
            return req.voice.ref_audio_path
        if req.extra.get("ref_audio_path"):
            return str(req.extra["ref_audio_path"])
        if self.provider.options.get("ref_audio_path"):
            return str(self.provider.options["ref_audio_path"])
        return ""

    async def synthesize(self, req: SynthRequest) -> AudioResult:
        if not self.provider.base_url:
            raise AdapterError(f"provider [{self.id}] has no base_url", code="provider_unavailable")

        ref_path = self._ref_path(req)
        if not ref_path:
            raise AdapterError(
                f"[{self.id}] needs a clone voice or x.ref_audio_path", code="voice_required"
            )

        lang = (req.lang or (req.voice.lang if req.voice else "") or "zh").lower()
        payload = {
            "text": req.text,
            "text_lang": lang,
            "ref_audio_path": ref_path,
            "prompt_lang": lang,
            "prompt_text": (req.voice.ref_text if req.voice else "") or req.extra.get("prompt_text", ""),
            "media_type": "wav",
            "streaming_mode": False,
            "speed_factor": max(0.5, min(2.0, req.speed)),
        }
        if self.provider.options:
            payload.update(self.provider.options)

        base = self.provider.base_url.rstrip("/")
        url = base if base.endswith("/tts") else f"{base}/tts"

        try:
            async with httpx.AsyncClient(timeout=180.0) as client:
                resp = await client.post(url, json=payload)
        except httpx.TimeoutException as exc:
            raise AdapterError(f"[{self.id}] request timed out", code="provider_timeout") from exc
        except httpx.HTTPError as exc:
            raise AdapterError(f"[{self.id}] request failed: {exc}", code="provider_unreachable") from exc

        if resp.status_code >= 400:
            detail = resp.text[:400]
            raise AdapterError(
                f"[{self.id}] upstream HTTP {resp.status_code}: {detail}", code="provider_error"
            )

        return AudioResult(data=resp.content, format="wav", sample_rate=32000, provider=self.id)
