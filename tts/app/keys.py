"""API key store (SQLite) for the TTS gateway."""
from __future__ import annotations

import secrets
import sqlite3
import time
from typing import Any, Dict, List, Optional

from app.config import DATABASE_PATH


class KeyStore:
    def __init__(self, path=DATABASE_PATH) -> None:
        self.path = str(path)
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
                CREATE TABLE IF NOT EXISTS api_keys (
                    id TEXT PRIMARY KEY,
                    name TEXT,
                    key TEXT UNIQUE,
                    enabled INTEGER DEFAULT 1,
                    created_at REAL,
                    last_used_at REAL DEFAULT 0,
                    usage_count INTEGER DEFAULT 0
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS admin_keys (
                    id TEXT PRIMARY KEY,
                    name TEXT,
                    key TEXT UNIQUE,
                    enabled INTEGER DEFAULT 1,
                    created_at REAL,
                    last_used_at REAL DEFAULT 0,
                    usage_count INTEGER DEFAULT 0
                )
                """
            )

    def create(self, name: str = "", key: str = "") -> Dict[str, Any]:
        key = (key or "").strip() or ("sk-tts-" + secrets.token_urlsafe(24))
        key_id = "k_" + secrets.token_hex(6)
        with self._connect() as conn:
            try:
                conn.execute(
                    "INSERT INTO api_keys (id, name, key, enabled, created_at) VALUES (?, ?, ?, 1, ?)",
                    (key_id, name, key, time.time()),
                )
            except sqlite3.IntegrityError as exc:
                raise ValueError("key already exists") from exc
        return self.get(key_id) or {}

    def get(self, key_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM api_keys WHERE id = ?", (key_id,)).fetchone()
        return dict(row) if row else None

    def list(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM api_keys ORDER BY created_at DESC").fetchall()
        return [dict(row) for row in rows]

    def count(self) -> int:
        with self._connect() as conn:
            return int(conn.execute("SELECT COUNT(*) FROM api_keys").fetchone()[0])

    def verify(self, key: str) -> bool:
        if not key:
            return False
        with self._connect() as conn:
            row = conn.execute("SELECT id FROM api_keys WHERE key = ? AND enabled = 1", (key,)).fetchone()
            if not row:
                return False
            conn.execute(
                "UPDATE api_keys SET last_used_at = ?, usage_count = usage_count + 1 WHERE id = ?",
                (time.time(), row["id"]),
            )
            return True

    def toggle(self, key_id: str, enabled: bool) -> None:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE api_keys SET enabled = ? WHERE id = ?",
                (1 if enabled else 0, key_id),
            )
            if cur.rowcount == 0:
                raise ValueError("key not found")

    def delete(self, key_id: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM api_keys WHERE id = ?", (key_id,))

    # ------------------------------------------------------- admin API keys

    def create_admin(self, name: str = "", key: str = "") -> Dict[str, Any]:
        key = (key or "").strip() or ("sk-admin-" + secrets.token_urlsafe(24))
        key_id = "ak_" + secrets.token_hex(6)
        with self._connect() as conn:
            try:
                conn.execute(
                    "INSERT INTO admin_keys (id, name, key, enabled, created_at) VALUES (?, ?, ?, 1, ?)",
                    (key_id, name, key, time.time()),
                )
            except sqlite3.IntegrityError as exc:
                raise ValueError("key already exists") from exc
        return self.get_admin(key_id) or {}

    def get_admin(self, key_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM admin_keys WHERE id = ?", (key_id,)).fetchone()
        return dict(row) if row else None

    def list_admin(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM admin_keys ORDER BY created_at DESC").fetchall()
        return [dict(row) for row in rows]

    def toggle_admin(self, key_id: str, enabled: bool) -> None:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE admin_keys SET enabled = ? WHERE id = ?",
                (1 if enabled else 0, key_id),
            )
            if cur.rowcount == 0:
                raise ValueError("admin key not found")

    def delete_admin(self, key_id: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM admin_keys WHERE id = ?", (key_id,))

    def verify_admin_key(self, key: str) -> bool:
        if not key:
            return False
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id FROM admin_keys WHERE key = ? AND enabled = 1", (key,)
            ).fetchone()
            if not row:
                return False
            conn.execute(
                "UPDATE admin_keys SET last_used_at = ?, usage_count = usage_count + 1 WHERE id = ?",
                (time.time(), row["id"]),
            )
            return True
