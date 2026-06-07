# 计量事件、幂等与用量摄取 - 设计文档

> 迁移来源：历史 `docs/02-架构设计文档.md` 与 `docs/reference/litellm-integration.md`。本文是本功能域工程详设、组件关系和技术实现路径的权威维护点；当前拓扑摘要由 `docs/02-架构设计文档.md` 承接。

## 设计原则

- MeteringLogger 不阻断推理主链路。
- billing 内先 INSERT UsageEvent，再执行 charge，保证扣款失败也能 reconcile。
- Kafka 是规模目标，不改变 UsageEvent canonical schema。

## 架构与组件

- `gateway` 的 `MeteringLogger` 产出原始 usage 事件，必须携带 request_id、attempt_no、account_id、key_id、model、provider 和 usage 分项。
- `billing` 当前进程内完成 metering ingestion、UsageEvent 幂等落账、计价触发和 charge_status 状态机。
- Postgres 是当前事实源；Kafka 是生产 usage 主干，ClickHouse 是后续分析读侧。
- `08-pricing-cost`、`09-wallet-credits-arrears`、`10-billing-invoice-reconciliation` 都依赖 UsageEvent 的不丢不重。

## 技术实现路径

1. 保持现有 HTTP→billing 摄取闭环，补齐失败请求、重放、pending 重驱动和字段完整性测试。
2. 引入 Kafka topic 设计但不急于拆服务：先定义 envelope、partition key、重试和 DLQ 策略。
3. 把 UsageEvent schema 与 ClickHouse 明细表对齐，确保后续 OLAP 可回填。
4. 在满足吞吐或背压触发条件后，再把 metering ingestion 抽为 Kafka consumer。

## 服务归属

- `gateway`：执行推理热路径、鉴权/限流执行点、LiteLLM 回调、路由与协议适配。
- `control-plane`：管理身份、密钥、租户、目录、配额配置、审计与控制台后台数据。
- `billing`：处理 usage event、计价、钱包、用量统计、对账和后续财务能力。
- `worker`（未来）：承载通知、SLA、周期对账、账单出账等异步任务。

## 数据与接口约束

- 热路径不得引入不必要的跨服务同步调用；必须调用时需要短 TTL 缓存或明确 fail-open/fail-closed 策略。
- 财务相关写入必须以 UsageEvent / WalletTransaction / Invoice 等持久化记录为事实来源。
- 跨账户数据访问必须显式带租户边界字段，如 `account_id`、`team_id`、`project_id`。
- 新增 API 默认使用 `/api/v1` 管理前缀；推理协议维持 `/v1` 兼容。

## 后续拆分条件

- 当该功能域出现独立伸缩、独立团队或独立故障隔离需求时，再从当前合并服务中抽出独立服务。
- 抽出前必须保持数据模型和 API 契约稳定，避免把当前单体模块边界暴露为早期微服务耦合。
