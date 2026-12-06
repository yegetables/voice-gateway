"""Voice registry: preset / design / clone (reference audio stored as a file)."""
from __future__ import annotations

import base64
import json
import secrets
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.audio import detect_audio_extension
from app.config import DATABASE_PATH, VOICES_DIR


def _decode_ref(ref_audio: str) -> bytes:
    raw = ref_audio.strip()
    if raw.startswith("data:"):
        _, _, payload = raw.partition(",")
    else:
        payload = raw
    return base64.b64decode(payload)


class VoiceStore:
    def __init__(self, db_path=DATABASE_PATH, voices_dir: Path = VOICES_DIR) -> None:
        self.path = str(db_path)
        self.voices_dir = Path(voices_dir)
        self.voices_dir.mkdir(parents=True, exist_ok=True)
        self._init()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _init(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS voices (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    type TEXT NOT NULL,
                    ref_audio_path TEXT,
                    ref_text TEXT,
                    lang TEXT,
                    description TEXT,
                    provider TEXT,
                    engine_params TEXT,
                    created_at REAL NOT NULL
                )
                """
            )

    def create(
        self,
        *,
        name: str,
        type: str = "preset",
        ref_audio: Optional[str] = None,
        ref_text: str = "",
        lang: str = "",
        description: str = "",
        provider: str = "",
        engine_params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        voice_id = "v_" + secrets.token_hex(6)
        ref_path = None
        if ref_audio:
            data = _decode_ref(ref_audio)
            if len(data) > 20 * 1024 * 1024:
                raise ValueError("ref_audio too large (max 20 MB)")
            folder = self.voices_dir / voice_id
            folder.mkdir(parents=True, exist_ok=True)
            target = folder / ("ref" + detect_audio_extension(data))
            target.write_bytes(data)
            ref_path = str(target)

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO voices
                (id, name, type, ref_audio_path, ref_text, lang, description, provider, engine_params, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    voice_id,
                    name,
                    type,
                    ref_path,
                    ref_text,
                    lang,
                    description,
                    provider,
                    json.dumps(engine_params or {}, ensure_ascii=False),
                    time.time(),
                ),
            )
        return self.get(voice_id) or {}

    def get(self, voice_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM voices WHERE id = ?", (voice_id,)).fetchone()
        return self._row(row)

    def resolve(self, ref: str) -> Optional[Dict[str, Any]]:
        """Resolve by id first, then by exact name."""
        if not ref:
            return None
        found = self.get(ref)
        if found:
            return found
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM voices WHERE name = ? ORDER BY created_at DESC LIMIT 1", (ref,)
            ).fetchone()
        return self._row(row)

    def list(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM voices ORDER BY created_at DESC").fetchall()
        return [self._row(r) for r in rows if r]

    def delete(self, voice_id: str) -> bool:
        found = self.get(voice_id)
        if not found:
            return False
        with self._connect() as conn:
            conn.execute("DELETE FROM voices WHERE id = ?", (voice_id,))
        folder = self.voices_dir / voice_id
        if folder.exists():
            for item in folder.iterdir():
                item.unlink(missing_ok=True)
            folder.rmdir()
        return True

    @staticmethod
    def _row(row: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
        if row is None:
            return None
        item = dict(row)
        try:
            item["engine_params"] = json.loads(item.get("engine_params") or "{}")
        except Exception:
            item["engine_params"] = {}
        return item
