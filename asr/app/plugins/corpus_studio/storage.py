"""SQLite + lossless FLAC HDD storage for the corpus_studio plugin."""
from __future__ import annotations

import asyncio
import datetime
import io
import json
import os
import secrets
import sqlite3
import threading
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

CORPUS_DIR = Path(os.getenv("CORPUS_DIR", "/data/corpus"))
AUDIO_DIR = CORPUS_DIR / "audio"
DB_PATH = CORPUS_DIR / "corpus.db"


async def probe_and_save_lossless_flac(audio_bytes: bytes, dest_flac: Path) -> Tuple[float, int]:
    """Transcode uploaded audio to lossless FLAC preserving original sample rate, return (duration_sec, sample_rate)."""
    dest_flac.parent.mkdir(parents=True, exist_ok=True)
    proc = await asyncio.create_subprocess_exec(
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        "pipe:0",
        "-ac",
        "1",
        "-c:a",
        "flac",
        str(dest_flac),
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await proc.communicate(input=audio_bytes)
    if proc.returncode != 0:
        raise RuntimeError(f"FLAC 存档失败: {stderr.decode('utf-8', errors='ignore')}")

    # Probe exact duration and sample rate
    p2 = await asyncio.create_subprocess_exec(
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "a:0",
        "-show_entries",
        "stream=sample_rate:format=duration",
        "-of",
        "json",
        str(dest_flac),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    out, _ = await p2.communicate()
    dur, sr = 0.0, 16000
    try:
        info = json.loads(out.decode("utf-8", errors="ignore"))
        dur = float(info.get("format", {}).get("duration") or 0.0)
        streams = info.get("streams") or []
        if streams and streams[0].get("sample_rate"):
            sr = int(streams[0]["sample_rate"])
    except Exception:
        pass
    return round(dur, 3), sr


async def convert_flac_to_wav_bytes(src_flac: Path, target_sr: int = 0) -> bytes:
    """Convert stored lossless FLAC to PCM 16-bit mono WAV bytes (target_sr=0 keeps original sample rate)."""
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(src_flac), "-ac", "1"]
    if target_sr > 0:
        cmd += ["-ar", str(target_sr)]
    cmd += ["-f", "wav", "pipe:1"]
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(f"WAV 导出转码失败: {stderr.decode('utf-8', errors='ignore')}")
    return stdout


def _fmt_srt_time(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _fmt_vtt_time(sec: float) -> str:
    return _fmt_srt_time(sec).replace(",", ".")


class CorpusStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        CORPUS_DIR.mkdir(parents=True, exist_ok=True)
        AUDIO_DIR.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS corpus_items (
                        id TEXT PRIMARY KEY,
                        created_at INTEGER NOT NULL,
                        day_group TEXT NOT NULL,
                        audio_relpath TEXT NOT NULL,
                        file_size INTEGER NOT NULL DEFAULT 0,
                        duration_sec REAL NOT NULL DEFAULT 0,
                        sample_rate INTEGER NOT NULL DEFAULT 16000,
                        engine TEXT NOT NULL DEFAULT '',
                        used_fallback INTEGER NOT NULL DEFAULT 0,
                        raw_text TEXT NOT NULL DEFAULT '',
                        polished_text TEXT NOT NULL DEFAULT '',
                        corrected_text TEXT NOT NULL DEFAULT '',
                        status TEXT NOT NULL DEFAULT 'pending',
                        speaker TEXT NOT NULL DEFAULT 'me'
                    )
                    """
                )
                conn.execute("CREATE INDEX IF NOT EXISTS idx_corpus_day ON corpus_items(day_group)")
                conn.execute("CREATE INDEX IF NOT EXISTS idx_corpus_status ON corpus_items(status)")
                conn.commit()
            finally:
                conn.close()

    def insert_item(self, item: Dict[str, Any]) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    INSERT INTO corpus_items (
                        id, created_at, day_group, audio_relpath, file_size,
                        duration_sec, sample_rate, engine, used_fallback,
                        raw_text, polished_text, corrected_text, status, speaker
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item["id"],
                        item["created_at"],
                        item["day_group"],
                        item["audio_relpath"],
                        item["file_size"],
                        item["duration_sec"],
                        item["sample_rate"],
                        item["engine"],
                        1 if item.get("used_fallback") else 0,
                        item["raw_text"],
                        item["polished_text"],
                        item["corrected_text"],
                        item.get("status", "pending"),
                        item.get("speaker", "me"),
                    ),
                )
                conn.commit()
            finally:
                conn.close()

    def stats(self) -> Dict[str, Any]:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    """
                    SELECT
                        COUNT(*) AS total_count,
                        SUM(CASE WHEN status='verified' THEN 1 ELSE 0 END) AS verified_count,
                        SUM(CASE WHEN status='pending' THEN 1 ELSE 0 END) AS pending_count,
                        SUM(CASE WHEN status='discarded' THEN 1 ELSE 0 END) AS discarded_count,
                        COALESCE(SUM(duration_sec), 0) AS total_sec,
                        COALESCE(SUM(CASE WHEN status='verified' THEN duration_sec ELSE 0 END), 0) AS verified_sec,
                        COALESCE(SUM(file_size), 0) AS total_bytes
                    FROM corpus_items
                    """
                ).fetchone()
                days = conn.execute(
                    """
                    SELECT
                        day_group,
                        COUNT(*) AS count,
                        SUM(CASE WHEN status='verified' THEN 1 ELSE 0 END) AS verified,
                        COALESCE(SUM(duration_sec), 0) AS duration_sec
                    FROM corpus_items
                    GROUP BY day_group
                    ORDER BY day_group DESC
                    """
                ).fetchall()
                return {
                    "corpus_dir": str(CORPUS_DIR),
                    "total_count": int(row["total_count"] or 0),
                    "verified_count": int(row["verified_count"] or 0),
                    "pending_count": int(row["pending_count"] or 0),
                    "discarded_count": int(row["discarded_count"] or 0),
                    "total_minutes": round(float(row["total_sec"] or 0) / 60.0, 2),
                    "verified_minutes": round(float(row["verified_sec"] or 0) / 60.0, 2),
                    "disk_mb": round(float(row["total_bytes"] or 0) / 1048576.0, 2),
                    "days": [
                        {
                            "day": d["day_group"],
                            "count": int(d["count"]),
                            "verified": int(d["verified"] or 0),
                            "duration_sec": round(float(d["duration_sec"] or 0), 1),
                        }
                        for d in days
                    ],
                }
            finally:
                conn.close()

    def query_items(
        self,
        day: str = "",
        status: str = "all",
        q: str = "",
        min_dur: Optional[float] = None,
        max_dur: Optional[float] = None,
        limit: int = 200,
        offset: int = 0,
    ) -> Tuple[List[Dict[str, Any]], int]:
        where = ["1=1"]
        params: List[Any] = []
        if day:
            where.append("day_group = ?")
            params.append(day)
        if status and status != "all":
            where.append("status = ?")
            params.append(status)
        if q:
            where.append("(corrected_text LIKE ? OR raw_text LIKE ? OR polished_text LIKE ?)")
            like = f"%{q}%"
            params.extend([like, like, like])
        if min_dur is not None:
            where.append("duration_sec >= ?")
            params.append(min_dur)
        if max_dur is not None:
            where.append("duration_sec <= ?")
            params.append(max_dur)

        sql_where = " AND ".join(where)
        with self._lock:
            conn = self._connect()
            try:
                total = int(
                    conn.execute(f"SELECT COUNT(*) FROM corpus_items WHERE {sql_where}", params).fetchone()[0]
                )
                rows = conn.execute(
                    f"SELECT * FROM corpus_items WHERE {sql_where} ORDER BY created_at DESC LIMIT ? OFFSET ?",
                    params + [limit, offset],
                ).fetchall()
                return [dict(r) for r in rows], total
            finally:
                conn.close()

    def get_item(self, item_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                r = conn.execute("SELECT * FROM corpus_items WHERE id = ?", (item_id,)).fetchone()
                return dict(r) if r else None
            finally:
                conn.close()

    def update_item(
        self,
        item_id: str,
        corrected_text: Optional[str] = None,
        status: Optional[str] = None,
        speaker: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        sets = []
        params: List[Any] = []
        if corrected_text is not None:
            sets.append("corrected_text = ?")
            params.append(corrected_text)
        if status is not None:
            if status not in ("pending", "verified", "discarded"):
                raise ValueError("status 必须为 pending / verified / discarded")
            sets.append("status = ?")
            params.append(status)
        if speaker is not None:
            sets.append("speaker = ?")
            params.append(speaker.strip() or "me")
        if not sets:
            return self.get_item(item_id)
        params.append(item_id)
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(f"UPDATE corpus_items SET {', '.join(sets)} WHERE id = ?", params)
                conn.commit()
                r = conn.execute("SELECT * FROM corpus_items WHERE id = ?", (item_id,)).fetchone()
                return dict(r) if r else None
            finally:
                conn.close()

    def delete_item(self, item_id: str) -> bool:
        item = self.get_item(item_id)
        if not item:
            return False
        audio_path = CORPUS_DIR / item["audio_relpath"]
        try:
            audio_path.unlink(missing_ok=True)
        except Exception:
            pass
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("DELETE FROM corpus_items WHERE id = ?", (item_id,))
                conn.commit()
                return True
            finally:
                conn.close()

    def batch_replace(
        self,
        find_text: str,
        replace_text: str,
        day: str = "",
        status: str = "all",
    ) -> int:
        if not find_text:
            return 0
        items, _ = self.query_items(day=day, status=status, q=find_text, limit=5000)
        changed = 0
        with self._lock:
            conn = self._connect()
            try:
                for it in items:
                    old_t = it["corrected_text"] or it["polished_text"] or it["raw_text"]
                    new_t = old_t.replace(find_text, replace_text)
                    if new_t != old_t:
                        conn.execute(
                            "UPDATE corpus_items SET corrected_text = ? WHERE id = ?",
                            (new_t, it["id"]),
                        )
                        changed += 1
                conn.commit()
            finally:
                conn.close()
        return changed

    def export_subtitles_text(
        self,
        fmt: str = "srt",
        day: str = "",
        status: str = "all",
    ) -> str:
        items, _ = self.query_items(day=day, status=status, limit=10000)
        items.reverse()  # chronological order
        lines: List[str] = []
        cursor = 0.0
        if fmt == "vtt":
            lines.append("WEBVTT\n")
        for idx, it in enumerate(items, start=1):
            text = (it["corrected_text"] or it["polished_text"] or it["raw_text"] or "").strip()
            if not text:
                continue
            dur = max(0.5, float(it["duration_sec"] or 1.0))
            start, end = cursor, cursor + dur
            cursor = end + 0.15
            if fmt == "txt":
                lines.append(text)
            elif fmt == "vtt":
                lines.append(f"{_fmt_vtt_time(start)} --> {_fmt_vtt_time(end)}\n{text}\n")
            else:
                lines.append(f"{idx}\n{_fmt_srt_time(start)} --> {_fmt_srt_time(end)}\n{text}\n")
        return "\n".join(lines)


corpus_store = CorpusStore()


def new_corpus_id() -> str:
    return f"{int(time.time())}_{secrets.token_hex(4)}"


def today_group() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d")


async def build_tts_zip_bytes(
    items: List[Dict[str, Any]],
    speaker_override: str = "",
    target_sr: int = 0,
    lang_tag: str = "ZH",
) -> bytes:
    """Build a ZIP dataset ready for GPT-SoVITS (.list) + Fish Speech / CosyVoice / F5-TTS (metadata.jsonl)."""
    buf = io.BytesIO()
    list_lines: List[str] = []
    meta_lines: List[str] = []

    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as zf:
        seq = 0
        for it in items:
            src = CORPUS_DIR / it["audio_relpath"]
            text = (it["corrected_text"] or it["polished_text"] or it["raw_text"] or "").strip()
            if not src.exists() or not text:
                continue
            seq += 1
            wav_name = f"wavs/{seq:05d}.wav"
            wav_bytes = await convert_flac_to_wav_bytes(src, target_sr=target_sr)
            zf.writestr(wav_name, wav_bytes)
            spk = speaker_override.strip() or it.get("speaker") or "me"
            # GPT-SoVITS format: audio_path|speaker_name|language|text
            list_lines.append(f"{wav_name}|{spk}|{lang_tag}|{text}")
            meta_lines.append(
                json.dumps(
                    {
                        "id": it["id"],
                        "audio": wav_name,
                        "text": text,
                        "speaker": spk,
                        "duration_sec": it["duration_sec"],
                        "sample_rate": target_sr or it["sample_rate"],
                        "day": it["day_group"],
                    },
                    ensure_ascii=False,
                )
            )
        zf.writestr("tts.list", "\n".join(list_lines).encode("utf-8"))
        zf.writestr("metadata.jsonl", "\n".join(meta_lines).encode("utf-8"))
    return buf.getvalue()
