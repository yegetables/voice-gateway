"""Audio helpers: duration probing, format conversion and a tiny sine synth."""
from __future__ import annotations

import array
import io
import math
import struct
import subprocess
import wave
from typing import Optional

MEDIA_TYPES = {
    "mp3": "audio/mpeg",
    "opus": "audio/ogg",
    "ogg": "audio/ogg",
    "aac": "audio/aac",
    "flac": "audio/flac",
    "wav": "audio/wav",
    "pcm": "audio/pcm",
}

FFMPEG_FORMATS = {
    "mp3": ["-f", "mp3"],
    "opus": ["-c:a", "libopus", "-f", "ogg"],
    "ogg": ["-c:a", "libopus", "-f", "ogg"],
    "aac": ["-f", "adts"],
    "flac": ["-f", "flac"],
    "wav": ["-f", "wav"],
    "pcm": ["-f", "s16le"],
}


def media_type(fmt: str) -> str:
    return MEDIA_TYPES.get((fmt or "").lower(), "application/octet-stream")


def wav_duration(data: bytes) -> Optional[float]:
    """Duration of a PCM WAV, robust to streaming (bogus) data-chunk sizes."""
    if len(data) < 44 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        return None
    pos = 12
    channels = rate = bits = None
    data_offset = None
    data_size = None
    while pos + 8 <= len(data):
        chunk_id = data[pos : pos + 4]
        size = struct.unpack("<I", data[pos + 4 : pos + 8])[0]
        body = pos + 8
        if chunk_id == b"fmt " and body + 16 <= len(data):
            _, channels, rate, _, _, bits = struct.unpack("<HHIIHH", data[body : body + 16])
        elif chunk_id == b"data":
            data_offset = body
            data_size = size
        if size == 0:
            break
        pos = body + size + (size & 1)
    if channels is None or rate is None or bits is None or data_offset is None:
        return None
    remaining = len(data) - data_offset
    if remaining <= 0:
        return None
    if data_size is None or data_size == 0 or data_size > remaining:
        data_size = remaining
    byte_rate = rate * channels * max(1, bits // 8)
    if byte_rate <= 0:
        return None
    return data_size / float(byte_rate)


def probe_duration(data: bytes) -> Optional[float]:
    """Duration via ffprobe; falls back to the WAV header."""
    d = wav_duration(data)
    if d is not None:
        return d
    try:
        proc = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                "pipe:0",
            ],
            input=data,
            capture_output=True,
            timeout=15,
        )
        text = proc.stdout.decode().strip()
        return float(text) if text else None
    except Exception:
        return None


def convert(data: bytes, destination: str) -> bytes:
    """Transcode audio to ``destination``. Returns the input on failure."""
    destination = (destination or "wav").lower()
    if destination not in FFMPEG_FORMATS:
        return data
    try:
        proc = subprocess.run(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                "pipe:0",
                *FFMPEG_FORMATS[destination],
                "pipe:1",
            ],
            input=data,
            capture_output=True,
            timeout=120,
        )
        if proc.returncode == 0 and proc.stdout:
            return proc.stdout
    except Exception:
        pass
    return data


def detect_audio_extension(data: bytes) -> str:
    if data[:4] == b"RIFF":
        return ".wav"
    if data[:4] == b"OggS":
        return ".ogg"
    if data[:4] == b"fLaC":
        return ".flac"
    if data[:3] == b"ID3" or data[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
        return ".mp3"
    return ".bin"


def sine_wav(text: str, sample_rate: int = 24000) -> bytes:
    """A deterministic placeholder tone so the gateway works without a model."""
    duration = min(8.0, max(0.6, len(text) * 0.06))
    total = int(sample_rate * duration)
    amplitude = 0.18 * 32767
    samples = array.array("h")
    for i in range(total):
        t = i / sample_rate
        # short attack/release to avoid clicks
        env = min(1.0, t / 0.02, (duration - t) / 0.05) if duration > 0.1 else 1.0
        samples.append(int(amplitude * env * math.sin(2 * math.pi * 440 * t)))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(samples.tobytes())
    return buf.getvalue()
