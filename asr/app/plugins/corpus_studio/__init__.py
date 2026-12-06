"""Corpus Studio plugin: lossless TTS audio collector + HaoOne-style subtitle workbench."""
from __future__ import annotations

import time
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse, PlainTextResponse, Response

from app.plugins.base import BasePlugin, PluginManifest
from app.plugins.corpus_studio.storage import (
    AUDIO_DIR,
    CORPUS_DIR,
    build_tts_zip_bytes,
    corpus_store,
    new_corpus_id,
    probe_and_save_lossless_flac,
    today_group,
)


class CorpusStudioPlugin(BasePlugin):
    manifest = PluginManifest(
        id="corpus_studio",
        name="语料积累与字幕校对工作台",
        version="1.0.0",
        description="自动无损留存每次语音识别的原声（FLAC）与字幕，支持波形回放、批量查找替换、快捷键流水线校对及 SRT/VTT/TXT/GPT-SoVITS TTS 语料包导出。",
        nav_label="CORPUS STUDIO",
        default_enabled=True,
    )

    async def on_transcription_complete(
        self,
        audio_bytes: bytes,
        filename: str,
        result: Dict[str, Any],
    ) -> None:
        item_id = new_corpus_id()
        day = today_group()
        rel = f"audio/{day}/{item_id}.flac"
        dest = CORPUS_DIR / rel
        dur, sr = await probe_and_save_lossless_flac(audio_bytes, dest)
        fsize = dest.stat().st_size if dest.exists() else 0
        raw_t = (result.get("raw_text") or "").strip()
        pol_t = (result.get("text") or raw_t).strip()
        corpus_store.insert_item(
            {
                "id": item_id,
                "created_at": int(time.time()),
                "day_group": day,
                "audio_relpath": rel,
                "file_size": fsize,
                "duration_sec": dur or float(result.get("duration_sec") or 0.0),
                "sample_rate": sr,
                "engine": str(result.get("engine") or ""),
                "used_fallback": bool(result.get("used_fallback")),
                "raw_text": raw_t,
                "polished_text": pol_t,
                "corrected_text": pol_t,
                "status": "pending",
                "speaker": "me",
            }
        )

    def create_router(self, verify_admin_dep) -> APIRouter:
        router = APIRouter(dependencies=[Depends(verify_admin_dep)])

        @router.get("/stats")
        async def get_stats() -> Dict[str, Any]:
            return corpus_store.stats()

        @router.get("/items")
        async def list_items(
            day: str = Query(default=""),
            status: str = Query(default="all"),
            q: str = Query(default=""),
            min_dur: Optional[float] = Query(default=None),
            max_dur: Optional[float] = Query(default=None),
            limit: int = Query(default=200, ge=1, le=1000),
            offset: int = Query(default=0, ge=0),
        ) -> Dict[str, Any]:
            items, total = corpus_store.query_items(
                day=day, status=status, q=q, min_dur=min_dur, max_dur=max_dur, limit=limit, offset=offset
            )
            return {"items": items, "total": total}

        @router.put("/items/{item_id}")
        async def update_item(item_id: str, request: Request) -> Dict[str, Any]:
            body = await request.json()
            try:
                updated = corpus_store.update_item(
                    item_id=item_id,
                    corrected_text=body.get("corrected_text"),
                    status=body.get("status"),
                    speaker=body.get("speaker"),
                )
            except ValueError as e:
                raise HTTPException(status_code=400, detail=str(e))
            if not updated:
                raise HTTPException(status_code=404, detail="记录不存在")
            return {"ok": True, "item": updated, "stats": corpus_store.stats()}

        @router.delete("/items/{item_id}")
        async def delete_item(item_id: str) -> Dict[str, Any]:
            if not corpus_store.delete_item(item_id):
                raise HTTPException(status_code=404, detail="记录不存在")
            return {"ok": True, "stats": corpus_store.stats()}

        @router.post("/batch-replace")
        async def batch_replace(request: Request) -> Dict[str, Any]:
            body = await request.json()
            find_text = str(body.get("find") or "")
            replace_text = str(body.get("replace") or "")
            day = str(body.get("day") or "")
            status = str(body.get("status") or "all")
            if not find_text:
                raise HTTPException(status_code=400, detail="查找内容不能为空")
            changed = corpus_store.batch_replace(find_text, replace_text, day=day, status=status)
            return {"ok": True, "changed": changed}

        @router.get("/audio/{item_id}")
        async def stream_audio(item_id: str):
            item = corpus_store.get_item(item_id)
            if not item:
                raise HTTPException(status_code=404, detail="记录不存在")
            path = CORPUS_DIR / item["audio_relpath"]
            if not path.exists():
                raise HTTPException(status_code=404, detail="音频文件不存在")
            return FileResponse(path=str(path), media_type="audio/flac", filename=f"{item_id}.flac")

        @router.get("/export/subtitles")
        async def export_subtitles(
            fmt: str = Query(default="srt"),
            day: str = Query(default=""),
            status: str = Query(default="all"),
        ):
            fmt = fmt.lower()
            if fmt not in ("srt", "vtt", "txt"):
                raise HTTPException(status_code=400, detail="格式仅支持 srt / vtt / txt")
            content = corpus_store.export_subtitles_text(fmt=fmt, day=day, status=status)
            fname = f"subtitles_{day or 'all'}.{fmt}"
            return PlainTextResponse(
                content=content,
                headers={"Content-Disposition": f'attachment; filename="{fname}"'},
            )

        @router.get("/export/tts-zip")
        async def export_tts_zip(
            day: str = Query(default=""),
            status: str = Query(default="verified"),
            speaker: str = Query(default="me"),
            sample_rate: int = Query(default=0),
            min_dur: Optional[float] = Query(default=None),
            max_dur: Optional[float] = Query(default=None),
        ):
            items, _ = corpus_store.query_items(
                day=day, status=status, min_dur=min_dur, max_dur=max_dur, limit=5000
            )
            if not items:
                raise HTTPException(status_code=400, detail="当前筛选条件下没有可导出的语料")
            items.reverse()
            zip_bytes = await build_tts_zip_bytes(items, speaker_override=speaker, target_sr=sample_rate)
            fname = f"tts_corpus_{day or 'all'}_{status}.zip"
            return Response(
                content=zip_bytes,
                media_type="application/zip",
                headers={"Content-Disposition": f'attachment; filename="{fname}"'},
            )

        return router


corpus_studio_plugin = CorpusStudioPlugin()
