"""Online adapter for any OpenAI-compatible ``/v1/audio/speech`` endpoint."""
from __future__ import annotations

import httpx

from app.adapters.base import AudioResult, BaseAdapter, SynthRequest
from app.errors import AdapterError


class OpenAISpeechAdapter(BaseAdapter):
    type = "openai_speech"
    preset_voices = ["alloy", "echo", "fable", "onyx", "nova", "shimmer"]

    def _voice_name(self, req: SynthRequest) -> str:
        if req.voice and req.voice.name:
            return req.voice.name
        return self.provider.voice or "alloy"

    async def synthesize(self, req: SynthRequest) -> AudioResult:
        if not self.provider.base_url:
            raise AdapterError(f"provider [{self.id}] has no base_url", code="provider_unavailable")

        base = self.provider.base_url.rstrip("/")
        url = base if base.endswith("/audio/speech") else f"{base}/audio/speech"
        payload = {
            "model": self.provider.model or "tts-1",
            "input": req.text,
            "voice": self._voice_name(req),
            "response_format": "mp3",
            "speed": max(0.5, min(2.0, req.speed)),
        }
        if self.provider.options:
            payload.update(self.provider.options)
        if req.extra.get("instructions"):
            payload["instructions"] = req.extra["instructions"]

        headers = {}
        if self.provider.api_key:
            headers["Authorization"] = f"Bearer {self.provider.api_key}"

        try:
            async with httpx.AsyncClient(timeout=90.0) as client:
                resp = await client.post(url, json=payload, headers=headers)
        except httpx.TimeoutException as exc:
            raise AdapterError(f"[{self.id}] request timed out", code="provider_timeout") from exc
        except httpx.HTTPError as exc:
            raise AdapterError(f"[{self.id}] request failed: {exc}", code="provider_unreachable") from exc

        if resp.status_code >= 400:
            detail = resp.text[:400]
            raise AdapterError(
                f"[{self.id}] upstream HTTP {resp.status_code}: {detail}", code="provider_error"
            )

        fmt = "mp3"
        content_type = resp.headers.get("content-type", "")
        if "wav" in content_type:
            fmt = "wav"
        elif "ogg" in content_type or "opus" in content_type:
            fmt = "ogg"

        return AudioResult(data=resp.content, format=fmt, sample_rate=24000, provider=self.id)
