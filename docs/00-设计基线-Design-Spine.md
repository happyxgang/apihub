# 设计基线（Design Spine）— LiteLLM 内核商用 LLM Hub

> 本文档为 PRD 与架构文档的唯一事实来源（single source of truth）。所有数字、命名、定义均为可直接引用的"标准答案"。技术名词保留英文。  
> 版本：v1.0 ｜ 基线日期：2026-06-06 ｜ 路由内核：LiteLLM Proxy（OpenAI 兼容网关）

---

## 1. 产品一句话定位 + 三层产品架构

### 1.1 一句话定位

> **一个以 LiteLLM 为路由内核、OpenAI 协议兼容的商用 LLM Hub：统一聚合多家大模型 provider，提供智能路由与故障转移、按 token 精确计费与对账、细粒度多租户密钥与配额、以及生产级监控与用量统计。**

对标关系：能力对标 OpenRouter，商用形态（计费/SLA/合规/控制台）对标腾讯云 TokenHub，内核复用 LiteLLM。

### 1.2 三层产品架构

| 层 | 名称 | 目标用户 | 核心心智 | 关键能力 |
|---|---|---|---|---|
| L1 | **开发者自助层（Developer Self-Serve）** | 个人开发者 / 小团队 | "改一行 base_url 就能用" | 统一 API（OpenAI `/v1/chat/completions`）、API Key 自助创建、模型广场 Model Gallery、体验中心 Experience Center、预付费 credits 钱包、用量自查 |
| L2 | **企业层（Enterprise）** | 企业客户 / 组织 | "可治理、可对账、可审计" | 组织/团队/项目分层、RBAC、分层预算与配额、虚拟密钥批量签发与轮换、后付费账单与发票、专属/自定义推理服务（Custom Service）、SLA 承诺、数据处理与安全协议（DPSA） |
| L3 | **平台运营层（Platform Operations）** | 平台运营 / SRE / 财务 | "可定价、可监控、可结算" | 模型与 provider 接入管理、定价与计价维度配置（含 margin/加价）、对账与出账、限流策略中心、监控大盘（TTFT/TPOT/RPM/TPM）、欠费冻结与宽限期、审计与合规、容灾路由 |

---

## 2. 完整功能清单矩阵

归属列含义：**TH**=TokenHub 有；**OR**=OpenRouter 有；**LL**=LiteLLM 已内置可复用；**自研**=需在 LiteLLM 之上自研/增强。

| # | 功能模块 | TH | OR | LL | 自研 | 说明 |
|---|---|:--:|:--:|:--:|:--:|---|
| 1 | 统一 OpenAI 协议入口 `/v1/chat/completions` | ✓ | ✓ | ✓ | — | LiteLLM Proxy 原生 |
| 3 | SSE 流式输出 | ✓ | ✓ | ✓ | — | OpenAI `data:[DONE]` |
| 4 | Function Calling / 工具调用 | ✓ | ✓ | ✓ | — | |
| 5 | 深度思考 reasoning（`reasoning_effort`/`reasoning_content`） | ✓ | ✓ | ✓ | — | reasoning_tokens 计量需补齐 |
| 6 | 多模型聚合 / Model Gallery | ✓ | ✓ | 部分 | ✓ | LiteLLM 有 model_list，目录/卡片/筛选/对比 UI 需自研 |
| 7 | 模型回退 fallbacks（models 数组） | — | ✓ | ✓ | — | LiteLLM Router fallbacks |
| 8 | Provider 偏好路由（order/only/ignore/sort/max_price） | — | ✓ | 部分 | ✓ | LiteLLM 有 order/fallback；max_price/百分位偏好需自研 |
| 9 | Auto Router 智能路由（成本/质量权衡） | — | ✓ | 部分 | ✓ | LiteLLM 有 cost-based-routing；prompt 分析型需自研 |
| 10 | 价格加权负载均衡（simple-shuffle） | — | ✓ | ✓ | — | LiteLLM 默认 simple-shuffle |
| 11 | 重试 / 冷却 / pre-call checks | — | — | ✓ | — | num_retries / cooldown / context filter |
| 12 | API Key 管理（细粒度可访问范围） | ✓ | ✓ | ✓ | — | LiteLLM virtual keys + models 白名单 |
| 13 | Provisioning / Management Key（CRUD 子 key） | — | ✓ | ✓ | — | LiteLLM `/key/*` 端点 |
| 14 | 在线推理服务 Online Inference（Default/Custom） | ✓ | — | 部分 | ✓ | 一模型多服务 + 独立计费 + 状态机需自研 |
| 15 | 服务状态机（NotEnabled/Creating/Running/Stopped） | ✓ | — | — | ✓ | 自研业务态机 |
| 16 | 计费模式（Pay-as-you-go / TPM Reservation） | ✓ | — | 部分 | ✓ | LiteLLM 有 spend tracking；预留容量计费需自研 |
| 17 | 按 token 花费追踪（input/output 分计） | ✓ | ✓ | ✓ | — | LiteLLM SpendLogs + cost map |
| 18 | 缓存输入 Cached Input 独立计价 | ✓ | ✓ | 部分 | ✓ | usage 暴露 cached_tokens，独立计价规则需自研 |
| 19 | 分档/阶梯定价（按 input length） | ✓ | 部分 | 部分 | ✓ | LiteLLM 支持 custom pricing；tiered 规则引擎需自研 |
| 20 | reasoning 过程分开计价 | ✓ | ✓ | 部分 | ✓ | |
| 21 | 区域化定价（多 region 价目表） | ✓ | 部分 | ✓ | 部分 | |
| 22 | 自定义定价 / margin / 加价（转售抽成） | — | ✓ | ✓ | — | LiteLLM fee/margin |
| 23 | 预付费 credits 钱包 | — | ✓ | 部分 | ✓ | LiteLLM 有 budget；钱包/充值/退款/过期需自研 |
| 24 | 后付费账单 + 发票（Invoice） | ✓ | — | 部分 | ✓ | 出账周期/发票需自研 |
| 25 | 欠费冻结 + 自动恢复 | ✓ | 部分 | 部分 | ✓ | 余额≤0 暂停、充值恢复需自研业务逻辑 |
| 26 | 宽限期 + 资源保留删除（15 天） | ✓ | — | — | ✓ | 自研 |
| 27 | 多档通知（余额/欠费/宽限期/资源释放） | ✓ | — | — | ✓ | 站内信/SMS/邮件 |
| 28 | 分层预算（org/team/user/key/customer） | — | 部分 | ✓ | — | LiteLLM 原生分层预算 |
| 29 | 限流（RPM/TPM/并发，按 key/team/user） | ✓ | ✓ | ✓ | — | LiteLLM rpm_limit/tpm_limit/max_parallel_requests |
| 30 | 限流策略中心（per-model/per-service 配额） | ✓ | ✓ | 部分 | ✓ | 策略可视化与下发需自研 |
| 31 | 用量统计（服务/模型/Key 三维度） | ✓ | ✓ | ✓ | 部分 | LiteLLM `/spend/*` `/user/daily/activity` |
| 32 | 用量趋势图（max/min/avg，多粒度） | ✓ | — | 部分 | ✓ | OLAP + 图表自研 |
| 33 | 模型监控（TTFT/TPOT/RPM 实时） | ✓ | — | 部分 | ✓ | LiteLLM 不直接产 TTFT/TPOT，需埋点 |
| 34 | 可观测性导出（Prometheus/OTEL/Datadog） | — | — | ✓ | — | LiteLLM callbacks |
| 35 | Caching（内存/Redis） | ✓ | — | ✓ | — | LiteLLM caching |
| 36 | Guardrails（内容过滤/PII 脱敏） | ✓ | 部分 | ✓ | 部分 | |
| 37 | 数据策略（默认不记录 prompt/completion） | — | ✓ | ✓ | — | LiteLLM turn_off_message_logging |
| 38 | 隐私路由（data_collection=deny / zdr） | — | ✓ | 部分 | ✓ | |
| 40 | 多租户实体（org/team/user/customer） | ✓ | 部分 | ✓ | — | LiteLLM 原生 |
| 41 | RBAC 角色体系 | ✓ | 部分 | ✓ | 部分 | LiteLLM 有角色枚举，需扩展业务角色 |
| 42 | SLA（99.5% + 凭证补偿） | ✓ | — | — | ✓ | 自研 SLA 引擎 |
| 43 | 对账（usage event → bill 强一致） | ✓ | 部分 | 部分 | ✓ | 幂等/不丢不重对账需自研 |
| 44 | 控制台 / Admin UI | ✓ | ✓ | 部分 | ✓ | LiteLLM 有简易 Admin UI，商用控制台自研 |
| 45 | 迁移指南 / 工具 | ✓ | — | — | ✓ | |
| 46 | 多区域/双域名容灾（.com 主 / .tech 备） | ✓ | 部分 | — | ✓ | |
| 48 | 审计日志（Audit Log） | 部分 | — | 部分 | ✓ | 管理操作全审计需自研 |

**结论**：约 40% 模块可直接复用 LiteLLM 内核（路由/key/budget/spend/caching/observability），约 35% 需在其上自研业务层（计费出账、钱包、服务状态机、监控指标、控制台、SLA、对账），约 25% 为增强（tiered 定价、隐私路由）。

---

## 3. 规模与 SLO 目标

> 以下为商用上线（GA）基线目标。分"上线门槛（GA Threshold）"与"规模目标（Scale Target，上线后 6 个月）"两档。

### 3.1 容量与吞吐

| 指标 | GA 门槛 | 规模目标 | 定义口径 |
|---|---|---|---|
| 网关峰值 QPS/RPS | ≥ 2,000 RPS | ≥ 10,000 RPS | 整个网关层（非单 pod）接收的入站请求/秒 |
| 单 pod RPS | ≥ 200 RPS | ≥ 300 RPS | 单 uvicorn worker（参考 LiteLLM 生产基准） |
| 并发流式连接数（in-flight SSE） | ≥ 20,000 | ≥ 100,000 | 同时保持的 SSE 长连接数 |
| 水平扩展单位 | 1 pod = 1 uvicorn worker | 同左 | 按 RPS 线性扩 pod |

### 3.2 延迟预算（网关额外延迟 = 端到端延迟 − 上游 provider 延迟，不含 LLM 推理本身）

| 分位 | GA 门槛 | 规模目标 | 范围 |
|---|---|---|---|
| p50 | ≤ 15 ms | ≤ 8 ms | 鉴权+路由+计量埋点 overhead |
| p95 | ≤ 40 ms | ≤ 25 ms | |
| p99 | ≤ 80 ms | ≤ 50 ms | |

> 说明：上述为**网关自身**附加开销，不含 provider 推理与网络往返。流式场景额外约束：网关对首字节（TTFB）的转发附加延迟 p99 ≤ 20 ms。

### 3.3 可用性 SLA（对齐 TokenHub）

| 项 | 标准答案 |
|---|---|
| 月可用性承诺 | **≥ 99.5%** / Service Month |
| 测量单位 | 5 分钟桶（288 点/天） |
| 可用性公式 | `Availability = (1 − Σ(每5分钟错误率) / 当月5分钟总桶数) × 100%` |
| 每5分钟错误率 | `失败请求数 / 全部请求数 × 100%` |
| 失败请求定义 | 返回 Internal Error（HTTP 500）的请求；**排除** QPS 超限(429)、网络故障、用户参数错误、计划内维护 |
| 有效请求定义 | 排除 未鉴权/未授权/欠费/错误 key 的请求 |
| 补偿阶梯（代金券） | <99.5% 且 ≥99.0% → 月费 10%；<99.0% 且 ≥95% → 25%；<95% → 50% |
| 补偿上限 | ≤ 当月 Monthly Service Fee；仅代金券，不退现 |
| 索赔窗口 | 次月第 5 个工作日后申请，截止次月第 60 个自然日；材料含 AppID+UIN+精确到分钟的故障时间 |

### 3.4 计费准确性与数据时延

| 指标 | 标准答案 |
|---|---|
| 计费准确性目标 | **99.99%**（计费金额误差率 ≤ 0.01%；usage event 不丢不重，强幂等） |
| usage event 丢失率 | ≤ 1e-6（百万分之一），通过幂等键 + 持久化队列保证 |
| 实时用量可见时延 | ≤ 60 s（调用完成到用量统计可见；对齐 LiteLLM `proxy_batch_write_at` 默认 60s） |
| 准实时监控时延（TTFT/TPOT/RPM/TPM） | ≤ 30 s（时序库刷新） |
| 余额扣减时延（credits 钱包） | ≤ 5 s（软实时，用于欠费判定） |
| 账单出账周期 | 自然月出账，次月第 1 个工作日生成草单，第 5 个工作日定版（final），UTC 口径 |
| 对账周期 | 每日 T+1 对账（usage event 表 ↔ spend log ↔ 钱包流水），月末全量对账 |

---

## 4. 技术选型决策表

| 领域 | 选型 | 理由 |
|---|---|---|
| 网关/路由内核 | **LiteLLM Proxy**（每 pod 1 uvicorn worker，水平扩展） | 原生 OpenAI 兼容、100+ provider、Router(simple-shuffle/fallback/retry/cooldown)、virtual keys、spend tracking、callbacks 全具备，直接作内核 |
| API 框架 | **FastAPI**（LiteLLM 自带）+ 自研业务服务用 FastAPI/Go | 与 LiteLLM 同栈，异步高并发；计费等强一致服务可用 Go 提性能 |
| OLTP（事务库） | **PostgreSQL 15+**（LiteLLM 强制依赖 `DATABASE_URL`） | virtual keys/预算/SpendLogs 原生落 Postgres；事务一致性强，承载账户/key/钱包/账单 |
| OLAP（分析库） | **ClickHouse** | 用量统计/趋势图（服务/模型/Key 三维、多粒度 max/min/avg）海量聚合；列存高压缩、亚秒聚合 |
| 缓存 | **Redis 7.0+**（host/port/password 分离配置，非 url） | LiteLLM caching、限流计数、usage-based routing；分离字段比 redis_url 快约 80 RPS |
| 消息队列/流处理 | **Kafka**（usage event 主干）+ Redis Stream（轻量缓冲） | usage event 持久化、不丢不重、削峰；ClickHouse 通过 Kafka engine 消费入仓 |
| 时序库 | **Prometheus + VictoriaMetrics**（长存）/ 监控指标；**ClickHouse** 承载业务级时序（TTFT/TPOT 明细） | Prometheus 抓 LiteLLM 指标；VictoriaMetrics 长期存储；TTFT/TPOT 分位明细落 ClickHouse |
| 对象存储 | **S3 兼容**（如 MinIO / 云 OSS） | 账单 PDF、导出报表、原始日志归档；LiteLLM 支持 s3/gcs callback |
| 鉴权 | 推理：**API Key (Bearer)**；控制台：**OIDC/OAuth2 + JWT**；管理：独立 Management Key | 推理走 LiteLLM virtual key；管理 key 与推理 key 分离（管理 key 不可调 completion） |
| 限流 | **LiteLLM 原生 rpm/tpm/max_parallel_requests** + Redis 全局令牌桶 | 账户级全局治理（多 key 不可绕过，对齐 OpenRouter）；per-model/per-service 配额自研下发 |
| 可观测性栈 | **Prometheus + OpenTelemetry + Grafana + Datadog/Langfuse** | LiteLLM callbacks 原生支持；透出 `x-litellm-response-cost`/`x-litellm-call-id` 做链路追踪 |
| 前端（控制台） | **React + TypeScript + Vite**（组件库 Ant Design / shadcn） | 商用控制台自研；LiteLLM Admin UI 仅作运维兜底 |
| 部署平台 | **Kubernetes**（RollingUpdate maxUnavailable:0/maxSurge:1，readiness on `/health/readiness`，terminationGracePeriodSeconds:620，HPA CPU 60%/Mem 80%） | 无损滚更、水平扩展；与 LiteLLM 生产部署建议一致 |
| 多区域 | 双站点（新加坡 intl / 广州），主域名 .com + 备域名 .tech 容灾 | 对齐 TokenHub 双站点容灾形态 |

---

## 5. 服务/微服务划分清单（历史设计与当前落地）

> 当前 GA 实现不再按下表 17 个微服务独立部署，而是按 `docs/02-架构设计文档.md` 的拓扑摘要收敛为 `gateway / control-plane / billing + Redis + Postgres`。下表保留为领域边界与未来抽取参考，功能域落地路径以 `docs/features/*/DESIGN.md` 为准。

| 服务 | 一句话职责 |
|---|---|
| **gateway-svc**（LiteLLM Proxy） | 接收 OpenAI 协议请求，鉴权、路由、fallback、重试、流式转发，产出 usage 与 cost header |
| **auth-svc** | 校验 API Key/JWT、可访问范围（Accessible Range）、租户身份与权限解析 |
| **key-svc** | 虚拟密钥与 Management Key 的 CRUD、轮换、启用/禁用、掩码展示、按 key 用量归属 |
| **routing-svc** | provider 偏好、Auto Router、max_price/百分位偏好、智能路由策略下发（LiteLLM routing_groups 配置面） |
| **inference-svc**（Online Inference） | 推理服务实例（Default/Custom）生命周期、状态机、专属 endpoint、TPM Reservation 预留容量管理 |
| **metering-svc** | 消费 gateway 产出的原始 usage，规范化为 usage event，写 Kafka，保证幂等去重 |
| **billing-svc** | 计价引擎（input/output/cached/reasoning 分计、tiered、margin）、钱包扣减、出账、发票、对账 |
| **wallet-svc** | 预付费 credits 钱包：充值、扣减、退款、过期、自动 top-up、余额≤0 欠费判定 |
| **quota-svc** | 配额与限流策略（RPM/TPM/并发）的配置、下发、全局计数（Redis） |
| **catalog-svc**（Model Gallery） | 模型/provider 目录、能力标签、上下文窗口、定价维度、筛选/对比元数据 |
| **usage-stats-svc** | 用量统计聚合（服务/模型/Key 三维、多粒度 max/min/avg），查询 ClickHouse |
| **monitor-svc** | 模型监控指标（TTFT/TPOT/RPM/TPM）计算与时序展示 |
| **notification-svc** | 余额告警/欠费提醒/宽限期到期/资源释放通知，多渠道（站内信/SMS/邮件） |
| **sla-svc** | 可用性测量（5 分钟桶）、错误率统计、补偿凭证计算与索赔工单 |
| **tenant-svc** | 账户/组织/团队/项目/用户实体与成员管理、RBAC |
| **audit-svc** | 所有管理操作的审计日志记录与查询 |
| **console-bff** | 控制台前端的 Backend-for-Frontend 聚合层 |

---

## 6. 计量与计费标准定义

### 6.1 计费单位与计价项

| 项 | 标准答案 |
|---|---|
| 基础计量单位 | **Token**（input/output/cached/reasoning 分别计数） |
| 计价单位 | **USD / 1,000,000 tokens（每百万 token）**（对齐 TokenHub） |
| 计价项（独立单价） | ① Input tokens（含 system prompt）② Output tokens ③ Cached Input ④ Reasoning tokens（推理过程，可选独立计价） |
| Cached Input | 命中缓存的输入 token，单价显著低于普通 Input（可低至 ~1/50） |
| 分档定价 | 按 input length 分档（tiered），如 `(0, 512k]` / `>512k+`，支持同档同价与差异化两种配置 |
| 区域化 | 价目表按 region 维护（如 Singapore），同名模型可有"原厂直连/平台托管"两变体不同价 |
| 加价/margin | 平台可在 provider 原价上配置 fee/margin（转售抽成），默认对齐 OpenRouter"零加价"可选 |

### 6.2 计量事件（Usage Event）字段（canonical）

```
usage_event {
  event_id            // 幂等键，全局唯一（见 6.3）
  request_id          // 关联 request log（= x-litellm-call-id）
  account_id / org_id / team_id / project_id
  api_key_id          // 归属 key
  service_id          // 推理服务实例（Default=模型名 / Custom=ep-xxxxxxxx）
  model               // 模型 API 参数名（如 deepseek-v4-pro）
  provider            // 上游 provider
  region              // 计价区域
  protocol            // openai
  input_tokens
  output_tokens
  cached_input_tokens
  reasoning_tokens
  total_tokens        // = input + output（用于计费总量）
  pricing_version     // 引用的价目表版本（快照）
  unit_price_snapshot // 计价时单价快照（input/output/cached/reasoning）
  computed_cost_usd   // 计算出的成本（高精度）
  billing_mode        // pay_as_you_go | tpm_reservation
  ts_request_start    // 请求开始时间（UTC）
  ts_request_end
  status              // success | failed | partial
  finish_reason       // stop | length | tool_calls
}
```

### 6.3 幂等键策略（强幂等，不丢不重）

- **event_id 生成**：`sha256(request_id + ":" + attempt_no)`，其中 `request_id` 来自网关生成的 `x-litellm-call-id`，`attempt_no` 为 fallback/retry 序号（同一逻辑请求的不同实际计费模型各产一条，绑定最终命中模型）。
- **去重落地**：metering-svc 在写入前以 `event_id` 做 Postgres 唯一约束 / ClickHouse `ReplacingMergeTree` 去重；Kafka 消费侧 at-least-once + 下游幂等 = effectively-once。
- **钱包扣减幂等**：wallet-svc 以 `event_id` 作为扣减流水唯一键，重复投递不二次扣款。

### 6.4 精度与四舍五入规则

| 规则 | 标准答案 |
|---|---|
| 单价存储精度 | USD/百万 token，存储为 **DECIMAL(18,8)** |
| 成本计算精度 | `computed_cost_usd = total_priced_tokens / 1e6 × unit_price`，中间结果保留 **DECIMAL(18,10)**，不提前舍入 |
| 计费舍入 | 单次调用成本**不舍入存储**（保留 10 位小数）；**出账时**按账单总额一次性 **round half-up 到 6 位小数 USD（micro-dollar）** |
| 钱包余额展示 | 展示到 4 位小数 USD；内部记账保留 6 位 |
| 最小计费颗粒 | 不设最小单次计费门槛（按实际 token 累计） |

### 6.5 预付费 credits 与后付费账单

| 模式 | 标准答案 |
|---|---|
| 预付费（credits 钱包） | 充值 → 按 usage event 实时扣减 → 余额≤0 触发欠费；支持自动 top-up（低于阈值充值）；未用 credits 可配 1 年过期 |
| 后付费（postpaid，企业） | 按 token 用量累计，自然月出账，次月第 1 工作日草单、第 5 工作日定版，生成 Invoice |
| 退款 | credits 交易后 24h 内可申请退款；手续费不退；加密支付不可退（对齐 OpenRouter）|

### 6.6 欠费与冻结策略（对齐 TokenHub）

1. **欠费判定**：available balance（现金余额 + 代金券）≤ 0 即进入欠费。
2. **冻结**：所有 postpaid 推理服务**立即暂停**（服务状态机 → Stopped），API 返回**欠费错误码**（`arrears_error`，HTTP 403）。
3. **恢复**：充值至正余额后服务**自动恢复**（→ Running）。
4. **宽限期**：在线推理服务暂停后保留 **15 天**，期满删除资源；宽限期结束前 **4 小时**发送到期提醒。
5. **通知**：余额告警（阈值触发）、欠费提醒（整点扣费转负时）、宽限期到期提醒、资源释放通知；渠道站内信/SMS/邮件；接收对象含账户创建者、全局资源协作者、财务协作者。

### 6.7 对账机制

- **三方对账**：每日 T+1 比对 ① usage event 表（metering-svc）② spend log（LiteLLM SpendLogs）③ 钱包流水（wallet-svc），三者 token 总量与金额必须一致。
- **差异处理**：差异 > 0.01% 触发告警与人工冲正流程，记录 audit log。
- **月末全量对账**：出账定版前做当月全量重算，比对增量累计值。

---

## 7. 核心数据实体清单（canonical 命名）

> 命名规范：实体表 `entity` 单数；ID 字段 `{entity}_id`；时间戳 UTC，字段后缀 `_at`。

| Canonical 名 | 说明 | 关键字段 |
|---|---|---|
| **Account** | 顶层付费主体（= 腾讯云主账号/UIN） | account_id, uin, app_id, status |
| **Organization** | 组织（Account 下可多组织） | org_id, account_id, name |
| **Team** | 团队（组织下，预算/权限边界） | team_id, org_id, max_budget |
| **Project** | 项目（团队下，用量归集维度） | project_id, team_id |
| **User** | 用户（控制台登录主体） | user_id, account_id, role |
| **ApiKey** | 推理虚拟密钥（sk- 前缀，长期有效） | api_key_id, key_hash, name, description, status, accessible_range, masked_key（前5+***+后4）, max_budget, rpm_limit, tpm_limit, created_at |
| **ManagementKey** | 管理/Provisioning key（不可调 completion） | mgmt_key_id, scope |
| **Model** | 模型 | model_id, display_name, api_param（如 glm-5）, provider, capabilities[], context_window, max_input, max_output, variant（vendor_direct/hosted） |
| **Provider** | 上游供应商 | provider_id, slug, region_variants[] |
| **Deployment** | 推理实例/部署（LiteLLM model_id 哈希） | deployment_id, model_id, provider, litellm_params_hash, weight |
| **InferenceService** | 在线推理服务（Default/Custom） | service_id（Default=模型名 / Custom=ep-xxxxxxxx）, type, billing_mode, state, endpoint |
| **RequestLog** | 请求日志 | request_id(=call_id), api_key_id, model, status, http_status, latency_ms, ts_start, ts_end（默认不存 prompt/completion 内容） |
| **UsageEvent** | 用量事件（计费基础，见 6.2） | event_id, request_id, tokens..., computed_cost_usd |
| **Bill / Invoice** | 账单/发票 | invoice_id, account_id, billing_period, total_usd, status（draft/final/paid）, line_items[] |
| **Wallet** | 钱包 | wallet_id, account_id, balance_usd, cash_balance, voucher_balance, auto_topup_threshold |
| **WalletTransaction** | 钱包流水 | txn_id, wallet_id, event_id（幂等）, amount_usd, type（debit/credit/refund） |
| **Quota** | 配额 | quota_id, scope（key/team/service/model）, rpm, tpm, max_parallel_requests |
| **RateLimitPolicy** | 限流策略 | policy_id, dimensions, thresholds, applies_to |
| **Voucher** | 代金券（SLA 补偿/营销） | voucher_id, account_id, amount_usd, expires_at |
| **AuditLog** | 审计日志 | audit_id, actor_user_id, action, target, before/after, ts |
| **PricingPlan** | 价目表（版本化快照） | pricing_version, region, model, input/output/cached/reasoning 单价, tiers[] |
| **PricingTier** | 分档定价 | tier_id, condition（input_length 区间）, prices |
| **SlaRecord** | SLA 测量记录 | sla_id, service_month, availability, compensation_tier |
| **Notification** | 通知记录 | notification_id, type, channel, recipient_role, ts |

---

## 8. 监控与统计指标体系

### 8.1 指标精确定义

| 指标 | 全称 | 定义 | 单位 |
|---|---|---|---|
| **TTFT** | Time To First Token | 从收到完整请求到返回**第一个 token** 的耗时 | ms |
| **TPOT** | Time Per Output Token | 首 token 之后**每个后续 output token** 的平均生成耗时（**不含**第一个 token） | ms |
| **TPS** | Tokens Per Second | 单请求 output 生成速率 = `output_tokens / (生成耗时秒)`；等价 `≈ 1000 / TPOT` | tokens/s |
| **吞吐（Throughput）** | — | 系统级 token 处理速率（input+output）/单位时间 | tokens/min 或 tokens/s |
| **RPM** | Requests Per Minute | 每分钟请求数（既是吞吐指标也是限流配额维度，限**并发**能力） | reqs/min |
| **TPM** | Tokens Per Minute | 每分钟 token 数（input+output 之和），既是吞吐也是限流配额维度，限**吞吐** | tokens/min |
| **首字延迟** | = TTFT（同义，业务用语） | 用户感知"开始出字"的时间 | ms |
| **端到端延迟（E2E Latency）** | — | 从请求发出到完整响应结束（含全部 token 生成） | ms |
| **网关附加延迟** | Gateway Overhead | E2E − 上游 provider 处理时间（鉴权+路由+计量开销，见 §3.2） | ms |
| **错误率（Error Rate）** | — | `失败请求数 / 全部请求数 × 100%`；SLA 口径按 5 分钟桶 | % |

### 8.2 分位定义（统一口径）

- **p50 / p95 / p99**：基于 **5 分钟滚动窗口**统计（对齐 OpenRouter provider 性能口径）。所有时序指标提供 **maximum / minimum / average** 三种汇总（对齐 TokenHub）。
- 监控时间范围：1 小时 / 今天 / 近 3 天 / 近 7 天 / 近 30 天 / 自定义。
- 用量统计粒度：1 分钟 / 5 分钟 / 1 小时。

### 8.3 业务指标 vs 技术指标

| 类别 | 指标 |
|---|---|
| **业务指标（Business Metrics）** | Input Tokens、Output Tokens、Cached Tokens、Reasoning Tokens、Total Tokens、TPM（吞吐口径）、API Requests、spend（USD）、cost（USD）、按服务/模型/Key 维度的用量、免费额度消耗、月可用性、SLA 补偿额 |
| **技术指标（Technical Metrics）** | TTFT、TPOT、TPS、RPM、Error Rate、网关附加延迟 p50/p95/p99、E2E 延迟、in-flight SSE 连接数、cache_hit 率、cooldown 触发次数、fallback 触发次数、上游 provider 错误码分布(400/401/403/429/500/503) |

> 关键区分：**TPM 在业务侧是"吞吐量度量(tokens/min)"，在限流侧是"配额上限"**；二者数值口径相同但用途不同，文档引用时须标注语境。**RPM 限并发，TPM 限吞吐。**

---

## 9. 命名与约定

### 9.1 服务命名

- 服务命名：当前部署服务使用 `gateway`、`control-plane`、`billing`；历史或未来抽取的微服务仍使用 `{domain}-svc`（如 `billing-svc`、`metering-svc`），见 §5。
- 自定义推理服务 ID：Default 服务 = 模型 API 参数名（如 `glm-5`）；Custom 服务 = `ep-` + 8 位（如 `ep-3f9ab2c1`）。

### 9.2 API 版本策略

| 项 | 标准答案 |
|---|---|
| 推理 API | 路径前缀 `/v1`（兼容 OpenAI `/v1/chat/completions`），版本随 OpenAI 协议 |
| 平台管理 API | 路径前缀 `/api/v1`（账户/key/billing/usage），独立演进 |
| 版本演进 | 主版本走路径（`/v1`→`/v2`）；非破坏性变更不升版；破坏性变更须并行旧版 ≥ 6 个月 |
| 弃用通知 | 价格/接口变更提前 **≥ 30 天**通知（对齐 ToS）|

### 9.3 错误码体系（对齐 OpenAI）

| HTTP | type | 含义 |
|---|---|---|
| 400 | `invalid_request_error` | 请求参数非法 |
| 401 | `authentication_error` | 鉴权失败（key 无效） |
| 403 | `model_not_available` | 模型不可用/无权限 |
| 403 | `arrears_error` | 欠费冻结（自研，余额≤0） |
| 429 | `rate_limit_exceeded` | 超 RPM/TPM 限流（**不计入 SLA 失败请求**） |
| 402 | `payment_required` | credits 负余额（预付费场景） |
| 500 | `engine_server_error` | 内部错误（**计入 SLA 失败请求**） |
| 503 | `service_unavailable` | 服务不可用 |

错误响应体：`{ "error": { "type": "<type>", "code": "<code>", "message": "...", "request_id": "<call_id>" } }`

### 9.4 ID 生成策略

| 实体 | 策略 | 示例 |
|---|---|---|
| 全局唯一 ID（account/org/team/user 等内部实体） | **ULID**（时间有序、26 字符、可排序） | `01J9...` |
| ApiKey | `sk-hub-v1-` + 随机 32 字节 base62；存储仅存 hash；展示掩码=前5+`***`+后4 | `sk-hub-v1-Ab3...` |
| ManagementKey | `mk-hub-v1-` + 随机 | |
| request_id / call_id | 网关生成 UUIDv7（= `x-litellm-call-id`） | |
| usage event_id | `sha256(request_id:attempt_no)`（幂等键，见 §6.3） | |
| Custom 推理服务 | `ep-` + 8 hex | `ep-3f9ab2c1` |
| Invoice | `inv-` + YYYYMM + 序号 | `inv-202606-000123` |

---

## 10. 多租户与权限模型

### 10.1 账户层级（隔离边界）

```
Account（付费主体 / UIN，钱包与账单边界）
 └─ Organization（组织，可选；大企业多组织）
     └─ Team（团队，预算与权限边界，绑定 max_budget）
         ├─ Project（项目，用量归集维度）
         └─ User（用户，控制台登录主体）
ApiKey ── 归属到 Account/Team/User，绑定 accessible_range（模型/服务白名单）
Customer（End User）── 透传 `user` 字段，用量归集到 customer 维度，不持有 key
```

- **隔离边界**：
  - **计费隔离**：以 **Account** 为钱包与账单边界；Team 为预算子边界。
  - **用量隔离**：按 service / model / api_key / project / customer 多维聚合，互不串号。
  - **数据隔离**：默认不存 prompt/completion；如开启 logging，组织内仅 admin 可见。
  - **限流隔离**：账户级**全局治理**（多 key/多账户不可绕过，对齐 OpenRouter）；可下沉到 team/key/service/model 维度。

### 10.2 RBAC 角色（canonical，对齐 LiteLLM + 扩展）

| 角色 | 范围 | 权限 |
|---|---|---|
| `platform_admin` | 平台 | 全权（模型/定价/provider/全租户运营） |
| `platform_viewer` | 平台 | 平台只读 |
| `org_admin` | 组织 | 组织内全权（团队/用户/预算/key） |
| `team_admin` | 团队 | 团队内 key 签发、预算分配、成员管理 |
| `developer` | 团队/项目 | 创建自己的 key、查看自己用量、调用推理 |
| `finance` | 账户/组织 | 账单、发票、对账、钱包（不可改模型/key） |
| `billing_viewer` | 账户 | 账单只读 |
| `customer` | End User | 仅作用量归集主体，无控制台权限 |

> 角色映射 LiteLLM：`platform_admin`→proxy_admin；`org_admin`→org_admin；`developer`→internal_user；`customer`→customer；`*_viewer`→对应 viewer 角色。

### 10.3 API Key 可访问范围（Accessible Range）

- 两档：**Select All**（账户下全部模型与推理服务）或 **Defined Range**（指定模型/服务集合）。
- 范围切换为**覆盖式**（非增量），切换后原范围立即失效。
- 默认每主账号 **50** 个 key 上限，超限走工单扩容。
- key 名称与 key 值创建后**不可修改**；删除不可逆且立即生效，需二次身份验证。

---

*基线结束。所有 PRD/架构文档须引用本文档的章节编号与字段命名；如需变更数字或定义，必须先更新本基线并标注版本。*