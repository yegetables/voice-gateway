# voice-gateway

一个 monorepo，两个独立的语音能力镜像：

| 服务 | 镜像 | 默认端口 | 用途 |
|---|---|---|---|
| ASR | `ghcr.io/yegetables/asr-docker` | `58715` | OpenAI 兼容语音识别 |
| TTS | `ghcr.io/yegetables/tts-docker` | `58716` | OpenAI 兼容语音合成 |

用户可以只部署其中一个，也可以用 `deploy/stack/` 两个一起起。

## 目录

```
asr/                     ASR 服务（原 asr-docker）
tts/                     TTS 服务（原 tts-docker）
shared/voice_sdk/        共享适配器类型与错误
deploy/asr/              ASR compose（58715 + 1panel-network）
deploy/tts/              TTS compose（58716 + 1panel-network）
deploy/stack/            两个服务一起
docs/                    协议与调研
scripts/smoke.sh         两个服务的冒烟测试
```

## 部署

```bash
# 只部署 ASR
docker compose -f deploy/asr/docker-compose.yml up -d

# 只部署 TTS
docker compose -f deploy/tts/docker-compose.yml up -d

# 两个一起
docker compose -f deploy/stack/docker-compose.yml up -d
```

默认使用 fnOS 的 `1panel-network` 和 `58715` / `58716` 高位端口；其他环境先 `docker network create 1panel-network`，或改 compose 的 `networks:`。

线上（pve.fnos）**只使用远程镜像，不放源码**：目录只保留 compose、`.env` 和 `data/` 等持久化目录，`.env` 里 `PULL_POLICY=always`。详见 `deploy/README.md`。

## 本地构建

两个 Dockerfile 都以仓库根为构建上下文：

```bash
docker build -f asr/Dockerfile -t ghcr.io/yegetables/asr-docker:latest .
docker build -f tts/Dockerfile -t ghcr.io/yegetables/tts-docker:latest .
```

国内建议：

```bash
--build-arg APT_MIRROR=https://mirrors.ustc.edu.cn \
--build-arg PIP_INDEX_URL=https://mirrors.huaweicloud.com/repository/pypi/simple
```

## 接口

- ASR：`POST /v1/audio/transcriptions`、`GET /v1/models`、`/admin/*`
- TTS：`POST /v1/audio/speech`、`POST /tts`、`GET /v1/models`、`/v1/audio/voices`、`/v1/usage`、`/admin/*`

协议草案见 `docs/protocol-v0.1.md`。

## 冒烟测试

```bash
ASR_BASE=http://127.0.0.1:58715 TTS_BASE=http://127.0.0.1:58716 ./scripts/smoke.sh
```
