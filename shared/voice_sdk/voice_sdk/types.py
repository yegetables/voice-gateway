"""Shared adapter types for the ASR and TTS gateways."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Optional


@dataclass(frozen=True)
class AdapterManifest:
    id: str
    kind: Literal["stt", "tts"]
    locality: Literal["local", "online"]
    runtime: Literal["inprocess", "subprocess", "remote"]
    api_version: int = 1
    version: str = "0.1.0"
    description: str = ""
    capabilities: dict[str, Any] = field(default_factory=dict)
    concurrency: int = 1


@dataclass
class VoiceRef:
    voice_id: str = ""
    name: str = ""
    type: Literal["preset", "clone", "design"] = "preset"
    ref_audio_path: Optional[str] = None
    ref_text: str = ""
    lang: str = ""
    description: str = ""
    engine_params: dict[str, Any] = field(default_factory=dict)


@dataclass
class SynthRequest:
    text: str
    voice: Optional[VoiceRef] = None
    lang: str = ""
    speed: float = 1.0
    sample_rate: Optional[int] = None
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class AudioResult:
    data: bytes
    format: str
    sample_rate: int
    provider: str = ""


@dataclass
class TranscribeRequest:
    audio: bytes
    language: Optional[str] = None
    prompt: Optional[str] = None
    hotwords: list[str] = field(default_factory=list)
    timestamps: Literal["none", "word", "segment"] = "none"
    diarize: bool = False
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class Segment:
    start: float
    end: float
    text: str
    speaker: Optional[str] = None


@dataclass
class Word:
    word: str
    start: float
    end: float


@dataclass
class TranscribeResult:
    text: str
    language: Optional[str] = None
    duration: Optional[float] = None
    segments: list[Segment] = field(default_factory=list)
    words: list[Word] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict)
