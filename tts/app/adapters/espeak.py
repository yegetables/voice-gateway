"""Local adapter backed by the ``espeak-ng`` command."""
from __future__ import annotations

import asyncio
import os
import shutil
import tempfile

from app.adapters.base import AudioResult, BaseAdapter, SynthRequest
from app.errors import AdapterError

LANG_VOICES = {
    "zh": "cmn",
    "yue": "yue",
    "en": "en",
    "ja": "ja",
    "ko": "ko",
    "fr": "fr",
    "de": "de",
    "es": "es",
    "ru": "ru",
}


class EspeakAdapter(BaseAdapter):
    type = "espeak"
    preset_voices = ["auto", "en", "cmn", "yue", "ja", "ko", "fr", "de", "es", "ru"]

    def _pick_voice(self, req: SynthRequest) -> str:
        chosen = ((req.voice.name if req.voice else "") or "").strip()
        lang = (req.lang or (req.voice.lang if req.voice else "") or "").lower()
        if chosen and chosen.lower() != "auto":
            return chosen
        if lang:
            mapped = LANG_VOICES.get(lang.split("-")[0], "")
            if mapped:
                return mapped
        # auto: pick Mandarin for CJK text, English otherwise.
        if any("\u4e00" <= ch <= "\u9fff" for ch in req.text):
            return "cmn"
        default = (self.provider.voice or "auto").strip()
        return "en" if default.lower() == "auto" else default

    async def health(self) -> bool:
        return shutil.which("espeak-ng") is not None

    async def synthesize(self, req: SynthRequest) -> AudioResult:
        if shutil.which("espeak-ng") is None:
            raise AdapterError("espeak-ng is not installed", code="provider_unavailable")

        voice = self._pick_voice(req)
        speed = max(80, min(450, int(175 * max(0.5, min(2.0, req.speed)))))
        fd, path = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        try:
            # Write to a real file so espeak-ng can seek back and emit a valid
            # WAV header ( ``--stdout`` leaves a streaming placeholder size ).
            command = ["espeak-ng", "-v", voice, "-s", str(speed), "-w", path, "--stdin"]
            try:
                proc = await asyncio.create_subprocess_exec(
                    *command,
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                _, stderr = await asyncio.wait_for(
                    proc.communicate(req.text.encode("utf-8")), timeout=60
                )
            except asyncio.TimeoutError as exc:
                raise AdapterError("espeak-ng timed out", code="provider_timeout") from exc
            except FileNotFoundError as exc:
                raise AdapterError("espeak-ng is not installed", code="provider_unavailable") from exc

            if proc.returncode != 0:
                detail = stderr.decode("utf-8", "ignore").strip()[:300]
                raise AdapterError(f"espeak-ng failed: {detail}", code="provider_error")

            with open(path, "rb") as handle:
                data = handle.read()
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass

        if not data:
            raise AdapterError("espeak-ng produced no audio", code="provider_error")

        return AudioResult(data=data, format="wav", sample_rate=22050, provider=self.id)
