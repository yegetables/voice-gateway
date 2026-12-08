# 语音能力网关 API 协议草案 v0.1

> 适用项目：`asr-docker`（STT 网关）、`tts-docker`（TTS 网关）
> 状态：**草案**。标「待定」的条目需要确认后再冻结。
> 目标：一套客户端契约，两个服务共用；兼容层是原生层的投影，不是第二套实现。

---

## 0. 设计原则

1. **对外只有一种线协议：OpenAI 形状。**
   所有第三方 app（legado、Open WebUI、输入法、OpenClaw、Hermes）的「custom / OpenAI-compatible endpoint」槽位认的都是它。改 `base_url` 即通，不写适配。
2. **provider 是配置，不是协议。**
   调研的 OpenClaw / Hermes / OpenMausBot 全部用 `provider` 配置而非自定义线协议；xAI 的 TTS 是 `POST /v1/tts {text, voice_id, language}`，和 OpenAI 的 `{input, voice, response_format}` 字段完全不同。**服务端不存在通用 TTS/STT 协议，只存在通用客户端协议。**
3. **兼容层 = 原生层的投影。**
   `/v1/audio/*` 必须由原生 `/tts`、`/asr` 映射而来，禁止两套实现并行，否则一定漂移。
4. **能力要被发现，不要被猜。**
   `GET /v1/models` 带 `x_capabilities`（stream / clone / diarize / ssml / langs / formats）。客户端先查能力再选路径。
5. **流式从第一天进契约。**
   调研里 OpenMausBot、openclaw-voice 都是「按句流式朗读」；OpenAI 转写已有 `stream=true` 的 SSE 事件。即使 v1 先返回 501，字段和事件名也要先定。
6. **音频格式在边界统一。**
   内部统一 PCM16：STT 16 kHz mono，TTS 24 kHz mono；出入口用 ffmpeg 转码。

---

## 1. 通用约定

### 1.1 Base URL 与版本

```
https://<host>/v1/...
```

- 版本只放在路径里（`/v1`），不做 header 协商。
- 只允许**加法式**演进：新增字段/端点可以，修改既有语义不行。
- 弃用走 `Deprecation` / `Sunset` header，并保留至少一个大版本。

### 1.2 鉴权

| 用途 | Header | 说明 |
|---|---|---|
| 业务接口 | `Authorization: Bearer sk-asr-*` / `sk-tts-*` | 与 OpenAI 一致；兼容 `x-api-key` |
| 管理接口 | `Authorization: Bearer <ADMIN_SECRET>` | 仅 `/admin/*`，不与业务 key 混用 |

- 业务 key 在管理台创建/停用/删除，带 `last_used_at`、`usage_count`。
- 未配置 `ADMIN_SECRET` 时，管理接口返回 `503`，业务接口照常。

### 1.3 错误体（统一为 OpenAI 形状）

```json
{
  "error": {
    "message": "Unsupported audio format: .opus",
    "type": "invalid_request_error",
    "param": "file",
    "code": "unsupported_audio_format"
  }
}
```

- 现状 `asr-docker` 返回 FastAPI 的 `{"detail": "..."}`，**需要改**；可保留 `detail` 做过渡，但主字段必须是 `error`。
- `type` 枚举：`invalid_request_error` | `authentication_error` | `permission_error` | `rate_limit_error` | `provider_error` | `server_error`。

### 1.4 请求头

| Header | 方向 | 说明 |
|---|---|---|
| `X-Request-Id` | 双向 | 客户端可传；服务端必回。用于日志串联 |
| `Idempotency-Key` | 请求 | 对 TTS/长任务生效，同 key 返回同结果 |
| `X-Provider` | 响应 | 实际命中的后端，如 `local:gpt-sovits` |
| `X-Fallback` | 响应 | `true/false`，是否发生主备切换 |
| `Retry-After` | 响应 | 429/503 时给出 |
| `RateLimit-Limit/Remaining/Reset` | 响应 | 限流可观测 |

### 1.5 音频格式矩阵

| 方向 | 允许格式 | 备注 |
|---|---|---|
| STT 上传 | `flac, mp3, mp4, mpeg, mpga, m4a, ogg, oga, opus, wav, webm` | ⚠️ OpenAI 白名单**没有 `.opus`**；`.opus` 需重命名为 `.ogg`/`.oga` 或按内容嗅探 |
| TTS 输出 | `mp3, opus, aac, flac, wav, pcm` | `pcm` 为裸 PCM16LE |
| 内部 | PCM16 mono 16k（STT）/ 24k（TTS） | 入口用 ffmpeg 归一 |

### 1.6 幂等与缓存

- TTS：`(text_hash, voice_id, params_hash)` 命中即返回同一份音频字节。听书断点续播、重复请求都靠它。
- 长任务：`Idempotency-Key` 24h 内幂等。
- 响应带 `X-Cache: hit|miss`。

---

## 2. 模型与路由

### 2.1 `model` 命名

```
model :=
    "auto" | "auto-raw" | "auto-polish" | "auto-structured"   # 策略别名
  | "online:<provider_id>"                                     # 在线后端
  | "offline:<model_id>"                                       # 本地离线
  | "local:<engine>[:<variant>]"                               # 本机服务
```

示例：

```
auto-polish
online:doubao-ime-free
offline:sensevoice-int8
local:gpt-sovits:v5
local:indextts:2.5
online:xiaomimimo:v2.5
```

规则：
- `model` **永远表示「用哪个后端」**，不表示厂商的模型版本；版本进 variant。
- 策略别名由服务端路由表决定（主/备、超时、并行预跑）。
- 未识别的 `model` 返回 `404 model_not_found`，不要静默回退。

### 2.2 `GET /v1/models`

```json
{
  "object": "list",
  "data": [
    {
      "id": "local:gpt-sovits:v5",
      "object": "model",
      "owned_by": "local",
      "created": 1767225600,
      "x_capabilities": {
        "kind": "tts",
        "stream": true,
        "clone": true,
        "design": false,
        "ssml": false,
        "langs": ["zh", "en", "ja", "ko", "yue"],
        "formats": ["wav", "pcm", "ogg", "aac"],
        "max_chars": 2000,
        "sample_rates": [24000, 32000, 44100]
      }
    }
  ]
}
```

- 严格客户端会忽略未知字段，所以 `x_capabilities` 是安全的扩展点。
- 另提供 `GET /v1/models/{id}`，返回单个模型。

---

## 3. STT 接口

### 3.1 `POST /v1/audio/transcriptions`

`Content-Type: multipart/form-data`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `file` | file | 是* | 音频文件；与 `url` 二选一 |
| `url` | string | 是* | 公网可下载地址（xAI 支持，作为扩展） |
| `model` | string | 否 | 默认 `auto-polish` |
| `language` | string | 否 | ISO-639-1 |
| `prompt` | string | 否 | **引擎级**引导（专有名词/风格），透传给后端 |
| `response_format` | string | 否 | `json`(默认) / `text` / `srt` / `vtt` / `verbose_json` / `diarized_json` |
| `temperature` | float | 否 | 采样温度 |
| `timestamp_granularities[]` | string[] | 否 | `word` / `segment`（仅 `verbose_json` 生效） |
| `stream` | bool | 否 | `true` 时返回 SSE |
| `x_hotwords` | string | 否 | **本网关扩展**：给润色层的热词，与 `prompt` 分离 |
| `x_diarize` | bool | 否 | 说话人分离（透传后端） |
| `x_multichannel` | bool | 否 | 多声道独立识别 |
| `x_text_normalization` | bool | 否 | ITN（口语数字→书面） |
| `x_filler_words` | bool | 否 | 保留语气词 |

> ⚠️ 现状问题：`asr-docker` 把 `prompt` 当「润色热词」用。OpenAI 语义里 `prompt` 是**引擎引导**，必须拆开：`prompt` → 后端，`x_hotwords` → 润色层。

### 3.2 响应

**`json`**
```json
{ "text": "..." }
```

**`text`** — 纯文本（`text/plain`）。

**`verbose_json`**
```json
{
  "task": "transcribe",
  "language": "zh",
  "duration": 12.34,
  "text": "...",
  "segments": [
    { "id": 0, "start": 0.0, "end": 4.2, "text": "..." }
  ],
  "words": [
    { "word": "你好", "start": 0.0, "end": 0.4 }
  ],
  "x": {
    "raw_text": "...",
    "cleaned_text": "...",
    "polished": true,
    "engine": "online:doubao-ime-free",
    "used_fallback": false,
    "timings_ms": { "asr": 820, "polish": 140 }
  }
}
```

> 现状问题：`verbose_json` 缺 `segments`/`words`，且把自定义字段平铺在顶层。标准字段必须补齐，自定义字段收进 `x`（顶层保留兼容一段时间）。

**`diarized_json`**
```json
{
  "text": "...",
  "segments": [
    { "speaker": "S1", "start": 0.0, "end": 2.1, "text": "..." }
  ]
}
```

**`srt` / `vtt`** — 直接返回字幕文本（`text/plain`）。

### 3.3 流式（SSE）

请求 `stream=true`：

```
event: transcript.text.delta
data: {"type":"transcript.text.delta","delta":"你好","index":0}

event: transcript.text.segment
data: {"type":"transcript.text.segment","index":0,"start":0.0,"end":1.2,"text":"你好"}

event: transcript.text.done
data: {"type":"transcript.text.done","text":"你好，世界。","usage":{"duration":3.2}}

event: transcript.text.error
data: {"type":"transcript.text.error","error":{"message":"...","code":"provider_error"}}
```

- 事件名对齐 OpenAI 现有实现（`transcript.text.*`）。
- 豆包在线通道本来就是流式，v1 就可以先接它。

### 3.4 长音频 / 异步任务

两种触发方式（择一，建议 A）：

**A. `Prefer: respond-async`**
```
POST /v1/audio/transcriptions
Prefer: respond-async
→ 202 { "id": "tr_abc", "status": "queued" }
GET /v1/audio/transcriptions/tr_abc
→ { "id": "tr_abc", "status": "completed", "result": { ...verbose_json... } }
```

**B. 独立端点** `POST /v1/audio/transcriptions/jobs`

- 解决 25 MB 上限与超长文件；本地 VAD 分段后逐段识别再拼。
- 状态：`queued | processing | completed | failed`；支持 `callback_url`。

### 3.5 `POST /v1/audio/translations`

- 字段同 3.1（去掉 `language` 的语义差异）。
- 后端不支持时返回 `501 not_implemented`，并在 `x_capabilities` 标记。

---

## 4. TTS 接口

### 4.1 `POST /v1/audio/speech`（兼容层）

`Content-Type: application/json`

```json
{
  "model": "auto",
  "input": "要合成的文本",
  "voice": "v_ab12",
  "response_format": "mp3",
  "speed": 1.0,
  "instructions": "温柔一点",
  "stream_format": "audio",
  "x": {
    "emotion": "sad",
    "emotion_alpha": 0.8,
    "seed": 42,
    "sample_rate": 24000
  }
}
```

| 字段 | 说明 |
|---|---|
| `input` | 纯文本；SSML 走原生层 |
| `voice` | **只接受 `voice_id`**（见 4.3），不接受裸 `ref_audio` |
| `response_format` | `mp3`(默认) / `opus` / `aac` / `flac` / `wav` / `pcm` |
| `speed` | 0.5–2.0 |
| `instructions` | 自然语言风格指令（映射到 `emotion`/`style`） |
| `stream_format` | `audio`（裸分块音频）或 `sse`（见 4.4） |
| `x` | 厂商私有参数逃生舱，不承诺跨后端可移植 |

返回：`audio/*` 二进制流。

### 4.2 `POST /tts`（原生层，超集）

```json
{
  "text": "...",
  "model": "local:gpt-sovits:v5",
  "voice_id": "v_ab12",
  "format": "wav",
  "sample_rate": 24000,
  "speed": 1.0,
  "lang": "zh",
  "ssml": false,
  "emotion": "sad",
  "emotion_alpha": 0.8,
  "seed": -1,
  "stream": true,
  "stream_format": "sse"
}
```

- `/v1/audio/speech` 是它的投影：`input→text`、`voice→voice_id`、`response_format→format`、`model` 原样。
- 原生层额外支持：SSML、emotion、ref 融合、采样率、seed、多语言。

### 4.3 音色注册表

OpenAI 的 `voice` 是固定枚举，而 GPT-SoVITS / IndexTTS / MiMo 都是「参考音频/描述」驱动。用注册表桥接：

```
POST /v1/audio/voices
{
  "name": "旁白-温柔",
  "type": "preset | clone | design",
  "provider": "local:gpt-sovits",     // 可选，默认 auto
  "ref_audio": "file_id_or_data_url", // type=clone
  "ref_text": "参考音频的文本",        // 可选，GPT-SoVITS prompt_text
  "lang": "zh",
  "description": "温柔的女声，略带磁性", // type=design
  "emotion": null,
  "engine_params": {}                  // 后端私有
}
→ { "voice_id": "v_ab12", ... }

GET    /v1/audio/voices
GET    /v1/audio/voices/{voice_id}
DELETE /v1/audio/voices/{voice_id}
```

映射关系：

| `type` | 后端 | 实际参数 |
|---|---|---|
| `preset` | MiMo 内置音色 / Kokoro / Piper | `voice` 枚举 |
| `clone` | GPT-SoVITS / IndexTTS / MiMo VoiceClone | `ref_audio_path` |
| `design` | MiMo VoiceDesign | `description` 文本 |

### 4.4 TTS 流式事件（SSE）

```
event: tts.sentence.start
data: {"type":"tts.sentence.start","index":0,"text":"第一句。"}

event: tts.audio.delta
data: {"type":"tts.audio.delta","index":0,"audio":"<base64>","format":"pcm"}

event: tts.sentence.end
data: {"type":"tts.sentence.end","index":0}

event: tts.done
data: {"type":"tts.done","usage":{"chars":42,"audio_seconds":6.1}}

event: tts.error
data: {"type":"tts.error","error":{"message":"...","code":"provider_error"}}
```

- 按句切分是调研里所有产品的实际做法（OpenMausBot、openclaw-voice）。
- `stream_format=audio` 时直接返回 `audio/pcm` 分块，不包 SSE。

### 4.5 长文本 / 听书

`POST /v1/audio/narration`（扩展，非 OpenAI）：

```json
{
  "text": "整章文本",
  "voice": "v_ab12",
  "format": "mp3",
  "chunk": { "by": "sentence", "max_chars": 200 },
  "cache": true,
  "callback_url": null
}
```

- 服务端做分句 → 并发合成 → 顺序拼接 → 章节级缓存。
- 这一层是 `tts-docker` 相对裸模型的差异化，legado 这类听书场景直接受益。
- 也可用 `POST /v1/audio/speech` + `Prefer: respond-async` 复用同一套 job 机制。

---

## 5. Provider 配置模型（内部，不对外）

```yaml
providers:
  online:xiaomimimo:
    type: http
    adapter: openai_speech
    base_url: https://api.xiaomimimo.com/v1
    key_env: XIAOMI_MIMO_KEY
    capabilities: [preset, design, clone]

  local:gpt-sovits:
    type: http
    adapter: gpt_sovits_v2
    base_url: http://127.0.0.1:9880
    capabilities: [stream, clone]

  local:indextts:
    type: python
    adapter: indextts_v25
    module: indextts.infer_v2_5

  local:piper:
    type: command
    command: ["piper", "-m", "/models/zh.onnx", "-f", "-"]

  system:speechd:
    type: os
    backend: speech-dispatcher
```

`type` 只有四种：`http` / `python` / `command` / `os`。

- `command` 类型是 Hermes 的 `tts.providers.<name>.type: command` 模式的泛化，接本机任意 TTS CLI 成本最低。
- 每个 adapter 声明 `capabilities`，与 `/v1/models` 的 `x_capabilities` 同源。
- 配置热加载；adapter 与版本解耦（GPT-SoVITS v1→v5 字段变动隔离在 adapter 内）。

---

## 6. 客户端接入矩阵

| 客户端 | 需要的接口 | 接入方式 |
|---|---|---|
| legado（听书） | `GET /tts?text=...` | 保留一个 compat shim（URL 模板），内部转 `/v1/audio/speech` |
| Open WebUI | STT + TTS | `POST /v1/audio/transcriptions` + `POST /v1/audio/speech` |
| 语音输入法 | 仅 STT | `POST /v1/audio/transcriptions` |
| OpenClaw | TTS/STT provider | `base_url` 指向网关，`model` 用 `local:*` / `auto` |
| Hermes | TTS provider | `base_url` 或 `type: command` 指向网关/CLI |
| 自研视频/实时 | 双向 | 第三步的 `voice-gateway`，不塞进本网关 |

---

## 7. 错误码

| HTTP | `code` | 场景 |
|---|---|---|
| 400 | `invalid_request` | 参数缺失/类型错 |
| 400 | `unsupported_audio_format` | 格式不在白名单（含 `.opus`） |
| 401 | `invalid_api_key` | key 无效/停用 |
| 403 | `permission_denied` | key 无权访问该 model |
| 404 | `model_not_found` | `model` 未启用/不存在 |
| 404 | `voice_not_found` | `voice_id` 不存在 |
| 409 | `idempotency_conflict` | 同 key 不同请求体 |
| 413 | `payload_too_large` | 超过大小上限 |
| 422 | `unprocessable_audio` | 解码失败/空音频 |
| 429 | `rate_limit_exceeded` | 限流 |
| 500 | `provider_error` | 后端失败且无备用 |
| 501 | `not_implemented` | 后端不支持该能力 |
| 503 | `service_unavailable` | 未配置/未就绪 |

---

## 8. 版本与兼容策略

- `/v1` 内只做加法；删改走 `/v2`。
- 新增字段默认可选，服务端提供默认值。
- 自定义能力一律放 `x_capabilities`（响应）或 `x`（请求），不污染标准字段。
- OpenAPI 由 FastAPI 自动生成并发布，客户端可 codegen。

---

## 9. 待定问题

1. `voice` 是否允许直接传 `ref_audio`（省一次注册）？**建议：不允许，只接受 `voice_id`。**
2. `command` 类型 provider 是否做一级公民？涉及进程生命周期与安全边界。
3. 长任务用 `Prefer: respond-async` 还是独立 `/jobs` 端点？
4. 是否同时兼容 Deepgram / AssemblyAI 的字段别名（`keyterm`、`diarize`、`smart_format`）？
5. 多租户/配额现在就做，还是自用先行、后置？
