# 部署说明（fnOS / pve.fnos）

**线上只使用远程镜像，NAS 上不放源码，也不在本机构建。**

## NAS 目录

两个服务现在合并到一个目录，各自的数据用相对路径挂载：

```
/home/ajian/work/voice-gateway/
  docker-compose.yml     # 两个服务：asr + tts
  data/asr/              # ASR 数据（config.json、models/、logs/、corpus/ 里是容器写的内容）
  data/tts/              # TTS 数据（config.yaml、app.db、voices/、logs/）
```

语料库仍然挂在宿主机的大目录上（compose 里写绝对路径），例如：

```yaml
volumes:
  - "./data/asr:/data"
  - "/vol2/1000/back-datas/备份资料/个人语料:/data/corpus"
```

`docker logs` 只保留启动状态与首次生成的 access token；真实日志在两个服务的
`data/*/logs/app.log`（5 MB × 3 轮转），页面「日志」和 `GET /admin/logs` 均可查看。

## access token

- `ACCESS_TOKEN` 环境变量直接写在 compose 的 `environment:` 里，**不放 `.env`**。
- 不填也能启动：容器第一次运行时生成，并且**只在那一次的 `docker logs` 里打印**；
  之后从 `data/*/access_token` 读取，不再打印。
- 网页登录、`/admin/*` 管理接口都用它。
- 在「设置 → 管理员 API Key」里可以再签发长期管理令牌（`sk-admin-...`），
  用 `Authorization: Bearer <key>` 调用 `/admin/*`，适合远程/脚本管理。

## 首次部署 / 迁移

```bash
# 1. 在 NAS 上建目录
mkdir -p /home/ajian/work/voice-gateway/data/{asr,tts}

# 2. 迁移旧目录的数据（按需）
cp -a /home/ajian/work/asr-docker/data/.  /home/ajian/work/voice-gateway/data/asr/
cp -a /home/ajian/work/asr-docker/models/. /home/ajian/work/voice-gateway/data/asr/models/
cp -a /home/ajian/work/tts-docker/data/.  /home/ajian/work/voice-gateway/data/tts/

# 3. 写 docker-compose.yml（值直接写在 environment 里）

# 4. 起服务
cd /home/ajian/work/voice-gateway && docker compose up -d
```

旧的 `asr-docker/`、`tts-docker/` 目录确认新栈正常后即可删除（建议先移到回收目录）。

## 拉取与更新

```bash
docker compose pull && docker compose up -d
```

镜像：

- `ghcr.1ms.run/yegetables/asr-docker:latest`
- `ghcr.1ms.run/yegetables/tts-docker:latest`

本地开发机构建后用 `docker save | ssh ... docker load` 推送，如：

```bash
docker build -f asr/Dockerfile -t asr-docker:dev .
docker save asr-docker:dev | ssh pve.fnos 'docker load'
```

## 管理 API

```bash
TOKEN=...            # ACCESS_TOKEN 或设置页创建的管理员 Key
BASE=http://192.168.6.18:58715

curl -H "Authorization: Bearer $TOKEN" $BASE/admin/overview
curl -H "Authorization: Bearer $TOKEN" "$BASE/admin/logs?lines=200&level=ERROR"
curl -H "Authorization: Bearer $TOKEN" -X POST \
  -H 'Content-Type: application/json' -d '{"name":"ci"}' $BASE/admin/admin-keys
```

TTS 同理，端口 `58716`。
