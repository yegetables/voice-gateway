"""Adapter protocol: one adapter translates one upstream engine into the
gateway's unified shapes. Adapters never touch HTTP routes, auth or storage.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Protocol

from app.config import ProviderConfig


@dataclass
class VoiceRef:
    voice_id: str = ""
    name: str = ""
    type: str = "preset"  # preset | clone | design
    ref_audio_path: Optional[str] = None
    ref_text: str = ""
    lang: str = ""
    description: str = ""
    engine_params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SynthRequest:
    text: str
    voice: Optional[VoiceRef] = None
    lang: str = ""
    speed: float = 1.0
    sample_rate: Optional[int] = None
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AudioResult:
    data: bytes
    format: str
    sample_rate: int
    provider: str


class BaseAdapter:
    type = "base"

    def __init__(self, provider: ProviderConfig) -> None:
        self.provider = provider

    @property
    def id(self) -> str:
        return self.provider.id

    async def health(self) -> bool:
        return True

    async def synthesize(self, req: SynthRequest) -> AudioResult:
        raise NotImplementedError

    async def close(self) -> None:
        return None


class AdapterProtocol(Protocol):
    async def synthesize(self, req: SynthRequest) -> AudioResult: ...
