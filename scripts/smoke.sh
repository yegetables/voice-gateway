#!/usr/bin/env bash
set -euo pipefail

ASR_BASE="${ASR_BASE:-http://127.0.0.1:58715}"
TTS_BASE="${TTS_BASE:-http://127.0.0.1:58716}"

check() {
  local name="$1" url="$2"
  local code
  code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "$url" || true)"
  printf '%-28s %s\n' "$name" "$code"
  [ "$code" = "200" ]
}

check "asr /health" "$ASR_BASE/health"
check "asr /v1/models" "$ASR_BASE/v1/models"
check "tts /health" "$TTS_BASE/health"
check "tts /v1/models" "$TTS_BASE/v1/models"

printf 'asr transcribe: '
curl -s -o /dev/null -w '%{http_code}\n' --max-time 30 \
  -X POST "$ASR_BASE/v1/audio/transcriptions" \
  -F "model=auto-polish" -F "response_format=json" \
  -F "file=@${SMOKE_AUDIO:-/dev/null};type=audio/wav" || true

printf 'tts speech: '
curl -s -o /dev/null -w '%{http_code}\n' --max-time 30 \
  -X POST "$TTS_BASE/v1/audio/speech" \
  -H 'Content-Type: application/json' \
  -d '{"model":"group-tts/auto","input":"冒烟测试","response_format":"wav"}'
