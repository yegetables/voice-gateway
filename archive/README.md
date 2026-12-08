# archive

历史快照，不参与构建，也不随镜像发布。

## tts-docker-v0/

合并进 monorepo 之前的独立 `tts-docker` 项目源码（2026-12-07 的最后一版），
从旧工作区 `~/Work/tries/opencode/tts-docker/` 原样搬入，只去掉了 `.venv/`。

- 现在的实现是 `tts/`，已经多了 MiMo 适配器、API Key、magpie 风格控制台、
  access token、管理员 Key 和文件日志，这里仅作对照与回溯。
- 其中 `.github/`、`docker-compose.yml`、`README.md` 都停留在独立仓库时期的形态，
  不要照着部署。
- 快照里没有 `.env`，也没有任何真实密钥。

## tries-opencode-docs/

旧工作区 `~/Work/tries/opencode/docs/` 的原样快照（2026-12-08）：

- `protocol-draft.md`、`stt-research.md` 与仓库 `docs/protocol-v0.1.md`、`docs/stt-research.md`
  字节一致，留在这里只为保留当时的目录形态。
- `workbuddy-核实-20261208.md` 是 DeepSeek 渠道额度核实，和 voice-gateway 无关，
  属于别的项目，放在 archive 里避免污染 `docs/`。
