"""Offline placeholder adapter: always works, emits a sine tone."""
from __future__ import annotations

from app.adapters.base import AudioResult, BaseAdapter, SynthRequest
from app.audio import sine_wav


class MockAdapter(BaseAdapter):
    type = "mock"
    preset_voices: list[str] = []

    async def synthesize(self, req: SynthRequest) -> AudioResult:
        return AudioResult(
            data=sine_wav(req.text),
            format="wav",
            sample_rate=24000,
            provider=self.id,
        )
