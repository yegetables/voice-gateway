# 部署说明（fnOS / pve.fnos）

**线上只使用远程镜像，NAS 上不放源码，也不在本机构建。**

## NAS 目录只保留这些

```
asr-docker/
  docker-compose.yml     # 来自 deploy/asr/
  .env                   # PULL_POLICY=always + ADMIN_SECRET 等
  data/                  # 容器持久化
  models/                # 离线模型
  corpus/                # 语料

tts-docker/
  docker-compose.yml     # 来自 deploy/tts/
  .env                   # PULL_POLICY=always + ADMIN_SECRET
  data/
```

不要放 `app/`、`Dockerfile`、`requirements.txt`、`static/` 等源码。

## 拉取与更新

`.env` 里设置：

```bash
PULL_POLICY=always
```

然后：

```bash
docker compose pull
docker compose up -d
```

`PULL_POLICY` 可选值：`always`（线上）、`missing`（本地已有镜像时用本地）、`never`。

## 首次部署

```bash
# 从 monorepo 拷贝部署文件到 NAS
scp deploy/asr/docker-compose.yml pve.fnos:/home/ajian/work/asr-docker/
scp deploy/tts/docker-compose.yml pve.fnos:/home/ajian/work/tts-docker/
scp deploy/asr/.env.example pve.fnos:/home/ajian/work/asr-docker/.env   # 再改 ADMIN_SECRET / PULL_POLICY
scp deploy/tts/.env.example pve.fnos:/home/ajian/work/tts-docker/.env
```

镜像名：

- `ghcr.1ms.run/yegetables/asr-docker:latest`
- `ghcr.1ms.run/yegetables/tts-docker:latest`

## 本地构建（仅开发机）

源码只在 monorepo 里构建：

```bash
docker build -f asr/Dockerfile -t ghcr.io/yegetables/asr-docker:latest .
docker build -f tts/Dockerfile -t ghcr.io/yegetables/tts-docker:latest .
```

构建产物推 GHCR 后，NAS 只负责 `pull`。
