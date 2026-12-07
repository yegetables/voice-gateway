# Doubao Online + SenseVoice Offline OpenAI ASR Server

无 GPU、Linux amd64 可直接部署的 Docker 语音识别服务（单端口 `8000`）：
- **在线主引擎**：豆包输入法同款免费 WebSocket + Opus 流式协议（自动设备注册与失效重试）
- **离线热备引擎**：SenseVoiceSmall INT8 + Silero VAD（`sherpa-onnx` 纯 CPU 推理，支持直接挂载已有模型或在网页一键下载）
- **热备调度**：严格「一主一备」（主模型失败/超时自动切备用，备用可不设）；支持「离线备用同步预跑」开关，主模型超时时零等待直接输出离线结果
- **豆包风格文字润色**：对接任意 OpenAI 兼容免费 LLM，去口头禅、口误改口修正、热词纠偏、补全标点
- **权限分离**：`ACCESS_TOKEN` 保护 Web 控制台与管理 API（也可在设置页签发管理员 Key）；OpenAI 接口（`/v1/*`）密钥在 Web 控制台内自由创建、停用与删除
- **安静日志**：运行日志写到 `data/logs/app.log`，`docker logs` 只保留启动状态和首次生成的 access token；页面「日志」与 `GET /admin/logs` 可查看

## 快速启动

```bash
cp .env.example .env
# 可选：编辑 .env 设置 ACCESS_TOKEN；不设置则首次启动生成并打印到 docker logs
docker compose up -d --build
```

启动后访问 `http://<你的服务器IP>:8000`，输入 access token（`ACCESS_TOKEN`，或首次启动日志里生成的那个）即可进入控制台（与 tts-docker 同一套 magpie 风格外壳）：

- **概览**：在线供应商 / 本地引擎 / 当前路由 / 最近一次识别与耗时
- **转写**：拖入文件或麦克风录音，选模型、语言、热词、时间戳粒度，结果可分段落与词级时间戳，导出 TXT / SRT / VTT / JSON
- **供应商**：在线通道（豆包 WS、OpenAI 兼容、Deepgram）增删改查与连通性测试；本地模型启用、下载（带进度）、预加载、释放
- **路由**：主模型 + 备用模型 + 回退超时 + 离线并行预跑，可一键测试
- **模型**：`/v1/models` 暴露的 id 与能力，group-stt/* 跟随当前路由
- **网关**：API Key 增删改查与 curl / OpenAI SDK 示例
- **用量**：Key 累计计数与最近一次识别
- **插件 / 语料**：插件启停；语料工作台保留每次识别的原始音频与字幕，支持校对、批量替换、导出 SRT/VTT/TXT 与 GPT-SoVITS 语料包

语言默认跟随浏览器时区（上海 → 简体中文），可在顶栏或设置页切换；`/v1/models` 公开，其余 `/v1/*` 在创建了 API Key 后需带 Key，未创建时匿名可用（与 tts-docker 一致）。

## OpenAI 客户端接入示例

先在 Web 控制台顶部点击「创建 OpenAI API 密钥」生成 `sk-asr-...`，再用该密钥调用：

```bash
curl http://127.0.0.1:8000/v1/audio/transcriptions \
  -H "Authorization: Bearer sk-asr-你的密钥" \
  -F file=@test.wav \
  -F model=auto-polish \
  -F response_format=json
```

支持的 `model` 名称：
- `auto-polish` / `whisper-1`：按当前「主要模型 → 备用模型」识别 + 双层润色
- `auto-raw`：按当前「主要模型 → 备用模型」识别，不润色
- `doubao-structured`：长语音结构化整理
- 也可直接传已启用的单模型标识（如 `online:doubao-ime-free`、`offline:sensevoice-int8`）

## 参考项目与致谢

本项目在协议实现、主备调度与润色体验设计上参考了以下开源项目与社区分享：

- [J3n5en/voicekey](https://github.com/J3n5en/voicekey)：豆包输入法免费在线 WebSocket + Opus 协议及设备注册逻辑参考
- [quanru/doubao-say](https://github.com/quanru/doubao-say)：Deepgram 渠道、中/英文独立润色 Prompt 及 5 秒超时自动回退原文机制参考
- [sayany（V2EX #1206174）](https://www.v2ex.com/t/1206174)：豆包在线 + SenseVoiceSmall 本地离线双模型组合思路参考
- [k2-fsa/sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx)：纯 CPU 离线推理引擎及 SenseVoiceSmall / Paraformer / Whisper INT8 / Silero VAD 模型资源
