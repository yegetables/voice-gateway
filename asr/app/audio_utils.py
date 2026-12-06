"""Audio normalization (ffmpeg -> 16kHz mono int16 PCM) and libopus ctypes encoder."""
from __future__ import annotations

import asyncio
import ctypes
import ctypes.util
import struct
from typing import List

SAMPLE_RATE = 16000
CHANNELS = 1
FRAME_MS = 20
FRAME_SAMPLES = SAMPLE_RATE * FRAME_MS // 1000  # 320 samples
FRAME_BYTES = FRAME_SAMPLES * 2  # 640 bytes (int16)

OPUS_APPLICATION_VOIP = 2048
OPUS_SET_COMPLEXITY_REQUEST = 4010


async def decode_to_pcm16k(audio_bytes: bytes) -> bytes:
    """Convert any ffmpeg-supported audio container (mp3/m4a/wav/webm/ogg/flac...) to raw 16kHz mono s16le PCM."""
    proc = await asyncio.create_subprocess_exec(
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        "pipe:0",
        "-ac",
        "1",
        "-ar",
        str(SAMPLE_RATE),
        "-f",
        "s16le",
        "pipe:1",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate(input=audio_bytes)
    if proc.returncode != 0:
        err = stderr.decode("utf-8", errors="ignore").strip()
        raise RuntimeError(f"ffmpeg 音频解码失败: {err or proc.returncode}")
    if not stdout:
        raise RuntimeError("音频解码后为空，请检查上传的音频文件")
    return stdout


def pcm_duration_sec(pcm: bytes) -> float:
    return len(pcm) / (SAMPLE_RATE * 2)


def pcm_to_float32(pcm: bytes):
    import numpy as np

    return np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0


def _load_libopus() -> ctypes.CDLL:
    candidates = [
        ctypes.util.find_library("opus"),
        "libopus.so.0",
        "libopus.so",
        "opus.dll",
        "libopus-0.dll",
    ]
    for name in candidates:
        if not name:
            continue
        try:
            lib = ctypes.CDLL(name)
            lib.opus_encoder_create.argtypes = [
                ctypes.c_int32,
                ctypes.c_int,
                ctypes.c_int,
                ctypes.POINTER(ctypes.c_int),
            ]
            lib.opus_encoder_create.restype = ctypes.c_void_p
            lib.opus_encoder_destroy.argtypes = [ctypes.c_void_p]
            lib.opus_encoder_destroy.restype = None
            lib.opus_encode.argtypes = [
                ctypes.c_void_p,
                ctypes.POINTER(ctypes.c_int16),
                ctypes.c_int,
                ctypes.c_char_p,
                ctypes.c_int32,
            ]
            lib.opus_encode.restype = ctypes.c_int32
            lib.opus_encoder_ctl.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
            lib.opus_encoder_ctl.restype = ctypes.c_int
            return lib
        except OSError:
            continue
    raise RuntimeError("未找到 libopus 动态库（请在容器中安装 libopus0）")


_LIBOPUS: ctypes.CDLL | None = None


def encode_pcm16k_to_opus_frames(pcm: bytes, complexity: int = 5) -> List[bytes]:
    """Encode 16kHz mono int16 PCM into 20ms Opus VOIP packets (matching Doubao IME)."""
    global _LIBOPUS
    if _LIBOPUS is None:
        _LIBOPUS = _load_libopus()
    lib = _LIBOPUS

    err = ctypes.c_int(0)
    enc = lib.opus_encoder_create(SAMPLE_RATE, CHANNELS, OPUS_APPLICATION_VOIP, ctypes.byref(err))
    if not enc or err.value != 0:
        raise RuntimeError(f"opus_encoder_create 失败: {err.value}")

    try:
        lib.opus_encoder_ctl(enc, OPUS_SET_COMPLEXITY_REQUEST, complexity)
        out_buf = ctypes.create_string_buffer(4000)
        frames: List[bytes] = []
        # Pad with 200ms leading silence and 200ms trailing silence for better VAD/ASR start-end capture
        padded = b"\x00" * (FRAME_BYTES * 5) + pcm
        rem = len(padded) % FRAME_BYTES
        if rem:
            padded += b"\x00" * (FRAME_BYTES - rem)
        padded += b"\x00" * (FRAME_BYTES * 10)

        for offset in range(0, len(padded), FRAME_BYTES):
            chunk = padded[offset : offset + FRAME_BYTES]
            samples = (ctypes.c_int16 * FRAME_SAMPLES).from_buffer_copy(chunk)
            n = lib.opus_encode(enc, samples, FRAME_SAMPLES, out_buf, 4000)
            if n < 0:
                raise RuntimeError(f"opus_encode 失败: {n}")
            frames.append(out_buf.raw[:n])
        return frames
    finally:
        lib.opus_encoder_destroy(enc)
