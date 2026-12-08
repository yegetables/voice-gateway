---
as_of: 2026-12-08
valid_until: 2026-12-15
units:
  volume: M/天、B/月
  price: ¥/M tokens（峰/谷分开）
  credits: 仅作换算，1 credit ≈ ¥0.0321
source_instance: magpie @ 192.168.6.18:13430（web）/ 127.0.0.1:3425（gateway）
owner: yegetables
---

# DeepSeek 渠道与额度（v7.1）

## 0. 速查

| 项 | 值 |
|---|---|
| 日用量 | **312.8 M/天**（峰 63.2 + 谷 249.6） |
| 月用量 | **9.39 B/月**（其中 1.34 B 现为免费） |
| 免费增量 | **270 M/天（8.10 B/月）** |
| 当前缺口 | 付费 268 M/天 vs 收入 270 M/天 → **基本打平** |
| 12/14 后缺口 | **43 M/天（1.29 B/月）** |
| 推荐主用 | WorkBuddy 5 号（免费） |
| 推荐备用 | **OpenCode Go $10**（余量 23%）> Command GOAT $10（余量 20%）> 数据宝按量 |
| 数据截止 | 2026-12-08 09:14 CST（7.72 天窗口） |
| 到期处理 | 2026-12-15 后**重新判断**，不机械重跑 |

---

## 1. 我的使用习惯

### 1.1 token 结构（实测）

| 类型 | 占比 | 每天 | 每月 |
|---|---|---|---|
| 输入（缓存未命中） | 1.68% | 5.25 M | 0.16 B |
| 缓存读 | **98.05%** | 306.7 M | 9.20 B |
| 输出 | 0.28% | 0.86 M | 0.03 B |
| **合计** | 100% | **312.8 M** | **9.39 B** |

> 口径：只统计 DeepSeek 系列。MiniMax / GLM 等为误调用或不用，已从计算中剔除。

### 1.2 峰谷拆分

| 时段 | token 占比 | 每天 | 每月 |
|---|---|---|---|
| 峰时（工作日 9–12、14–18） | 20.2% | 63.2 M | 1.90 B |
| 谷时（其余 + 周末/节假日） | 79.8% | 249.6 M | 7.49 B |

### 1.3 计费锚点（峰谷，credits → token）

| 时段 | credits/M | 1 credit = | ¥/M |
|---|---|---|---|
| 谷时 | 1.56 | 0.64 M | ¥0.050 |
| 峰时 | 3.01 | 0.33 M | ¥0.097 |
| 混合（20.2% 峰） | 1.85 | 0.54 M | ¥0.059 |

### 1.4 敏感性（缓存率是命门）

| 缓存读占比 | 谷时 ¥/M | 相对现在 | 9.39 B 的月成本（官方价） |
|---|---|---|---|
| 98.05%（现状） | ¥0.0474 | 1.0x | ¥445 |
| 90% | ¥0.1263 | 2.7x | ¥1,186 |
| 80% | ¥0.2243 | 4.7x | ¥2,106 |

> 结论：所有覆盖率都建立在 98% 缓存命中上；缓存率掉到 90%，成本和缺口同时翻 2–3 倍。

### 1.5 核实方式（magpie）

**A. 汇总（读/写/缓存总量）**

```bash
B=http://192.168.6.18:13430
# 先用 web key 换 cookie：浏览器打开  $B/?k=<MAGPIE_WEB_KEY>  一次
curl -s -b jar "$B/api/usage?period=7d" \
  | jq '{calls,input,output,cache_read,cache_write,reasoning,credits,cost,since}'
```

**B. 逐笔（用于峰谷分桶）**

```bash
for off in $(seq 0 500 4000); do
  curl -s -b jar "$B/api/usage/requests?period=7d&limit=500&offset=$off"
done > rows.jsonl
```

```python
# 每行一个记录：t / in / out / cache_read / credits
# 峰时 = 工作日 09:00–12:00、14:00–18:00（CST）
import json, datetime
peak_tok = valley_tok = peak_cr = valley_cr = 0
for line in open('rows.jsonl'):
    r = json.loads(line)
    dt = datetime.datetime.fromisoformat(r['t'].replace('Z','+00:00')) + datetime.timedelta(hours=8)
    pk = dt.weekday() < 5 and (9 <= dt.hour < 12 or 14 <= dt.hour < 18)
    tok = (r.get('in') or 0) + (r.get('out') or 0) + (r.get('cache_read') or 0)
    if pk: peak_tok += tok; peak_cr += r.get('credits') or 0
    else:  valley_tok += tok; valley_cr += r.get('credits') or 0
print('峰 tokens', peak_tok, 'credits/M', peak_cr/peak_tok*1e6)
print('谷 tokens', valley_tok, 'credits/M', valley_cr/valley_tok*1e6)
```

**C. 余额与签到**

```bash
curl -s -b jar "$B/api/usage/quotas" | jq '.[] | select(.provider|test("workbuddy")) | {provider,user,windows}'
curl -s -b jar "$B/api/settings" | jq '.workbuddyCheckin, (.checkinPlugins[]|select(.id=="workbuddy"))'
```

**D. 人工核对**

- 国内：`https://www.workbuddy.cn/profile/plans-usage`（登录后看奖励批次、消耗明细、基础 500）
- 国际：`https://www.workbuddy.ai/profile/plans-usage`

> **复测原则**：上面 A–D 只是“取数手段”，不是定时任务。页面结构、活动规则、模型价格随时会变，每次核对都要**重新判断**，不能机械沿用上一次的脚本结果或旧结论。只有在出现第 3 节「观察点」、用量明显变化、或需要做替换决策时才重新核对。

---

## 2. 各套餐真实额度与覆盖率

### 2.1 当前免费池（WorkBuddy）

| 来源 | credits/天 | 谷时等值 | 混合等值 | 稳定性 |
|---|---|---|---|---|
| 国内 4 号签到（4×100） | 400 | 256 M/天 | 216 M/天 | **促销**（随时停） |
| 国内 4 号基础（2,000/月） | 66.7 | 43 M/天 | 36 M/天 | 订阅（月清） |
| ai 日活 30 + 基础 100/月 | 33.3 | 21 M/天 | 18 M/天 | 促销（API 不算活跃） |
| **合计** | **500** | **320 M/天** | **270 M/天** | — |

- 余额：8,282 credits ≈ **4.5 B tokens**（混合 0.54 M/credit）
- 覆盖率：270 / 312.8 = **86%**（当前）
- 12/14 后（44.6 M/天 转付费）：270 / 312.8 → 缺口 **43 M/天**
- 加 1 个国内号：+116.7 credits/天 = **+63 M/天** → 覆盖缺口，余 20 M/天

### 2.2 付费备选（按我的结构折算）

| 方案 | 月费 | 实际消耗 | 覆盖率 | 缺口 | ¥/M | 稳定性 | 失效信号 |
|---|---|---|---|---|---|---|---|
| **OpenCode Go $10** | ¥67 | **$77.5**（Go 自己的价目） | **100%**（月限 $100 的 77%） | 0 | ¥0.0071 | 订阅 | 用量再涨 29% 顶到 $100；或价目表/模型调整 |
| **Command GOAT $10** | ¥67 | $80.1 | **100%**（额度 $100 的 80%） | 0 | ¥0.0071 | 订阅 | 用量再涨 25% 就顶到 $100 |
| 数据宝 3.2 折 | ¥171 | ¥171 | 100% | 0 | ¥0.0182 | **按量**（无额度风险） | 价格调整 |
| WorkBuddy 标准版 | ¥99 | 2.16 B | **23%** | 7.23 B | ¥0.046 | 订阅 | — |
| 火山方舟 9.5 折 | ¥509 | ¥509 | 100% | 0 | ¥0.054 | 按量 | 价格调整 |

> **Console 与 Go 的关系**：Console 是按量网关（充 credits、按 Console 价目扣，DeepSeek 现标 60% off = $0.12/$0.48/$0.0024）；Go 是 $10/月订阅，含月度用量额度，**额度按 Go 自己的价目表计算**，不是 Console 的折扣价。Go 超出额度后才回落到 Console credits（Extra Usage）。
>
> **Go 的 DeepSeek 价目**（来自 `https://opencode.ai/inference/go/v1/models`）：谷时 输入 $0.15 / 缓存 $0.003 / 输出 $0.60；峰时 ×2（工作日 UTC 01–04、06–10 = 北京 09–12、14–18）。月度额度 `go.monthly_usage.go = 100`。
>
> 按你的全部 DeepSeek 用量：峰 $0.884/天 + 谷 $1.698/天 = **$2.58/天 ≈ $77.5/月**，占 $100 的 **77%**。若 WorkBuddy 继续承担 44.6 M/天免费部分，Go 只需约 $55.3/月。

### 2.3 缺口与替换剧本

| 场景 | 缺口 | 动作 |
|---|---|---|
| 现状（12/14 前） | 0 | 保持 5 号池 |
| 12/14 后 | 43 M/天 | 加 1 个国内号（+63 M/天），或把 ai 免费流量切回国内 |
| 签到连续 2 天失败/401 | 500 credits/天 | 主路由切 **OpenCode Go**，WorkBuddy 降备 |
| 有号被封/风控 | 视号数 | 流量转 Go；GOAT 作第二备胎 |
| 用量涨 25% | ~78 M/天 | Go（余 23%）和 GOAT（余 20%）都会触顶，需开 Extra Usage 或转数据宝 |
| Go/GOAT 同时不可用 | 全部 | 数据宝按量兜底；最后火山 |

---

## 3. 信息源与有效期

| # | 内容 | 来源 | 核实日 | 有效期 | 方式 | 可信级 |
|---|---|---|---|---|---|---|
| 3.1 | DeepSeek V4.1-Flash 谷 ¥0.02/¥1/¥4、峰 ¥0.04/¥2/¥8 | api-docs.deepseek.com/zh-cn/quick_start/pricing | 12-08 | 12-15 | curl + 抓正文 | 官方 |
| 3.2 | 峰时 工作日 9–12、14–18（不含法定节假日） | 同上 | 12-08 | 12-15 | 同上 | 官方 |
| 3.3 | WorkBuddy 国内 500/月；标准版 ¥99=4,000 | codebuddy.cn/pricing | 12-08 | 12-15 | 抓页面表格 | 官方 |
| 3.4 | Buddy 加油站 100/天、批次约 30 天有效 | workbuddy.cn 后台批次 | 12-08 | 12-15 | 登录读批次 | 实测 |
| 3.5 | 国际 Free 100/月 + 30/天；Pro $10=2,000 | workbuddy.ai/docs/workbuddy/Subscription | 12-08 | 12-15 | r.jina.ai 渲染 | 官方 |
| 3.6 | 国际 DeepSeek 免费至 12/14 | x.com/WorkBuddy_AI（11-30、12-02、12-04） | 12-08 | 12-14 | opencli twitter | 官方 |
| 3.7 | ai 号 `deepseek-v4.1-flash` 344 M tokens 扣 0；`-sg` 150 M 扣 120.8 | 网关逐笔 | 12-08 | 12-15 | `/api/usage/requests` | 实测 |
| 3.8 | OpenCode Go $10、DS 月限 $100、5h/周/月；Go 价目 谷 $0.15/$0.003/$0.60、峰 ×2 | opencode.ai/console/go、/docs/console/go、`/inference/go/v1/models` | 12-08 | 12-15 | webfetch + curl | 官方 |
| 3.9 | Command GOAT $10、最多 $100、DS $100 | commandcode.ai/pricing | 12-08 | 12-15 | webfetch | 官方 |
| 3.10 | DeepRelay Plus $4.99、2.5B/250M、周限 1/4 | deeprelay.ai/pricing | 12-08 | 12-15 | curl 抓页 | 官方 |
| 3.11 | 数据宝/东信/TokenPlus/火山 的折扣与峰时段 | 比价截图（用户提供） | 12-08 | 12-15 | 截图 + 算术核对 | 二手 |
| 3.12 | 签到 +100/天、连签无 1,000 | workbuddy.cn 后台 + 成长计划页 | 12-08 | 12-15 | 登录读批次/连登 | 实测 |
| 3.13 | 签到积分优先抵扣 API 消耗 | workbuddy.cn 消耗明细（使用端=WorkBuddy） | 12-08 | 12-15 | 登录读明细 | 实测 |

### 观察点（触发即复验）

- **12/14**：国际版 DeepSeek 免费是否延期 → 影响 44.6 M/天
- **12/15**：本文档到期 → **重新判断**（页面、活动、价格都可能已变，不要机械重跑旧脚本）
- **签到**：`checkinPlugins` 出现 failed/401 → 切备用
- **Go**：价目表调整，或月用量突破 $100 额度（当前 77%，涨 29% 即触顶）
- **余额**：总池 < 3,000 credits → 启动加号或备用

### 变更记录

- v7.2（12-08）：合并渠道卡核实结论（原 `docs/deepseek-channels-20261208.md`），只保留这一份 token 文档
- v7.1（12-08）：修正 Go 的计费口径——Go 用**自己的价目表**（谷 $0.15/$0.003/$0.60、峰 ×2），不是 Console 的 60% off；覆盖数字 $53.4→**$77.5（77%）**；删除“折扣到期”假设
- v7（12-08）：按「使用习惯 / 套餐覆盖率 / 信息源」三段重构；第 1 节加 magpie 复测方式与敏感性表
- v6（12-08）：口径改峰谷 token/M；修 1 credit=0.617M 的错误；加 Go/GOAT 备用
- v5（12-08）：首版封存，含渠道卡与帖子核实摘要

## 4. 附：渠道卡核实（2026-12-08）

| 卡片 | 结论 | 依据 |
|---|---|---|
| OpenCode Go $10 | ✅ 属实 | DS V4.1 Flash 月 $100；5h/周/月；Go 价目谷 $0.15/$0.003/$0.60、峰 ×2 |
| Command GOAT $10 | ✅ 属实 | 最多 $100，DS $100 |
| DeepRelay Plus $4.99 | ✅ 属实 | 2.5B 输入 + 250M 输出/月；周限 = 月限 1/4；超额按量 |
| OpenDesign Go $10 | ✅ 属实（二手） | $120 等效、eco $220、5h $10、7 天 $30、倍率 0.5/0.27 |
| Mistral Pro $14.99 | ✅ 价格属实 | 学生 $5.99；**“Vibe $300 / API $30” 官方 pricing 无此数字，判无来源** |
| Synthetic Go $9 | ⚠️ 部分 | $9/月、积分按周再生属实；逐 token 单价需登录，放弃 |
| OpenDesign Plus $20 | ⛔ 放弃 | 需登录 `go.open-design.ai`；$290 coding plan / $20 top-model 无来源 |
| OpenScale $39 / $25 | ⛔ 无法核实 | `openscale.ai` 已 302 到 atom.com，疑似停运 |

- 放弃（不登录）：Synthetic 逐 token 单价、OpenDesign Plus 细项
- 不追：Synthetic 172 t/s、DeepRelay 113 t/s（社区数据，只能实测）
- 复验：官方 pricing 页 + `dog <domain>`；有效期 1 周，过期只重跑官方页
