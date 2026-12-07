# tts-docker

一个可插拔的 TTS 网关原型：**对外一套 OpenAI 兼容接口，对内把不同 TTS 引擎做成插件，用 profile 组合路由与回退。**

- 面向局域网自用 / 自托管
- Docker 一键启动
- 内置可用的本地引擎（espeak-ng）和占位引擎（mock），开箱即跑
- 已预留 OpenAI 兼容 TTS、GPT-SoVITS 适配器

## 快速开始

### 方式 1：拉 GHCR 预构建镜像（推荐，和 asr-docker 一致）

```bash
cd tts-docker
cp .env.example .env          # 可选：设置 ACCESS_TOKEN
docker compose up -d
```

如果 GHCR 包是私有的：

```bash
docker login ghcr.io -u <你的GitHub用户名> -p <有 read:packages 权限的 token>
```

### 方式 2：本地源码构建

注释掉 `docker-compose.yml` 里的 `image:`，取消 `build:` 注释，然后：

```bash
docker compose up -d --build
docker compose logs -f tts
```

国内机器如果 apt / pip 慢，把 build 注释里的两行打开（TUNA / 阿里云在部分网络会 403；USTC 的 PyPI 索引 pip 可能解析不了，用华为云）：

```yaml
    # build:
    #   context: .
    #   args:
    #     APT_MIRROR: "https://mirrors.ustc.edu.cn"
    #     PIP_INDEX_URL: "https://mirrors.huaweicloud.com/repository/pypi/simple"
```

如果拉 `python:3.12-slim` 慢，给 Docker 配镜像加速（fnOS 的 Docker 设置里通常有“镜像加速”）。

打开：

- 演示页：`http://<主机IP>:58716/`
- API 文档：`http://<主机IP>:58716/docs`

> 本仓库的 `docker-compose.yml` 按 fnOS 惯例使用 `1panel-network` 和 `58716` 高位端口。
> 其他环境若没有该网络，先 `docker network create 1panel-network`，或把 `networks:` 改成默认。

### 发布镜像

仓库推到 GitHub 后，推送 `v*` 标签（或手动触发 Actions）即可构建并推送：

```bash
git tag v0.1.0
git push origin v0.1.0
```

工作流见 `.github/workflows/release.yml`。

首次启动会把默认配置写到 `./data/config.yaml`，之后编辑该文件并调用：

```bash
curl -X POST http://127.0.0.1:58716/admin/reload \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

## 接口

### OpenAI 兼容

```bash
curl -X POST http://127.0.0.1:58716/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"model":"group-tts/auto","input":"你好，世界","voice":"","response_format":"mp3"}' \
  --output hello.mp3
```

- `POST /v1/audio/speech`
- `GET  /v1/models`
- `GET  /v1/models/{id}`
- `GET/POST/DELETE /v1/audio/voices`
- `GET  /v1/usage?days=7`

### 原生

```bash
curl -X POST http://127.0.0.1:58716/tts \
  -H "Content-Type: application/json" \
  -d '{"text":"你好，世界","model":"group-tts/auto","format":"wav"}' \
  --output hello.wav
```

流式（按句 SSE）：

```bash
curl -N -X POST http://127.0.0.1:58716/tts \
  -H "Content-Type: application/json" \
  -d '{"text":"第一句。第二句。","model":"group-tts/auto","stream":true}'
```

### 管理

```bash
curl http://127.0.0.1:58716/admin/state \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

## 配置

`data/config.yaml`：

```yaml
default_profile: group-tts/auto

providers:
  - id: espeak
    type: espeak            # mock | espeak | openai_speech | gpt_sovits
    locality: local
    enabled: true
    voice: en

  - id: gpt-sovits
    type: gpt_sovits
    locality: local
    enabled: false
    base_url: http://127.0.0.1:9880

profiles:
  - id: group-tts/quality
    kind: tts
    members:
      - provider: gpt-sovits
        role: primary
      - provider: espeak
        role: fallback
```

路由规则：

- `model=group-tts/*` → 按 profile 的成员顺序尝试，失败自动回退
- `model=<provider_id>` 或 `<provider_id>/<model>` → 单 provider
- 未知 model（如 OpenAI 客户端发来的 `tts-1`）→ 落到 `default_profile`

## 已实现

- 统一错误体 `{"error": {...}}`
- `voice_id` 注册表（preset / clone / design），clone 的参考音频存文件
- profile 主备回退
- 按句 SSE 流式事件（`tts.sentence.start` / `tts.audio.delta` / `tts.sentence.end` / `tts.done`）
- SQLite 使用统计（只存元数据，不存音频/文本）
- 输出格式转码（mp3 / opus / aac / flac / wav / pcm）

## 目录

```
app/
  main.py            FastAPI 路由
  config.py          provider / profile 配置
  routing.py         profile 解析 + 回退
  adapters/          插件适配器
  voices.py          音色注册表
  stats.py           SQLite 统计
static/index.html    演示页
config/default.yaml  默认配置
```

## 后续计划

- 插件目录扫描 / 外部插件
- 真正的流式（边合成边出音频）
- `/v1/audio/speech` 的 `x` 扩展与能力位
- OpenAI 兼容 TTS / GPT-SoVITS 的联调
- 管理台 UI
