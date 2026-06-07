# 模型监控与可观测性 - 设计文档

> 迁移来源：历史 `docs/02-架构设计文档.md` 与 `docs/reference/litellm-integration.md`。本文是本功能域工程详设、组件关系和技术实现路径的权威维护点；当前拓扑摘要由 `docs/02-架构设计文档.md` 承接。

## 设计原则

- gateway 对流式响应埋点 TTFT/TPOT。
- 技术指标进 Prometheus/VictoriaMetrics，业务时序可进 ClickHouse。
- 所有请求使用 `x-litellm-call-id` 串联日志、usage event 和 trace。

## 架构与组件

- `gateway` 采集 TTFT、TPOT、RPM、TPM、upstream latency、error code 和 model/provider 维度指标。
- 所有服务导出 Prometheus 指标并接入 OTEL trace，日志带 request_id/event_id/account_id。
- `control-plane` 管理告警配置和可观测性权限，Grafana/Datadog/Langfuse 作为展示或集成面。
- 监控指标与 `12-usage-analytics` 分离：前者看实时健康，后者看财务和用量趋势。

## 技术实现路径

1. 先在 gateway 对接 LiteLLM callback 与上游 `latency_checkpoint`，产出 TTFT/TPOT 指标。
2. 为 control-plane 和 billing 增加基础 RED 指标、DB 事务失败和队列积压指标。
3. 建立 Prometheus scrape、Grafana dashboard 和最小告警规则。
4. 补指标命名、标签基数、采样和端到端 trace 关联验证。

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
