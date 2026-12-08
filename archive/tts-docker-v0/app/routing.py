"""Profile resolution and provider fallback."""
from __future__ import annotations

import time
from typing import Any, Dict, Optional, Tuple

from app.adapters.base import AudioResult, SynthRequest, VoiceRef
from app.adapters.registry import AdapterRegistry
from app.audio import probe_duration
from app.config import AppConfig, ProfileConfig, ProviderConfig
from app.errors import APIError, AdapterError
from app.stats import StatsStore
from app.voices import VoiceStore

# OpenAI clients send these; map them to the default profile.
OPENAI_TTS_ALIASES = {"tts-1", "tts-1-hd", "gpt-4o-mini-tts", "gpt-4o-tts", "auto", "default"}


class Router:
    def __init__(
        self,
        cfg: AppConfig,
        registry: AdapterRegistry,
        voices: VoiceStore,
        stats: StatsStore,
    ) -> None:
        self.cfg = cfg
        self.registry = registry
        self.voices = voices
        self.stats = stats

    # ---- resolution -------------------------------------------------
    def resolve_profile(self, model: Optional[str]) -> Tuple[ProfileConfig, str]:
        wanted = (model or "").strip() or self.cfg.default_profile

        found = self.cfg.profile(wanted)
        if found:
            return found, wanted

        provider = self.cfg.provider(wanted)
        if provider:
            return ProfileConfig(id=wanted, members=[{"provider": provider.id}]), wanted

        # "provider/model" -> use provider, keep the model label in stats
        if "/" in wanted:
            head = wanted.split("/", 1)[0]
            provider = self.cfg.provider(head)
            if provider:
                return ProfileConfig(id=head, members=[{"provider": provider.id}]), wanted

        # Lenient: unknown model strings (e.g. "tts-1") fall back to the default
        # profile so stock OpenAI clients work out of the box.
        default = self.cfg.profile(self.cfg.default_profile)
        if default:
            return default, wanted

        raise APIError(404, f"model not found: {wanted}", param="model", code="model_not_found")

    def resolve_voice(self, ref: Optional[str], provider: Optional[ProviderConfig]) -> VoiceRef:
        if ref:
            stored = self.voices.resolve(ref)
            if stored:
                return VoiceRef(
                    voice_id=stored["id"],
                    name=stored["name"],
                    type=stored["type"],
                    ref_audio_path=stored.get("ref_audio_path"),
                    ref_text=stored.get("ref_text") or "",
                    lang=stored.get("lang") or "",
                    description=stored.get("description") or "",
                    engine_params=stored.get("engine_params") or {},
                )
            return VoiceRef(name=ref, type="preset")
        if provider and provider.voice:
            return VoiceRef(name=provider.voice, type="preset")
        return VoiceRef(type="preset")

    # ---- synthesis --------------------------------------------------
    async def synthesize(
        self,
        *,
        text: str,
        model: Optional[str],
        voice: Optional[str] = None,
        lang: str = "",
        speed: float = 1.0,
        sample_rate: Optional[int] = None,
        extra: Optional[Dict[str, Any]] = None,
        api_key: str = "",
    ) -> AudioResult:
        profile, model_label = self.resolve_profile(model)
        extra = extra or {}
        selected_voice = voice or extra.get("voice_id") or ""
        last_error: Optional[Exception] = None

        for member in profile.members:
            adapter = self.registry.get(member.provider)
            if adapter is None:
                continue

            voice_ref = self.resolve_voice(selected_voice, adapter.provider)
            request = SynthRequest(
                text=text,
                voice=voice_ref,
                lang=lang or voice_ref.lang,
                speed=speed,
                sample_rate=sample_rate,
                extra=extra,
            )

            started = time.perf_counter()
            try:
                result = await adapter.synthesize(request)
            except AdapterError as exc:
                last_error = exc
                self._record(profile, member.provider, model_label, voice_ref, text, False, started, api_key, exc.message)
                continue
            except Exception as exc:  # never let one adapter break the chain
                last_error = exc
                self._record(profile, member.provider, model_label, voice_ref, text, False, started, api_key, str(exc))
                continue

            self._record(profile, member.provider, model_label, voice_ref, text, True, started, api_key, "", result.data)
            return result

        message = f"all providers failed for profile {profile.id}"
        if last_error:
            message += f": {last_error}"
        raise APIError(502, message, type_="provider_error", code="provider_error")

    def _record(
        self,
        profile: ProfileConfig,
        provider_id: str,
        model_label: str,
        voice_ref: VoiceRef,
        text: str,
        ok: bool,
        started: float,
        api_key: str,
        error: str,
        data: bytes = b"",
    ) -> None:
        latency_ms = (time.perf_counter() - started) * 1000.0
        seconds = probe_duration(data) if data else 0.0
        try:
            self.stats.record(
                provider=provider_id,
                profile=profile.id,
                model=model_label,
                voice=voice_ref.name or voice_ref.voice_id or "",
                characters=len(text),
                audio_seconds=seconds or 0.0,
                ok=ok,
                latency_ms=latency_ms,
                error=error,
                api_key=api_key,
            )
        except Exception:
            pass
