"""Doubao IME online streaming ASR client (protobuf over WSS + 20ms Opus frames)."""
from __future__ import annotations

import asyncio
import json
import random
import time
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import httpx
import websockets

from app.audio_utils import encode_pcm16k_to_opus_frames
from app.config import DATA_DIR, OnlineProviderConfig

OK_STATUS = 20_000_000
FRAME_FIRST = 1
FRAME_MIDDLE = 3
FRAME_LAST = 9

DEVICE_CACHE_FILE = DATA_DIR / "doubao_device.json"

APP_PARAMS = [
    ("aid", "401734"),
    ("app_name", "oime"),
    ("channel", "official"),
    ("version_code", "100406010"),
    ("version_name", "1.4.6"),
    ("manifest_version_code", "100406010"),
    ("update_version_code", "100406010"),
    ("package", "com.bytedance.android.doubaoime"),
]

PHONES = [
    ("google", "Pixel 7 Pro", "16", "36", "BP2A.250605.031.A2", "1080*2340", "420"),
    ("google", "Pixel 8", "15", "35", "AP4A.250205.002", "1080*2400", "420"),
    ("google", "Pixel 9", "15", "35", "AP4A.250205.002", "1080*2424", "420"),
    ("samsung", "SM-S9210", "14", "34", "UP1A.231005.007", "1080*2340", "480"),
    ("samsung", "SM-S9280", "14", "34", "UP1A.231005.007", "1080*2340", "450"),
    ("Xiaomi", "23127PN0CC", "14", "34", "UKQ1.230804.001", "1200*2670", "440"),
    ("Xiaomi", "24129PN74C", "15", "35", "AQ3A.240912.001", "1200*2670", "440"),
    ("vivo", "V2324A", "14", "34", "UP1A.231005.007", "1260*2800", "480"),
    ("OPPO", "PHZ110", "14", "34", "UKQ1.231108.001", "1264*2780", "480"),
    ("OnePlus", "PJD110", "14", "34", "UKQ1.230924.001", "1440*3168", "560"),
]


# ---- Minimal Protobuf wire encoder / decoder ----

def _encode_varint(val: int) -> bytes:
    if val < 0:
        val &= (1 << 64) - 1
    out = bytearray()
    while True:
        b = val & 0x7F
        val >>= 7
        if val:
            out.append(b | 0x80)
        else:
            out.append(b)
            break
    return bytes(out)


def _pb_string(field: int, s: str) -> bytes:
    raw = s.encode("utf-8")
    return _encode_varint((field << 3) | 2) + _encode_varint(len(raw)) + raw


def _pb_bytes(field: int, raw: bytes) -> bytes:
    return _encode_varint((field << 3) | 2) + _encode_varint(len(raw)) + raw


def _pb_varint(field: int, val: int) -> bytes:
    return _encode_varint((field << 3) | 0) + _encode_varint(val)


def _pb_parse(data: bytes) -> Tuple[Dict[int, int], Dict[int, bytes]]:
    varints: Dict[int, int] = {}
    blobs: Dict[int, bytes] = {}
    i = 0
    n = len(data)
    while i < n:
        # read tag
        tag = 0
        shift = 0
        while i < n:
            b = data[i]
            i += 1
            tag |= (b & 0x7F) << shift
            if not (b & 0x80):
                break
            shift += 7
        field = tag >> 3
        wire = tag & 0x07
        if wire == 0:
            v = 0
            shift = 0
            while i < n:
                b = data[i]
                i += 1
                v |= (b & 0x7F) << shift
                if not (b & 0x80):
                    break
                shift += 7
            varints[field] = v
        elif wire == 2:
            ln = 0
            shift = 0
            while i < n:
                b = data[i]
                i += 1
                ln |= (b & 0x7F) << shift
                if not (b & 0x80):
                    break
                shift += 7
            blobs[field] = data[i : i + ln]
            i += ln
        elif wire == 1:
            i += 8
        elif wire == 5:
            i += 4
        else:
            break
    return varints, blobs


def _build_request(
    token: str,
    method: str,
    payload: str,
    audio: bytes,
    rid: str,
    frame: int,
) -> bytes:
    buf = bytearray()
    if token:
        buf += _pb_string(2, token)
    buf += _pb_string(3, "ASR")
    buf += _pb_string(5, method)
    if payload:
        buf += _pb_string(6, payload)
    if audio:
        buf += _pb_bytes(7, audio)
    buf += _pb_string(8, rid)
    if frame != 0:
        buf += _pb_varint(9, frame)
    return bytes(buf)


def _parse_response(data: bytes) -> Tuple[str, int, str, str]:
    varints, blobs = _pb_parse(data)
    event = blobs.get(4, b"").decode("utf-8", errors="ignore")
    raw_status = varints.get(5, 0) & 0xFFFFFFFF
    status = raw_status - 0x100000000 if raw_status >= 0x80000000 else raw_status
    message = blobs.get(6, b"").decode("utf-8", errors="ignore")
    result = blobs.get(7, b"").decode("utf-8", errors="ignore")
    return event, status, message, result


# ---- Device registration & caching ----

def _phone_ua(phone: dict) -> str:
    return (
        f"com.bytedance.android.doubaoime/100406010 "
        f"(Linux; U; Android {phone['os']}; en_US; {phone['model']}; "
        f"Build/{phone['build']}; Cronet/TTNetVersion:94cf429a 2025-11-17 QuicVersion:1f89f732 2025-05-08)"
    )


def _phone_params(phone: dict) -> List[Tuple[str, str]]:
    params = list(APP_PARAMS)
    params.extend(
        [
            ("device_platform", "android"),
            ("os", "android"),
            ("os_api", phone["api"]),
            ("os_version", phone["os"]),
            ("device_type", phone["model"]),
            ("device_brand", phone["brand"]),
            ("device_model", phone["model"]),
            ("resolution", phone["resolution"]),
            ("dpi", phone["dpi"]),
            ("language", "zh"),
            ("timezone", "8"),
            ("access", "wifi"),
            ("rom", phone["build"]),
            ("rom_version", phone["build"]),
        ]
    )
    return params


class DoubaoDeviceManager:
    def __init__(self) -> None:
        self._lock = asyncio.Lock()

    def reset(self) -> None:
        try:
            DEVICE_CACHE_FILE.unlink(missing_ok=True)
        except Exception:
            pass

    async def load(self) -> dict:
        async with self._lock:
            if DEVICE_CACHE_FILE.exists():
                try:
                    data = json.loads(DEVICE_CACHE_FILE.read_text(encoding="utf-8"))
                    if data.get("did") and data.get("phone"):
                        return data
                except Exception:
                    pass
            dev = await self._register()
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            DEVICE_CACHE_FILE.write_text(json.dumps(dev, ensure_ascii=False, indent=2), encoding="utf-8")
            return dev

    async def _register(self) -> dict:
        brand, model, os_ver, api, build, resolution, dpi = random.choice(PHONES)
        phone = {
            "brand": brand,
            "model": model,
            "os": os_ver,
            "api": api,
            "build": build,
            "resolution": resolution,
            "dpi": dpi,
        }
        cdid = str(uuid.uuid4())
        now_ms = int(time.time() * 1000)
        q = _phone_params(phone)
        header = {k: v for k, v in q}
        header.update(
            {
                "device_id": 0,
                "install_id": 0,
                "cdid": cdid,
                "openudid": f"{random.getrandbits(64):016x}",
                "clientudid": str(uuid.uuid4()),
                "region": "CN",
                "tz_name": "Asia/Shanghai",
                "tz_offset": 28800,
                "sim_region": "cn",
                "carrier_region": "cn",
                "cpu_abi": "arm64-v8a",
                "build_serial": "unknown",
                "not_request_sender": 0,
                "sig_hash": "",
                "google_aid": "",
                "mc": "",
                "serial_number": "",
            }
        )
        body = {"magic_tag": "ss_app_log", "header": header, "_gen_time": now_ms}
        q.extend([("ssmix", "a"), ("_rticket", str(now_ms)), ("cdid", cdid), ("ac", "wifi")])

        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                "https://log-klink.zijieapi.com/service/2/device_register/",
                params=q,
                headers={"User-Agent": _phone_ua(phone), "Content-Type": "application/json"},
                json=body,
            )
            if resp.status_code != 200:
                raise RuntimeError(f"豆包设备注册 HTTP 失败: {resp.status_code}")
            reg = resp.json()
            did = str(reg.get("device_id_str") or reg.get("device_id") or "").strip()
            if not did or did == "0":
                raise RuntimeError(f"豆包设备注册被拒绝: {reg}")
            return {"did": did, "phone": phone}


class _Transcript:
    def __init__(self) -> None:
        self.sentences: Dict[int, str] = {}
        self.current: str = ""
        self.next_index: int = 0

    def update(self, raw_json: str) -> None:
        try:
            v = json.loads(raw_json)
        except Exception:
            return
        results = v.get("results")
        if not isinstance(results, list) or not results:
            return
        if not any("index" in r for r in results if isinstance(r, dict)):
            text = (results[0].get("text") or "").strip() if isinstance(results[0], dict) else ""
            if text:
                self.sentences.clear()
                self.current = text
            return
        for r in results:
            if not isinstance(r, dict):
                continue
            t = r.get("text") or ""
            if not t:
                continue
            extra = r.get("extra") or {}
            fin = bool(extra.get("nonstream_result")) or (
                r.get("is_interim") is False and r.get("is_vad_finished") is True
            )
            if fin:
                idx = int(r.get("index", self.next_index))
                self.sentences[idx] = t
                self.next_index = max(self.next_index, idx + 1)
                self.current = ""
            else:
                self.current = t

    def result(self) -> str:
        parts = [self.sentences[k] for k in sorted(self.sentences.keys())]
        if self.current:
            parts.append(self.current)
        return "".join(parts).strip()


device_manager = DoubaoDeviceManager()


async def _expect_event(ws, target_event: str, timeout: float = 8.0) -> None:
    while True:
        raw = await asyncio.wait_for(ws.recv(), timeout=timeout)
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        event, status, message, _ = _parse_response(raw)
        if event.endswith("Failed") or (event == target_event and status != OK_STATUS):
            raise RuntimeError(f"豆包 {event} {status}: {message}")
        if event == target_event:
            return


async def _run_single_session(opus_frames: List[bytes], cfg: OnlineProviderConfig) -> str:
    dev = await device_manager.load()
    did = dev["did"]
    ua = _phone_ua(dev["phone"])
    rid = str(uuid.uuid4())
    url = f"{cfg.ws_url}?aid=401734&device_id={did}"

    headers = {
        "User-Agent": ua,
        "proto-version": "v2",
        "x-custom-keepalive": "true",
    }

    transcript = _Transcript()
    session_payload = json.dumps(
        {
            "audio_info": {"channel": 1, "format": "speech_opus", "sample_rate": 16000},
            "enable_punctuation": True,
            "enable_speech_rejection": True,
            "extra": {
                "app_name": "oime",
                "cell_compress_rate": 8,
                "did": did,
                "enable_asr_threepass": False,
                "enable_asr_twopass": True,
                "input_mode": "stream",
            },
        },
        separators=(",", ":"),
    )

    timeout_sec = max(3.0, cfg.timeout_ms / 1000.0)
    async with websockets.connect(
        url,
        additional_headers=headers,
        open_timeout=min(8.0, timeout_sec),
        close_timeout=2.0,
        max_size=4 * 1024 * 1024,
    ) as ws:
        # Handshake
        await ws.send(_build_request(cfg.app_key, "StartTask", "", b"", rid, 0))
        await _expect_event(ws, "TaskStarted", timeout=min(8.0, timeout_sec))
        await ws.send(_build_request(cfg.app_key, "StartSession", session_payload, b"", rid, 0))
        await _expect_event(ws, "SessionStarted", timeout=min(8.0, timeout_sec))

        recv_error: Optional[Exception] = None
        finished = asyncio.Event()

        async def _recv_loop() -> None:
            nonlocal recv_error
            try:
                while True:
                    raw = await ws.recv()
                    if isinstance(raw, str):
                        raw = raw.encode("utf-8")
                    event, status, message, result = _parse_response(raw)
                    if result:
                        transcript.update(result)
                    if event.endswith("Failed"):
                        recv_error = RuntimeError(f"豆包 {event} {status}: {message}")
                        finished.set()
                        return
                    if event == "SessionFinished":
                        finished.set()
                        return
            except websockets.ConnectionClosed:
                finished.set()
            except Exception as e:
                recv_error = e
                finished.set()

        recv_task = asyncio.create_task(_recv_loop())
        try:
            ts0 = int(time.time() * 1000)
            pace = cfg.frame_pace_ms / 1000.0
            for idx, pkt in enumerate(opus_frames):
                if finished.is_set():
                    break
                kind = FRAME_FIRST if idx == 0 else FRAME_MIDDLE
                meta = json.dumps({"extra": {}, "timestamp_ms": ts0 + idx * 20}, separators=(",", ":"))
                await ws.send(_build_request("", "TaskRequest", meta, pkt, rid, kind))
                if pace > 0:
                    await asyncio.sleep(pace)

            end_meta = json.dumps({"extra": {}, "timestamp_ms": ts0 + len(opus_frames) * 20}, separators=(",", ":"))
            await ws.send(_build_request("", "TaskRequest", end_meta, b"", rid, FRAME_LAST))
            await ws.send(_build_request(cfg.app_key, "FinishSession", "", b"", rid, 0))

            wait_limit = max(timeout_sec, 6.0 + len(opus_frames) / 200.0)
            await asyncio.wait_for(finished.wait(), timeout=wait_limit)
        finally:
            recv_task.cancel()
            try:
                await recv_task
            except BaseException:
                pass

        text = transcript.result()
        if recv_error and not text:
            raise recv_error
        return text


async def transcribe_doubao_online(pcm16k: bytes, cfg: OnlineProviderConfig) -> str:
    """Transcribe 16kHz mono int16 PCM via Doubao IME free WebSocket protocol (with 1 auto device-reset retry)."""
    opus_frames = await asyncio.to_thread(encode_pcm16k_to_opus_frames, pcm16k)
    try:
        return await _run_single_session(opus_frames, cfg)
    except Exception as e:
        if "Failed" in str(e) or "403" in str(e):
            device_manager.reset()
            return await _run_single_session(opus_frames, cfg)
        raise
