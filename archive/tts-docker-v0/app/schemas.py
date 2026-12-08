"""Request/response schemas for the public API."""
from __future__ import annotations

from typing import Any, Dict, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class SpeechRequest(BaseModel):
    """``POST /v1/audio/speech`` (OpenAI-compatible)."""

    model_config = ConfigDict(extra="allow")

    model: Optional[str] = None
    input: Optional[str] = None
    voice: Optional[str] = None
    response_format: str = "mp3"
    speed: float = 1.0
    instructions: Optional[str] = None
    stream_format: Optional[str] = None  # "audio" | "sse"
    x: Optional[Dict[str, Any]] = None


class NativeTTSRequest(BaseModel):
    """``POST /tts`` (native superset)."""

    model_config = ConfigDict(extra="allow")

    text: Optional[str] = None
    model: Optional[str] = None
    voice_id: Optional[str] = None
    voice: Optional[str] = None
    format: str = "wav"
    sample_rate: Optional[int] = None
    speed: float = 1.0
    lang: Optional[str] = None
    ssml: bool = False
    stream: bool = False
    stream_format: Optional[str] = None
    x: Optional[Dict[str, Any]] = None


class VoiceCreate(BaseModel):
    name: str
    type: Literal["preset", "clone", "design"] = "preset"
    ref_audio: Optional[str] = None  # data URL or raw base64
    ref_text: Optional[str] = None
    lang: Optional[str] = None
    description: Optional[str] = None
    provider: Optional[str] = None
    engine_params: Optional[Dict[str, Any]] = None


class ModelInfo(BaseModel):
    id: str
    object: str = "model"
    owned_by: str = "tts-gateway"
    created: int = 0
    kind: str = "tts"
    x_capabilities: Dict[str, Any] = Field(default_factory=dict)
