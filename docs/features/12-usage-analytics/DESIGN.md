# 用量统计、趋势与 OLAP - 设计文档

> 迁移来源：历史 `docs/02-架构设计文档.md` 与 `docs/reference/litellm-integration.md`。本文是本功能域工程详设、组件关系和技术实现路径的权威维护点；当前拓扑摘要由 `docs/02-架构设计文档.md` 承接。

## 设计原则

- 短期 billing 提供 Postgres 聚合接口。
- 规模化后 UsageEvent 通过 Kafka 入 ClickHouse，usage-stats 作为读侧。
- 聚合结果必须与财务 UsageEvent 对账口径一致。

## 架构与组件

- 当前 `billing` 可从 Postgres 聚合 UsageEvent 提供最小用量查询。
- 生产读侧应通过 Kafka/ETL 写入 ClickHouse，按 account/model/key/service/time bucket 建物化视图。
- `control-plane` 或未来 usage API 层提供查询权限校验和报表参数约束。
- `console-bff` 只聚合展示，不直接访问财务事实表。

## 技术实现路径

1. 保留 Postgres 聚合 API 作为 GA 最小实现，并限制查询范围避免拖慢 OLTP。
2. 定义 ClickHouse 明细表、分钟/小时/日聚合表和回填任务。
3. 实现按租户、模型、key、服务维度的查询 API 与导出任务。
4. 补数据延迟、跨租户隔离、聚合一致性和大时间窗分页测试。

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
