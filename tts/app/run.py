"""Container entrypoint: file logging, quiet docker logs.

``app.main`` configures logging (rotating file under the data dir) and prints
the startup banner; uvicorn is started with ``log_config=None`` so it does not
add console handlers of its own.
"""
from __future__ import annotations

import os

import uvicorn

from app.main import app

if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        log_config=None,
        access_log=True,
    )
