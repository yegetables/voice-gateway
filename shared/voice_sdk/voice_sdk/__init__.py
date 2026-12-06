"""voice-sdk: shared adapter types for asr-docker and tts-docker."""
from __future__ import annotations

from .errors import AdapterError
from .types import (
    AdapterManifest,
    AudioResult,
    Segment,
    SynthRequest,
    TranscribeRequest,
    TranscribeResult,
    VoiceRef,
    Word,
)

__all__ = [
    "AdapterError",
    "AdapterManifest",
    "AudioResult",
    "Segment",
    "SynthRequest",
    "TranscribeRequest",
    "TranscribeResult",
    "VoiceRef",
    "Word",
]
