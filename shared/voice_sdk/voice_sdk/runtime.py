"""Runtime helpers shared by asr-docker and tts-docker.

- ``resolve_access_token``: one admin token per container, taken from
  ``ACCESS_TOKEN`` (legacy ``ADMIN_SECRET`` also accepted), or persisted in
  ``<data>/access_token`` and generated on first run.
- ``setup_logging``: everything goes to ``<data>/logs/app.log`` so docker logs
  only keeps the startup banner.
- ``read_log_tail``: the tail served by the web log viewer and the admin API.
"""
from __future__ import annotations

import logging
import os
import secrets
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any, Dict, List, Tuple

LOG_FORMAT = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"
LOG_MAX_BYTES = 5 * 1024 * 1024
LOG_BACKUPS = 3


def data_dir() -> Path:
    return Path(os.getenv("DATA_DIR", "/data"))


def resolve_access_token(directory: Path | str | None = None, prefix: str = "sk-adm") -> Tuple[str, str]:
    """Return ``(token, source)`` where source is env | file | generated."""
    env = (os.getenv("ACCESS_TOKEN") or os.getenv("ADMIN_SECRET") or "").strip()
    if env:
        return env, "env"

    base = Path(directory) if directory else data_dir()
    path = base / "access_token"
    try:
        existing = path.read_text(encoding="utf-8").strip()
    except OSError:
        existing = ""
    if existing:
        return existing, "file"

    token = f"{prefix}-{secrets.token_urlsafe(24)}"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(token + "\n", encoding="utf-8")
        try:
            path.chmod(0o600)
        except OSError:
            pass
    except OSError:
        # Read-only data dir: still usable for this process, printed at boot.
        pass
    return token, "generated"


def log_dir(directory: Path | str | None = None) -> Path:
    env = (os.getenv("LOG_DIR") or "").strip()
    if env:
        return Path(env)
    base = Path(directory) if directory else data_dir()
    return base / "logs"


def setup_logging(directory: Path | str | None = None, service: str = "voice") -> Path:
    """Send every log record to a rotating file; leave stdout to the banner."""
    target = log_dir(directory)
    target.mkdir(parents=True, exist_ok=True)
    path = target / "app.log"

    root = logging.getLogger()
    for handler in list(root.handlers):
        root.removeHandler(handler)
        try:
            handler.close()
        except Exception:
            pass
    root.setLevel(logging.INFO)

    handler = RotatingFileHandler(
        path, maxBytes=LOG_MAX_BYTES, backupCount=LOG_BACKUPS, encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter(LOG_FORMAT))
    root.addHandler(handler)

    # uvicorn is started with log_config=None, so its loggers propagate here.
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access", "httpx", "httpcore"):
        logger = logging.getLogger(name)
        logger.propagate = True
        logger.handlers = []

    logging.getLogger(service).info("logging initialised at %s", path)
    return path


def read_log_tail(
    path: Path | str,
    lines: int = 200,
    level: str = "",
    query: str = "",
    max_bytes: int = 1024 * 1024,
) -> Dict[str, Any]:
    file = Path(path)
    if not file.exists():
        return {"path": str(file), "size": 0, "lines": []}
    size = file.stat().st_size
    with file.open("rb") as handle:
        if size > max_bytes:
            handle.seek(-max_bytes, os.SEEK_END)
        payload = handle.read().decode("utf-8", "replace")
    rows: List[str] = payload.splitlines()
    if level:
        needle = f" {level.upper()} "
        rows = [row for row in rows if needle in row]
    if query:
        lowered = query.lower()
        rows = [row for row in rows if lowered in row.lower()]
    return {"path": str(file), "size": size, "lines": rows[-max(1, lines):]}


def log_files(path: Path | str) -> List[Dict[str, Any]]:
    file = Path(path)
    files = []
    for candidate in sorted(file.parent.glob(file.name + "*")):
        try:
            stat = candidate.stat()
        except OSError:
            continue
        files.append({"name": candidate.name, "bytes": stat.st_size, "mtime": int(stat.st_mtime)})
    return files
