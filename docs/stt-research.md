# STT / ASR 接口调研 & asr-docker 差距分析

> 目的：为 `asr-docker` 的「统一 STT 协议」定范围。
> 方法：逐个查证产品实现 + 对比主流 STT API 形状 + 读 `asr-docker` 源码。
> 标注「未验证」的条目不做结论。

---

## 1. 结论摘要

1. **调研的产品里，没有一个定义自己的 STT 线协议。** 全部是「provider 配置 + 调第三方/本地引擎」。
2. **STT 的事实标准是 OpenAI 的 `/v1/audio/transcriptions`**，但大厂各自有偏离：xAI 用 `/v1/stt`，ElevenLabs 用 `/v1/speech-to-text`，Deepgram 用 `/v1/listen`，AssemblyAI 用异步 job。
3. **`asr-docker` 的骨架是对的**（OpenAI 兼容 + provider 路由 + 主备 + 润色），但 API 表面比业界窄：缺时间戳、流式、翻译、diarization、异步长任务，错误体也不标准。
4. **最该补的不是新协议，而是把「已声明的 OpenAI 形状」补完整**，让现成客户端不踩坑。

---

## 2. 逐个产品：STT 接口事实

### 2.1 OpenClaw（`openclaw/openclaw`，约 39.6 万★）

- 配置项 `stt.provider`，取值如 `openai`（Whisper）。
  - 证据：`clawtank.dev/blog/openclaw-voice-mode-guide` 明确写 `openclaw config set stt.provider "openai"`。
- Voice memo  transcription（语音消息转写）。
  - 证据：`getclawdbot.com` 对比文；README 第 75 行「Companion apps and nodes add voice…」。
- 社区插件各自接引擎，不统一：
  - `openclaw-voice`：faster-whisper（本地）。
  - `openclaw-livekit`：Deepgram Nova-3。
- **结论**：OpenClaw 不定义 STT 协议，只提供 provider 配置槽；具体引擎由插件决定。

### 2.2 Hermes Agent（`NousResearch/hermes-agent`，约 26.9 万★）

- 内置「voice memo transcription」（README 第 25 行）。
- 社区插件 `kesha-voice-kit` 使用环境变量 `HERMES_LOCAL_STT_COMMAND`，即**命令式 STT provider**。
  - 证据：`0xNyk/awesome-hermes-agent` 条目：「Plugs into `HERMES_LOCAL_STT_COMMAND` and `tts.providers.<name>.type: command`」。
- 模型侧「any OpenAI-compatible endpoint」。
- **结论**：Hermes 的 STT 是「命令 / OpenAI 兼容端点」两种 provider，无自定义协议。

### 2.3 OpenMausBot（`milind-soni/OpenMausBot`，约 3.1 万★，Apache-2.0）

- macOS：**端上 Apple speech recognition**（on-device）。
- Windows / Linux：**Fish Audio speech-to-text**。
- 证据：README 第 243、387、469 行。
- **结论**：STT 走 OS 端上 + 一家云厂商，无统一对外协议；这是「按平台能力选引擎」的典型。

### 2.4 Orca（`stablyai/orca`，约 15.9 万★）

- 只有 **Dictation**：「press a shortcut and talk. Orca types what you say…」（README 第 225 行）。
- 引擎未在 README 说明（很可能系统级/云）。
- **结论**：有输入侧 STT，无对外协议文档。

### 2.5 Paseo（`getpaseo/paseo`，约 2.7 万★）

- 「Voice control: Dictate tasks or talk through problems in voice mode.」
- 引擎与协议未说明。
- **结论**：有听写/语音模式，无可验证的 STT 协议。

### 2.6 T3 Code（`pingdotgg/t3code`，约 9.1 万★）

- README 无语音功能。
- **结论**：无 STT。

### 2.7 OpenBot（`CopilotKit/OpenBot`）

- 定位是 **AG-UI 协议** 的 agent 前端：「A Bot is any endpoint speaking AG-UI」。
- AG-UI 的音频能力只到**输入**：`AudioInputContent`（Swift SDK）、多模态输入。
- 证据：`ag-ui-protocol/ag-ui` 仓库 `sdks/community/swift/.../AudioInputContent.swift`；README「Images, audio, video, and documents in user input」。
- **结论**：有「音频输入」数据模型，**没有 STT 线协议，也没有转写端点**。

### 2.8 Grok Bot（xAI，闭源）→ 看 xAI STT API

- `POST /v1/stt`，`multipart/form-data`。
- 参数：`file` 或 `url`（二选一，≤50 MB）、`model=grok-voice-transcribe-2.0`、`language`、`format`（文本格式化）、`keyterm`、`diarize`、`multichannel`、`text_normalization`、`filler_words`、PII 脱敏。
- 响应：`{ text, language, duration, words:[{text,start,end}] }`。
- 流式：`wss://api.x.ai/v1/stt?model=…&encoding=…&sample_rate=…`。
- 证据：`docs.x.ai/developers/model-capabilities/audio/speech-to-text`、REST reference `/v1/stt`。
- **结论**：xAI 用**独立路径 `/v1/stt`**，不是 OpenAI 的 `/v1/audio/transcriptions`；但能力集是业界最全的一档。

---

## 3. 主流 STT API 形状对比

| 维度 | OpenAI | xAI | Deepgram | ElevenLabs Scribe | AssemblyAI |
|---|---|---|---|---|---|
| 路径 | `/v1/audio/transcriptions` | `/v1/stt` | `/v1/listen` | `/v1/speech-to-text` | `/v2/transcript`（异步） |
| 传输 | multipart | multipart（file/url） | raw body 或 `{url}` | multipart | JSON `{audio_url}` + 轮询 |
| 鉴权 | `Bearer` | `Bearer` | `Token` | `xi-api-key` | `authorization` |
| 时间戳 | `timestamp_granularities[]` | `words[]` | `words[]` / `utterances[]` | `word`/`character` | `words[]` |
| 说话人分离 | 单独模型 `*-diarize` | `diarize` | `diarize` | `diarize` + `num_speakers` | `speaker_labels` |
| 流式 | `stream=true` SSE | `wss://…/v1/stt` | `wss://…/v1/listen` | 实时模型 | `wss://streaming…` |
| 长音频 | 25 MB / 分片 | 50 MB 或 URL | 依赖上传 | 大文件/异步 | 异步 job + webhook |
| 热词 | `prompt` | `keyterm` | `keywords` | `keyterms` | `word_boost` |
| 其他 | `srt/vtt`、translations | `multichannel`、ITN、PII | `smart_format`、`paragraphs`、`summarize` | `tag_audio_events`、`detect_speaker_roles` | `disfluencies`、`format_text` |

**可验证结论**：路径、鉴权、字段名**全都不统一**；唯一被广泛复刻的是 OpenAI 的 multipart + `text` 响应 + `model` 字段。这印证了协议草案的原则 1/2：**对外锁 OpenAI 形状，对内做 adapter**。

---

## 4. asr-docker 现状（代码级）

来源：`yegetables/asr-docker` `main`。

### 4.1 端点

| 端点 | 说明 |
|---|---|
| `POST /v1/audio/transcriptions` | 业务主接口 |
| `GET /v1/models` | 返回 4 个基础模型 + `online:*` + `offline:*` |
| `GET /health` | 健康检查 |
| `GET /debug/last`、`/admin/*` | 调试/管理台 |

### 4.2 请求字段（`app/main.py: create_transcription`）

```python
file: UploadFile
model: str = "auto-polish"
language: str | None
prompt: str = ""
response_format: str = "json"
```

### 4.3 响应

- `json` → `{"text": "..."}`
- `text` → `text/plain`
- `verbose_json` → 自定义字段：
  `task, language, duration, text, raw_text, cleaned_text, polished, polish_note, engine, used_fallback, timings_ms`

### 4.4 已具备的能力

- provider 类型：`doubao_ime`（WS 流式）、`openai_compat`、`deepgram`
- 离线：SenseVoice / Paraformer / Whisper（sherpa-onnx CPU）+ Silero VAD
- 主备热切换、并行预跑、超时回退
- 双层润色（规则 + OpenAI 兼容 LLM）
- per-key 鉴权（`sk-asr-*`）、管理台
- 长音频：>25s 用 VAD 分段识别再拼接（`offline_manager._transcribe_sync`）

### 4.5 关键实现细节

- `_transcribe_openai_compat` 会把 PCM16k 包成 WAV，再 POST 到 `…/audio/transcriptions`，`response_format=json`。
- `_transcribe_deepgram` 用 `Authorization: Token`、`smart_format/punctuate`。
- 错误统一 `raise HTTPException(...)` → FastAPI `{"detail": ...}`。

---

## 5. 差距矩阵

图例：✅ 有 / ⚠️ 部分 / ❌ 无；优先级 P0（兼容必需）/ P1（能力）/ P2（增强）。

| 能力 | asr-docker | 业界基线 | 差距 | 优先级 |
|---|---|---|---|---|
| OpenAI 路径 `/v1/audio/transcriptions` | ✅ | ✅ | — | — |
| multipart `file/model/language/prompt` | ✅ | ✅ | — | — |
| `text` / `json` 响应 | ✅ | ✅ | — | — |
| `verbose_json` 标准 `segments`/`words` | ❌（自定义字段替代） | ✅ | 严格客户端会拿不到时间戳 | **P0** |
| `timestamp_granularities[]` | ❌ | ✅ | 字幕/对齐不可用 | **P0** |
| `srt` / `vtt` | ❌ | ✅ | 字幕场景不可用 | **P0** |
| 错误体 `{"error":{...}}` | ❌（`{"detail"}`） | ✅ | SDK 错误解析会失败 | **P0** |
| `/v1/audio/translations` | ❌ | ✅ | 翻译场景缺 | P1 |
| `temperature` | ❌ | ✅ | 采样控制缺 | P1 |
| `stream=true` SSE | ❌ | ✅ | 实时字幕/输入法体验差 | **P1** |
| 异步/长音频 job（>25MB） | ⚠️（内部 VAD 分段，无 job API） | ✅ | 大文件只能同步等 | **P1** |
| `diarize` 说话人分离 | ❌ | ✅ | 会议场景缺 | P1 |
| `keyterms`/热词 独立字段 | ⚠️（混在 `prompt`） | ✅ | 语义冲突 | P1 |
| `url` 输入 | ❌ | ✅（xAI） | 大文件上传不便 | P2 |
| `multichannel` / `encoding` / `sample_rate` 透传 | ❌ | ✅ | 专业音频场景缺 | P2 |
| ITN / `filler_words` | ❌ | ✅（xAI） | 可选 | P2 |
| PII 脱敏 | ❌ | ✅（xAI） | 可选 | P2 |
| `GET /v1/models/{id}` | ❌ | ✅ | 客户端探测缺 | P2 |
| 限流 / `RateLimit-*` | ❌ | ✅ | 多租户前必须 | P2 |
| `Idempotency-Key` | ❌ | ⚠️ | 重试安全 | P2 |

### 5.1 两个语义冲突（比缺功能更值得先改）

1. **`prompt` 语义**
   - OpenAI：引导转写风格/专有名词，应透传给引擎。
   - asr-docker：被当成「润色热词」，传给润色 LLM。
   - 建议：`prompt` 透传后端；新增 `x_hotwords` 给润色层。

2. **`verbose_json` 字段**
   - 顶层只应有标准字段（`task/language/duration/text/segments/words`）。
   - 自定义字段（`raw_text/polished/engine/...`）收进 `x`。
   - 现在客户端若按 OpenAI schema 解析，`segments` 缺失会直接报错。

---

## 6. 完善建议（按优先级）

### P0 — 先补齐「已声明的兼容」

1. 错误体改成 `{"error":{"message","type","param","code"}}`（保留 `detail` 过渡）。
2. `verbose_json` 增加 `segments` / `words`：
   - 在线引擎若返回时间戳则透传；
   - 离线用 Silero VAD 的分段边界生成**近似** segment 时间戳，word 级留空或按字均分（标注 `x.timestamps_estimated=true`）。
3. 支持 `timestamp_granularities[]`（`word`/`segment`）。
4. 支持 `srt` / `vtt` 输出（由 segments 生成）。
5. 明确 CORS、`X-Request-Id`、`Retry-After`。

### P1 — 补能力

6. `stream=true` SSE：`transcript.text.delta/segment/done/error`。
   - 豆包通道本身流式，优先接；离线可做「整段完成后一次性 done」的降级。
7. 长音频 job：`Prefer: respond-async` 或 `/v1/audio/transcriptions/jobs`。
8. `diarize` 透传（Deepgram/ElevenLabs/xAI 都支持）；不支持的引擎返回 `501` 并标能力位。
9. `prompt` / `x_hotwords` 拆分。
10. `/v1/audio/translations`（有 whisper 时可用；否则 `501`）。

### P2 — 增强

11. `url` 输入、`multichannel`、`encoding`、`sample_rate`。
12. `text_normalization` / `filler_words`。
13. PII 脱敏。
14. `GET /v1/models/{id}`、限流头、`Idempotency-Key`。

---

## 7. 不建议做的

- **不要新增自定义线协议。** 调研对象无一这么做；新增只会让客户端多写适配。
- **不要同时兼容 Deepgram/AssemblyAI 全套字段。** 以 OpenAI 为唯一对外形状，其他字段放 `x_*` 扩展，避免契约膨胀。
- **不要把实时会话（VAD+LLM+TTS）塞进 asr-docker。** 那是第三步的 `voice-gateway`，独立服务。

---

## 8. 参考

- OpenAI Audio API：`/v1/audio/transcriptions`、`/v1/audio/translations`
- xAI Speech to Text：`docs.x.ai/developers/model-capabilities/audio/speech-to-text`，`POST /v1/stt`，`wss://api.x.ai/v1/stt`
- Deepgram：`POST /v1/listen`，`Authorization: Token`
- ElevenLabs Scribe：`POST /v1/speech-to-text`，`model_id`、`timestamps_granularity`、`diarize`
- AssemblyAI：`POST /v2/transcript` 异步 + `wss://streaming…`
- AG-UI：`ag-ui-protocol/ag-ui`，`AudioInputContent`（仅输入）
- asr-docker 源码：`app/main.py`、`app/config.py`、`app/online_providers.py`、`app/offline_manager.py`、`app/polisher.py`
