# Doubao Online + SenseVoice Offline OpenAI ASR Server

无 GPU、Linux amd64 可直接部署的 Docker 语音识别服务（单端口 `8000`）：
- **在线主引擎**：豆包输入法同款免费 WebSocket + Opus 流式协议（自动设备注册与失效重试）
- **离线热备引擎**：SenseVoiceSmall INT8 + Silero VAD（`sherpa-onnx` 纯 CPU 推理，支持直接挂载已有模型或在网页一键下载）
- **热备调度**：严格「一主一备」（主模型失败/超时自动切备用，备用可不设）；支持「离线备用同步预跑」开关，主模型超时时零等待直接输出离线结果
- **豆包风格文字润色**：对接任意 OpenAI 兼容免费 LLM，去口头禅、口误改口修正、热词纠偏、补全标点
- **权限分离**：`ADMIN_SECRET` 环境变量仅用于保护 Web 控制台；OpenAI 接口（`/v1/*`）密钥在 Web 控制台内自由创建、停用与删除

## 快速启动

```bash
cp .env.example .env
# 编辑 .env，至少修改 ADMIN_SECRET
docker compose up -d --build
```

启动后访问 `http://<你的服务器IP>:8000`，输入 `ADMIN_SECRET` 即可进入管理台：
- 切换热备策略与超时阈值
- 配置在线模型参数与润色 LLM
- 一键下载或挂载离线 SenseVoiceSmall INT8 模型（也可以直接把本机 `sensevoice/models` 里的 `sensevoice-onnx/` 和 `silero/` 复制到 `./models/` 目录，免下载直接生效）
- 网页直接录音或上传音频测试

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
