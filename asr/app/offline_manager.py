"""Multi-model offline ASR manager (sherpa-onnx pure CPU) with per-model download & hot-switching."""
from __future__ import annotations

import asyncio
import shutil
import tarfile
import tempfile
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
import numpy as np

from app.audio_utils import SAMPLE_RATE, pcm_to_float32
from app.config import MODELS_DIR, OfflineASRConfig

SILERO_VAD_URL = (
    "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/silero_vad.onnx"
)


@dataclass(frozen=True)
class OfflineModelSpec:
    id: str
    name: str
    kind: str  # sensevoice | paraformer | whisper
    subdir: str
    size_hint: str
    description: str
    tar_url: str
    required_files: tuple[str, ...]


OFFLINE_CATALOG: Dict[str, OfflineModelSpec] = {
    "sensevoice-int8": OfflineModelSpec(
        id="sensevoice-int8",
        name="SenseVoiceSmall INT8（推荐 · 兼容本机目录）",
        kind="sensevoice",
        subdir="sensevoice-onnx",
        size_hint="~230 MB",
        description="中/英/粤/日/韩自动识别，速度快、内存低（~350MB），与 ~/.dsh/speech-to-text/sensevoice/models 结构一致",
        tar_url="https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17.tar.bz2",
        required_files=("model.int8.onnx", "tokens.txt"),
    ),
    "paraformer-zh-int8": OfflineModelSpec(
        id="paraformer-zh-int8",
        name="Paraformer-zh INT8（阿里达摩院中英双语）",
        kind="paraformer",
        subdir="paraformer-zh-onnx",
        size_hint="~220 MB",
        description="纯中文与中英混读高精度离线模型，适合长句和普通话口述",
        tar_url="https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-paraformer-zh-2023-09-14.tar.bz2",
        required_files=("model.int8.onnx", "tokens.txt"),
    ),
    "whisper-base-int8": OfflineModelSpec(
        id="whisper-base-int8",
        name="Whisper Base INT8（多语言轻量）",
        kind="whisper",
        subdir="whisper-base-onnx",
        size_hint="~110 MB",
        description="OpenAI Whisper Base 量化版，轻量多语言兜底",
        tar_url="https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-whisper-base.tar.bz2",
        required_files=("base-encoder.int8.onnx", "base-decoder.int8.onnx", "base-tokens.txt"),
    ),
}


class OfflineModelManager:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._recognizer = None
        self._vad = None
        self._loaded_model_id: Optional[str] = None
        self._loaded_sig: Optional[tuple] = None
        self._download_locks: Dict[str, asyncio.Lock] = {}
        self.download_states: Dict[str, Dict[str, Any]] = {}

    @property
    def vad_path(self) -> Path:
        return MODELS_DIR / "silero" / "silero_vad.onnx"

    def _model_dir(self, spec: OfflineModelSpec) -> Path:
        return MODELS_DIR / spec.subdir

    def is_model_ready(self, model_id: str) -> bool:
        spec = OFFLINE_CATALOG.get(model_id)
        if not spec:
            return False
        d = self._model_dir(spec)
        return all((d / fn).exists() and (d / fn).stat().st_size > 1000 for fn in spec.required_files)

    def status_all(self, cfg: OfflineASRConfig, primary_ref: str = "", fallback_ref: str = "") -> Dict[str, Any]:
        models_info: List[Dict[str, Any]] = []
        for mid, spec in OFFLINE_CATALOG.items():
            d = self._model_dir(spec)
            ready = self.is_model_ready(mid)
            total_bytes = sum((d / fn).stat().st_size for fn in spec.required_files if (d / fn).exists())
            ref = f"offline:{mid}"
            models_info.append(
                {
                    "id": mid,
                    "ref": ref,
                    "name": spec.name,
                    "kind": spec.kind,
                    "size_hint": spec.size_hint,
                    "description": spec.description,
                    "dir": str(d),
                    "enabled": bool(cfg.enabled_models.get(mid, False)),
                    "ready": ready,
                    "is_primary": ref == primary_ref,
                    "is_fallback": ref == fallback_ref,
                    "loaded": self._recognizer is not None and self._loaded_model_id == mid,
                    "disk_mb": round(total_bytes / 1048576, 2) if total_bytes else 0,
                    "download": self.download_states.get(
                        mid, {"status": "idle", "progress": 0.0, "message": ""}
                    ),
                }
            )
        vad_ok = self.vad_path.exists() and self.vad_path.stat().st_size > 100_000
        return {
            "loaded_model_id": self._loaded_model_id,
            "vad_ready": vad_ok,
            "models_dir": str(MODELS_DIR),
            "models": models_info,
        }

    def unload(self) -> None:
        with self._lock:
            self._recognizer = None
            self._vad = None
            self._loaded_model_id = None
            self._loaded_sig = None

    def _ensure_loaded(self, cfg: OfflineASRConfig, model_id: str) -> None:
        mid = model_id
        spec = OFFLINE_CATALOG.get(mid)
        if not spec:
            raise RuntimeError(f"未知离线模型: {mid}")
        sig = (mid, cfg.num_threads, cfg.language, cfg.use_itn, cfg.use_vad)
        if self._recognizer is not None and self._loaded_sig == sig:
            return
        with self._lock:
            if self._recognizer is not None and self._loaded_sig == sig:
                return
            if not self.is_model_ready(mid):
                raise RuntimeError(f"离线模型 [{spec.name}] 未下载就绪，请在 Web 管理页点击下载或挂载到 {self._model_dir(spec)}")
            import sherpa_onnx

            d = self._model_dir(spec)
            # Release previous model before loading new one (hot-switch)
            self._recognizer = None
            self._loaded_model_id = None

            if spec.kind == "sensevoice":
                self._recognizer = sherpa_onnx.OfflineRecognizer.from_sense_voice(
                    model=str(d / "model.int8.onnx"),
                    tokens=str(d / "tokens.txt"),
                    num_threads=cfg.num_threads,
                    use_itn=cfg.use_itn,
                    language=cfg.language if cfg.language != "auto" else "",
                    provider="cpu",
                )
            elif spec.kind == "paraformer":
                self._recognizer = sherpa_onnx.OfflineRecognizer.from_paraformer(
                    paraformer=str(d / "model.int8.onnx"),
                    tokens=str(d / "tokens.txt"),
                    num_threads=cfg.num_threads,
                    provider="cpu",
                )
            elif spec.kind == "whisper":
                self._recognizer = sherpa_onnx.OfflineRecognizer.from_whisper(
                    encoder=str(d / "base-encoder.int8.onnx"),
                    decoder=str(d / "base-decoder.int8.onnx"),
                    tokens=str(d / "base-tokens.txt"),
                    language=cfg.language if cfg.language != "auto" else "zh",
                    task="transcribe",
                    num_threads=cfg.num_threads,
                    provider="cpu",
                )
            else:
                raise RuntimeError(f"不支持的离线引擎类型: {spec.kind}")

            self._vad = None
            if cfg.use_vad and self.vad_path.exists():
                vad_cfg = sherpa_onnx.VadModelConfig()
                vad_cfg.silero_vad.model = str(self.vad_path)
                vad_cfg.silero_vad.min_silence_duration = 0.5
                vad_cfg.silero_vad.min_speech_duration = 0.25
                vad_cfg.silero_vad.max_speech_duration = 25.0
                vad_cfg.sample_rate = SAMPLE_RATE
                self._vad = sherpa_onnx.VoiceActivityDetector(vad_cfg, buffer_size_in_seconds=60)

            self._loaded_model_id = mid
            self._loaded_sig = sig

    def _transcribe_sync(
        self, pcm16k: bytes, cfg: OfflineASRConfig, model_id: Optional[str] = None
    ) -> tuple[str, list[dict]]:
        self._ensure_loaded(cfg, model_id=model_id)
        samples = pcm_to_float32(pcm16k)
        duration = len(samples) / SAMPLE_RATE

        if self._vad is None or duration <= 25.0:
            stream = self._recognizer.create_stream()
            stream.accept_waveform(SAMPLE_RATE, samples)
            self._recognizer.decode_stream(stream)
            text = (stream.result.text or "").strip()
            segments = [{"start": 0.0, "end": round(duration, 3), "text": text}] if text else []
            return text, segments

        def decode_segment(seg) -> Optional[dict]:
            stream = self._recognizer.create_stream()
            stream.accept_waveform(SAMPLE_RATE, seg.samples)
            self._recognizer.decode_stream(stream)
            text = (stream.result.text or "").strip()
            if not text:
                return None
            start_sec = getattr(seg, "start", 0) / SAMPLE_RATE
            end_sec = start_sec + len(seg.samples) / SAMPLE_RATE
            return {"start": round(start_sec, 3), "end": round(end_sec, 3), "text": text}

        with self._lock:
            self._vad.reset()
            window = 512
            texts: list[str] = []
            segments: list[dict] = []
            for start in range(0, len(samples), window):
                chunk = samples[start : start + window]
                if len(chunk) < window:
                    chunk = np.pad(chunk, (0, window - len(chunk)))
                self._vad.accept_waveform(chunk)
                while not self._vad.empty():
                    seg = self._vad.front
                    self._vad.pop()
                    item = decode_segment(seg)
                    if item:
                        texts.append(item["text"])
                        segments.append(item)
            self._vad.flush()
            while not self._vad.empty():
                seg = self._vad.front
                self._vad.pop()
                item = decode_segment(seg)
                if item:
                    texts.append(item["text"])
                    segments.append(item)
            return "".join(texts).strip(), segments

    async def transcribe(
        self, pcm16k: bytes, cfg: OfflineASRConfig, model_id: Optional[str] = None
    ) -> tuple[str, list[dict]]:
        return await asyncio.to_thread(self._transcribe_sync, pcm16k, cfg, model_id)

    async def start_download(self, model_id: str, mirror: str = "") -> Dict[str, Any]:
        if model_id not in OFFLINE_CATALOG:
            raise ValueError(f"未知离线模型: {model_id}")
        lock = self._download_locks.setdefault(model_id, asyncio.Lock())
        if lock.locked():
            return self.download_states.get(model_id, {"status": "downloading", "progress": 0.0, "message": "下载中"})
        self.download_states[model_id] = {"status": "downloading", "progress": 0.01, "message": "已启动后台下载"}
        asyncio.create_task(self._download_worker(model_id, mirror))
        return self.download_states[model_id]

    async def _download_worker(self, model_id: str, mirror: str = "") -> None:
        lock = self._download_locks.setdefault(model_id, asyncio.Lock())
        spec = OFFLINE_CATALOG[model_id]
        async with lock:
            prefix = mirror.strip()
            if prefix and not prefix.endswith("/"):
                prefix += "/"
            tar_url = f"{prefix}{spec.tar_url}" if prefix else spec.tar_url
            vad_url = f"{prefix}{SILERO_VAD_URL}" if prefix else SILERO_VAD_URL

            try:
                target_dir = self._model_dir(spec)
                target_dir.mkdir(parents=True, exist_ok=True)
                self.vad_path.parent.mkdir(parents=True, exist_ok=True)

                async with httpx.AsyncClient(follow_redirects=True, timeout=600.0) as client:
                    if not self.vad_path.exists():
                        self.download_states[model_id] = {
                            "status": "downloading",
                            "progress": 0.02,
                            "message": "正在下载 Silero VAD...",
                        }
                        async with client.stream("GET", vad_url) as r:
                            r.raise_for_status()
                            tmp_vad = self.vad_path.with_suffix(".part")
                            with open(tmp_vad, "wb") as f:
                                async for chunk in r.aiter_bytes(65536):
                                    f.write(chunk)
                            tmp_vad.replace(self.vad_path)

                    self.download_states[model_id] = {
                        "status": "downloading",
                        "progress": 0.05,
                        "message": f"正在下载 {spec.name} ({spec.size_hint})...",
                    }
                    with tempfile.TemporaryDirectory() as td:
                        tar_file = Path(td) / f"{model_id}.tar.bz2"
                        async with client.stream("GET", tar_url) as r:
                            r.raise_for_status()
                            total = int(r.headers.get("content-length") or 0)
                            done = 0
                            with open(tar_file, "wb") as f:
                                async for chunk in r.aiter_bytes(262144):
                                    f.write(chunk)
                                    done += len(chunk)
                                    if total > 0:
                                        self.download_states[model_id]["progress"] = round(
                                            0.05 + 0.85 * (done / total), 3
                                        )

                        self.download_states[model_id] = {
                            "status": "extracting",
                            "progress": 0.92,
                            "message": "正在解压模型文件...",
                        }
                        wanted = set(spec.required_files)

                        def _extract() -> None:
                            with tarfile.open(tar_file, "r:bz2") as tf:
                                for member in tf.getmembers():
                                    base = Path(member.name).name
                                    if base in wanted:
                                        with tf.extractfile(member) as src, open(target_dir / base, "wb") as dst:
                                            shutil.copyfileobj(src, dst)

                        await asyncio.to_thread(_extract)

                if self._loaded_model_id == model_id:
                    self.unload()
                self.download_states[model_id] = {
                    "status": "ready",
                    "progress": 1.0,
                    "message": f"{spec.name} 下载并就绪",
                }
            except Exception as e:
                self.download_states[model_id] = {
                    "status": "error",
                    "progress": 0.0,
                    "message": f"下载失败: {e}",
                }


offline_manager = OfflineModelManager()
