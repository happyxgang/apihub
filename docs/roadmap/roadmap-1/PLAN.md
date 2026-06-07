# Roadmap 1 规划：三服务 GA-core 纵切

> 本文基于当前 `llmhub/` 工程实现反推 Roadmap 1 的规划内容。Roadmap 1 的定位是“可运行、可测试、可继续演进的 GA-core / MVP 纵切”，不是完整商用 GA。完整 GA 红线与延后项以 [`../../03-GA范围与优先级建议.md`](../../03-GA范围与优先级建议.md) 为准。

## 1. 阶段定位

Roadmap 1 交付的是一条最小但真实的业务闭环：

```mermaid
flowchart LR
    client["Client OpenAI SDK"] --> gateway["gateway LiteLLM Proxy"]
    gateway --> provider["Upstream Provider"]
    gateway -. "usage callback" .-> billing["billing"]
    gateway --> controlPlane["control-plane"]
    controlPlane --> postgres["Postgres"]
    billing --> postgres
    gateway --> redis["Redis"]
```

这条闭环覆盖：

- OpenAI 兼容推理入口。
- 虚拟 API Key 的签发、校验、吊销与网关热路径鉴权。
- 每 key RPM 限流。
- usage 归一化、幂等落账、分项/分档计价、钱包扣款。
- 基础用量查询、钱包查询、手动对账。
- Helm/minikube 部署与单元、集成、集群 smoke 验收。

Roadmap 1 的核心价值不是“完整功能面”，而是把后续 Roadmap 需要依赖的三服务拓扑、计费事实源、密钥链路和部署测试基线先跑通。

## 2. 事实来源

| 类型 | 文档或路径 | 用途 |
|---|---|---|
| 全局基线 | [`../../00-设计基线-Design-Spine.md`](../../00-设计基线-Design-Spine.md) | 产品定位、计量口径、实体命名、指标定义 |
| 产品总纲 | [`../../01-产品需求文档-PRD.md`](../../01-产品需求文档-PRD.md) | 分期口径与功能域索引 |
| 架构总纲 | [`../../02-架构设计文档.md`](../../02-架构设计文档.md) | 当前 `gateway / control-plane / billing + Redis + Postgres` 拓扑 |
| GA 切线 | [`../../03-GA范围与优先级建议.md`](../../03-GA范围与优先级建议.md) | GA 红线、延后项和架构骨缝 |
| 功能状态 | [`../../features/README.md`](../../features/README.md) 与各功能域 `STATUS.md` | 当前实现证据与缺口 |
| 历史报告 | [`../../archive/07-集成测试报告.md`](../../archive/07-集成测试报告.md) | 合并后 GA-core 集群验收追溯 |

## 3. 当前实现基线

### 3.1 Gateway

Roadmap 1 已落地的数据面能力：

- LiteLLM Proxy 承载 OpenAI `/v1/chat/completions` 兼容入口。
- `openai/*` 透传到单一上游 provider。
- 自定义鉴权回调调用 `control-plane` 的 `/v1/auth/verify`，并做短 TTL 进程内缓存。
- Redis 分钟桶实现每 key RPM 限流；Redis 故障时限流 fail-open。
- `MeteringLogger` 从 LiteLLM logging object 中提取 usage 并上报 `billing`。

关键证据：

- `llmhub/services/gateway/litellm_config.yaml`
- `llmhub/services/gateway/callbacks/custom_auth.py`
- `llmhub/services/gateway/callbacks/metering_logger.py`

### 3.2 Control-plane

Roadmap 1 已落地的控制面能力：

- Account 创建与 Wallet 初始化。
- Team 创建。
- API Key 签发、hash 存储、校验、列表与吊销。
- 定价计划 upsert。
- 审计日志雏形，覆盖账户、团队、密钥和定价等管理操作。
- 管理 API 通过 `X-Admin-Key` 保护。

关键证据：

- `llmhub/services/control-plane/app/main.py`
- `llmhub/services/control-plane/app/service.py`

### 3.3 Billing

Roadmap 1 已落地的财务面能力：

- usage payload 归一化为 input/output/cached/reasoning/cache_creation 等计费输入。
- `event_id=sha256(request_id:attempt_no)` 强幂等键。
- `UsageEvent` 先持久化，再触发钱包扣款。
- 成功请求计费，失败请求标记 `skipped` 不扣费。
- pending 事件可在重复 ingest 或 reconcile 时重驱动扣款。
- 支持分项计价、分档计价、定价版本和 `unit_price_snapshot`。
- `WalletTransaction.event_id` 唯一约束保证扣款幂等。
- 提供钱包查询、用量汇总、单事件查询、定价查询和手动 reconcile。

关键证据：

- `llmhub/services/billing/app/main.py`
- `llmhub/services/billing/app/metering.py`
- `llmhub/services/billing/app/pricing.py`
- `llmhub/services/common/llmhub_common/pricing.py`
- `llmhub/services/common/llmhub_common/normalize.py`
- `llmhub/services/common/llmhub_common/models.py`
- `llmhub/services/common/llmhub_common/idempotency.py`
- `llmhub/services/common/llmhub_common/money.py`

### 3.4 数据与部署

Roadmap 1 已落地的数据与部署基线：

- Postgres 作为当前 OLTP 权威存储。
- Redis 用于限流计数。
- `0001_init.sql` 建立当前三服务所需基础表。
- seed 写入演示租户、钱包、密钥和模型定价计划。
- Helm Chart 部署 `gateway`、`control-plane`、`billing`、Postgres、Redis 与 db-migrate Job。
- `deploy-minikube.sh` 与 `smoke-test.sh` 支持本地集群部署和端到端检查。

关键证据：

- `llmhub/db/migrations/0001_init.sql`
- `llmhub/db/seed/seed.py`
- `llmhub/deploy/helm/llmhub/`
- `llmhub/deploy/scripts/deploy-minikube.sh`
- `llmhub/deploy/scripts/smoke-test.sh`
- `llmhub/Makefile`

## 4. Roadmap 1 范围

| 范围项 | 状态 | 说明 |
|---|---|---|
| OpenAI 推理入口 | 已交付 | 依赖 LiteLLM Proxy，Roadmap 1 只覆盖 OpenAI chat completions 主链路 |
| API Key 基础生命周期 | 已交付 | 签发、hash、verify、list、revoke 已有；Management Key 和 accessible range 不在本阶段 |
| 多租户基础归属 | 已交付 | 以 Account/Team 为最小实现；完整 Organization/User/Project/RBAC 后续补齐 |
| 每 key RPM 限流 | 已交付 | Redis 分钟桶；TPM、并发、账户级全局限流后续补齐 |
| usage event 与计费内核 | 已交付 | 归一化、幂等、计价、扣款闭环已跑通 |
| 分项/分档计价 | 已交付 | 包含 cached/reasoning/cache_creation 与 512k tier 相关测试 |
| 预付费钱包扣款 | 已交付 | 支持开户 fund 与 usage debit；充值、退款、auto-topup、欠费冻结后续补齐 |
| 基础对账 | 已交付雏形 | 当前为手动 `/v1/reconcile`；T+1 自动对账和 SpendLogs 三方比对后续补齐 |
| 基础用量查询 | 已交付 | Postgres 简单汇总；ClickHouse、趋势图、多维分析后续补齐 |
| Helm/minikube 部署 | 已交付 | 演示与集成验收可用；生产级 HA/DR 仍需硬化 |

## 5. 明确不纳入 Roadmap 1

以下能力不应在 Roadmap 1 中被描述为已完成，只能作为后续 Roadmap 输入：

- 多 provider deployment、fallback、retry、cooldown、provider 偏好与 Auto Router。
- Model Gallery、Provider 目录、模型卡片、筛选和对比 UI。
- Management Key、Accessible Range、自动轮换、掩码展示规则和二次验证删除。
- 完整 Organization/User/Project/Customer、OIDC/JWT、RBAC 角色矩阵。
- TPM、并发、账户级全局限流和限流策略中心。
- 欠费冻结、`arrears_error`、宽限期、充值恢复、退款、auto-topup。
- Bill/Invoice、自然月出账、T+1 定时对账、LiteLLM SpendLogs 三方比对。
- Guardrails、PII 脱敏、内容过滤、隐私路由、BYOK。
- Prometheus、OTEL、Grafana、TTFT/TPOT 埋点、SLA 5 分钟桶。
- 控制台、console-bff、Playground、报表订阅和体验中心。
- Kafka、ClickHouse、worker、生产级 HPA、Ingress/TLS、多区域 DR。

## 6. 里程碑拆分

### M1：三服务拓扑成型

目标：从早期多服务设想收敛为 `gateway / control-plane / billing + Redis + Postgres`。

验收信号：

- 三个应用服务可由 Helm 部署。
- `control-plane` 和 `billing` 共享 Postgres 事实源。
- `gateway` 热路径通过缓存和 Redis 限流避免把计费读写放入同步主链路。

### M2：密钥与租户归属闭环

目标：让真实推理请求能够通过虚拟 key 鉴权，并归属到正确账户。

验收信号：

- 无效 key 返回 401。
- 动态签发 key 后可立即调用。
- 不同账户 key 的 usage 与钱包扣款互不串号。

### M3：计量计费闭环

目标：让一次成功调用从 usage 采集到钱包扣款形成强幂等闭环。

验收信号：

- usage event 生成稳定 `event_id`。
- 同一事件重放不重复扣款。
- 失败请求不计费。
- 分项与分档价格计算符合黄金向量。

### M4：基础治理与验证

目标：具备最小限流、审计、部署和自动化测试基础。

验收信号：

- 每 key RPM 超限返回 429。
- 管理 API 未带 `X-Admin-Key` 时拒绝。
- 关键管理操作写入 `AuditLog`。
- `make test` 与 `make smoke` 能覆盖当前主链路。

## 7. 对后续 Roadmap 的输入

Roadmap 2+ 应优先接收以下输入：

1. **GA 红线补齐**：fallback/retry/cooldown、Guardrail 强制执行、欠费冻结、账户级限流、SLA 可测量、基础可观测。
2. **架构骨缝落库**：对照 [`../../03-GA范围与优先级建议.md`](../../03-GA范围与优先级建议.md) §7 补齐 GuardrailPolicy、ProviderCredential、Bill/Invoice、Organization、InferenceService、SlaRecord/Voucher 等表或枚举扩展位。
3. **生产硬化**：Postgres HA、KMS/Secret 管理、TLS/Ingress、HPA、PDB、压测、备份和 DR runbook。
4. **产品可见能力**：控制台、Model Gallery、用量趋势、钱包充值、报表导出、Playground。
5. **异步与分析底座**：Kafka/Redis Stream、ClickHouse、worker、定时对账和监控聚合。

## 8. 成功标准

Roadmap 1 完成的判断标准：

- 工程上：三服务纵切能够部署、调用、计量、计价、扣款和查询。
- 测试上：单元与集成测试覆盖计费内核、幂等、失败不计费、pending 恢复和密钥生命周期；集群 smoke 覆盖鉴权、签发、计费、多租户隔离和限流。
- 文档上：后续 Roadmap 能够基于本文和 [`ACCEPTANCE.md`](./ACCEPTANCE.md) 明确哪些是已交付基线、哪些是 GA 缺口、哪些是 Fast-follow 能力。

## 9. 关键风险

- Roadmap 1 不是完整生产 GA，不应承接真实客户流量或签署 SLA 承诺。
- 当前 `smoke-test.sh` 覆盖 5 段主链路；归档报告中的 8 项集群实测可作历史证据，但需要与当前脚本分开表述。
- 计费链路已具备核心正确性，但欠费冻结、充值、退款、出账和 T+1 对账仍未完成。
- 安全与合规仅有基础密钥、审计和管理鉴权；Guardrails、隐私策略、KMS、TLS、SLA 测量仍是后续 Roadmap 的硬缺口。
