# 迁移工具、部署与多区域容灾 - 设计文档

> 迁移来源：历史 `docs/02-架构设计文档.md` 与 `docs/reference/litellm-integration.md`。本文是本功能域工程详设、组件关系和技术实现路径的权威维护点；当前拓扑摘要由 `docs/02-架构设计文档.md` 承接。

## 设计原则

- 当前 Helm chart 是单集群 GA-core 交付形态。
- 多区域前需要明确 Postgres 主从/多活、Kafka/ClickHouse 复制和钱包一致性策略。
- 迁移工具不应直接写生产 DB，应调用公开管理 API。

## 架构与组件

- 部署以 Helm/Kubernetes 为主，当前拓扑为 gateway、control-plane、billing、Redis、Postgres。
- 迁移由唯一 db-migrate Job 负责，服务启动不再各自 create_all，避免竞态。
- 韧性能力覆盖 readiness/liveness、HPA/PDB、滚动更新、NetworkPolicy、备份恢复和多区域演进。
- `03-GA范围与优先级建议` 定义哪些韧性能力必须在 GA 前落地，哪些可 fast-follow。

## 技术实现路径

1. 固化本地/minikube 与生产 values 的差异，生产默认必须 fail-fast 要求密钥和持久化配置。
2. 补迁移版本管理、回滚策略和 seed 开关，确保 demo 数据不会进入生产。
3. 完善 HPA/PDB/readiness/NetworkPolicy/TLS/Ingress 的 chart 配置。
4. 补部署冒烟、迁移幂等、滚动更新不中断和备份恢复演练。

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
