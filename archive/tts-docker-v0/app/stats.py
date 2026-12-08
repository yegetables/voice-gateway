"""Minimal SQLite usage statistics (metadata only, no audio or transcript)."""
from __future__ import annotations

import sqlite3
import time
from typing import Any, Dict, List

from app.config import DATABASE_PATH


class StatsStore:
    def __init__(self, path=DATABASE_PATH) -> None:
        self.path = str(path)
        self._init()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=10)
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _init(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS usage (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts REAL NOT NULL,
                    api_key TEXT,
                    provider TEXT,
                    profile TEXT,
                    model TEXT,
                    voice TEXT,
                    characters INTEGER DEFAULT 0,
                    audio_seconds REAL DEFAULT 0,
                    ok INTEGER DEFAULT 1,
                    latency_ms REAL DEFAULT 0,
                    error TEXT
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_usage_ts ON usage(ts)")

    def record(
        self,
        *,
        provider: str,
        profile: str,
        model: str,
        voice: str = "",
        characters: int = 0,
        audio_seconds: float = 0.0,
        ok: bool = True,
        latency_ms: float = 0.0,
        error: str = "",
        api_key: str = "",
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO usage
                (ts, api_key, provider, profile, model, voice, characters, audio_seconds, ok, latency_ms, error)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    time.time(),
                    (api_key or "")[:12],
                    provider,
                    profile,
                    model,
                    voice,
                    int(characters or 0),
                    float(audio_seconds or 0.0),
                    1 if ok else 0,
                    float(latency_ms or 0.0),
                    error or "",
                ),
            )

    def summary(self, days: int = 7) -> Dict[str, Any]:
        since = time.time() - max(1, days) * 86400
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows: List[sqlite3.Row] = conn.execute(
                """
                SELECT date(ts, 'unixepoch') AS day, provider,
                       COUNT(*) AS requests,
                       SUM(CASE WHEN ok=1 THEN 1 ELSE 0 END) AS ok_requests,
                       SUM(characters) AS characters,
                       SUM(audio_seconds) AS audio_seconds
                FROM usage
                WHERE ts >= ?
                GROUP BY day, provider
                ORDER BY day DESC, provider
                """,
                (since,),
            ).fetchall()
            total = conn.execute(
                """
                SELECT COUNT(*) AS requests,
                       SUM(CASE WHEN ok=1 THEN 1 ELSE 0 END) AS ok_requests,
                       SUM(characters) AS characters,
                       SUM(audio_seconds) AS audio_seconds
                FROM usage WHERE ts >= ?
                """,
                (since,),
            ).fetchone()
        return {
            "days": days,
            "total": dict(total) if total else {},
            "by_day_provider": [dict(r) for r in rows],
        }

    def recent_failures(self, limit: int = 20) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT ts, provider, profile, model, error FROM usage WHERE ok=0 ORDER BY ts DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]
