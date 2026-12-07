"""Xiaomi MiMo TTS adapter.

Official API (not OpenAI /v1/audio/speech):

    POST {base_url}/chat/completions
    {
      "model": "mimo-v2.5-tts" | "mimo-v2.5-tts-voicedesign" | "mimo-v2.5-tts-voiceclone",
      "messages": [
        {"role": "user", "content": "style instruction (optional)"},
        {"role": "assistant", "content": "text to synthesize"}
      ],
      "audio": {"format": "mp3"|"wav"|"pcm16", "voice": "<preset id or base64 sample>"}
    }

Response: ``choices[0].message.audio.data`` is base64-encoded audio.
"""
from __future__ import annotations

import base64
from pathlib import Path

import httpx

from app.adapters.base import AudioResult, BaseAdapter, SynthRequest
from app.errors import AdapterError

PRESET_MODEL = "mimo-v2.5-tts"
DESIGN_MODEL = "mimo-v2.5-tts-voicedesign"
CLONE_MODEL = "mimo-v2.5-tts-voiceclone"
MAX_CLONE_BYTES = 10 * 1024 * 1024


class XiaomiMiMoAdapter(BaseAdapter):
    type = "xiaomimimo"
    preset_voices = [
        "mimo_default",
        "冰糖",
        "茉莉",
        "苏打",
        "白桦",
        "Mia",
        "Chloe",
        "Milo",
        "Dean",
    ]

    def _build(self, req: SynthRequest) -> tuple[str, list[dict], dict]:
        voice = req.voice
        style = str(req.extra.get("instructions") or "").strip()

        if voice and voice.type == "design":
            description = (voice.description or style).strip()
            if not description:
                raise AdapterError(
                    "design voice needs a description", code="voice_required"
                )
            messages = [
                {"role": "user", "content": description},
                {"role": "assistant", "content": req.text},
            ]
            return DESIGN_MODEL, messages, {"format": "mp3"}

        if voice and voice.type == "clone":
            if not voice.ref_audio_path:
                raise AdapterError(
                    "clone voice needs a reference audio file", code="voice_required"
                )
            path = Path(voice.ref_audio_path)
            if not path.exists():
                raise AdapterError(
                    f"reference audio not found: {path}", code="voice_required"
                )
            data = path.read_bytes()
            if len(data) > MAX_CLONE_BYTES:
                raise AdapterError(
                    "reference audio too large (max 10 MB)", code="invalid_request"
                )
            messages = [
                {"role": "user", "content": voice.ref_text or style},
                {"role": "assistant", "content": req.text},
            ]
            mime = {
                ".mp3": "audio/mpeg",
                ".wav": "audio/wav",
                ".ogg": "audio/ogg",
                ".oga": "audio/ogg",
                ".flac": "audio/flac",
                ".m4a": "audio/mp4",
                ".webm": "audio/webm",
            }.get(path.suffix.lower(), "audio/mpeg")
            encoded = base64.b64encode(data).decode("ascii")
            return CLONE_MODEL, messages, {
                "format": "wav",
                "voice": f"data:{mime};base64,{encoded}",
            }

        messages: list[dict] = []
        if style:
            messages.append({"role": "user", "content": style})
        messages.append({"role": "assistant", "content": req.text})
        voice_name = (voice.name if voice else "") or self.provider.voice or "mimo_default"
        return self.provider.model or PRESET_MODEL, messages, {
            "format": "mp3",
            "voice": voice_name,
        }

    async def synthesize(self, req: SynthRequest) -> AudioResult:
        if not self.provider.base_url:
            raise AdapterError(f"provider [{self.id}] has no base_url", code="provider_unavailable")
        if not self.provider.api_key:
            raise AdapterError(f"provider [{self.id}] has no api_key", code="provider_unavailable")

        model, messages, audio = self._build(req)
        payload = {"model": model, "messages": messages, "audio": audio}
        if self.provider.options:
            payload.update(self.provider.options)

        base = self.provider.base_url.rstrip("/")
        url = base if base.endswith("/chat/completions") else f"{base}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.provider.api_key}",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                resp = await client.post(url, json=payload, headers=headers)
        except httpx.TimeoutException as exc:
            raise AdapterError(f"[{self.id}] request timed out", code="provider_timeout") from exc
        except httpx.HTTPError as exc:
            raise AdapterError(f"[{self.id}] request failed: {exc}", code="provider_unreachable") from exc

        if resp.status_code >= 400:
            raise AdapterError(
                f"[{self.id}] upstream HTTP {resp.status_code}: {resp.text[:400]}",
                code="provider_error",
            )

        try:
            encoded = resp.json()["choices"][0]["message"]["audio"]["data"]
            raw = base64.b64decode(encoded)
        except Exception as exc:
            raise AdapterError(
                f"[{self.id}] response has no audio data", code="provider_error"
            ) from exc

        fmt = str(audio.get("format") or "mp3").lower()
        if fmt.startswith("pcm"):
            fmt = "pcm"
        return AudioResult(data=raw, format=fmt, sample_rate=24000, provider=self.id)
