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
shared/web/              两个服务共用的 Web 设计系统与外壳（app.css / shell.js）
deploy/asr/              ASR compose（58715 + 1panel-network）
deploy/tts/              TTS compose（58716 + 1panel-network）
deploy/stack/            两个服务一起
docs/                    协议与调研
archive/                 合并前的独立 tts-docker 快照（不参与构建）
scripts/smoke.sh         两个服务的冒烟测试
```

## Web 控制台

两个镜像都自带同一套控制台，风格与 magpie 一致（侧栏 Work / Models / Insights / Extend，顶部管理登录、语言、主题、重载）：

| 页面 | ASR | TTS |
|---|---|---|
| Overview | 在线供应商 / 本地引擎 / 路由 / 最近一次识别 | 供应商 / 组合 / 音色 / 7 天用量 |
| Playground | 上传或录音转写，带分段、词级时间戳、字幕导出 | 试听合成 |
| Providers | 在线通道与本地模型（下载 / 预加载 / 释放） | 合成引擎 |
| Routing | 主模型 + 备用模型 + 回退超时 | 组合与主备成员 |
| Models | `/v1/models` 里的 id 与能力 | 同上 |
| Gateway | API Key 增删改查与调用示例 | 同上 |
| Usage | Key 累计计数与最近一次识别 | 7 天请求 / 字符 / 音频 |
| Logs | 运行日志（级别/搜索/自动刷新） | 同左 |
| Plugins | 插件启停（语料工作台） | 适配器预设 |
| Corpus | 语料校对与导出（ASR 独有） | — |

- 语言默认取时区（`Asia/Shanghai` → 简体中文），可在设置页或顶栏切换，结果存入 `localStorage`。
- 访问令牌来自 `ACCESS_TOKEN`，不填则容器首次启动生成并只在那次 `docker logs` 里打印；登录后只走 `HttpOnly` cookie（`asr_admin_secret` / `tts_admin_secret`），页面不保存明文。
- 设置页可签发管理员 API Key（`sk-admin-...`），用 `Authorization: Bearer <key>` 远程调用 `/admin/*`；`GET /admin/logs` 提供日志检索。
- 运行日志写数据目录 `logs/app.log`（5 MB × 3），`docker logs` 只有启动状态。
- 前端零构建：`shared/web/app.css` + `shared/web/shell.js` 是共用外壳，各服务的 `static/` 只放自己的页面与字符串表。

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
