# 配额、RPM/TPM/并发限流与策略中心 - 设计文档

> 迁移来源：历史 `docs/02-架构设计文档.md` 与 `docs/reference/litellm-integration.md`。本文是本功能域工程详设、组件关系和技术实现路径的权威维护点；当前拓扑摘要由 `docs/02-架构设计文档.md` 承接。

## 设计原则

- gateway 执行热路径限流，Redis 存令牌桶/滑窗计数。
- control-plane 管理 quota policy，并向 gateway 下发或由 gateway 缓存拉取。
- TPM 需要在请求前估算 input tokens，请求后按实际 usage 修正。
- 并发限流使用 acquire/release 语义，流式请求直到结束才释放。

## 架构与组件

- `gateway` 是限流执行点，使用 Redis 维护每 key/account/model 的 RPM/TPM/并发计数。
- `control-plane` 管理 quota policy、预算、适用范围和优先级，向 gateway 提供可缓存配置。
- `billing` 和 `07-metering-usage-events` 提供实际 token/spend，用于预算回填和用量阈值判断。
- 未来 `quota-svc` 只有在跨网关全局协调超过 Redis 能力时才抽出。

## 技术实现路径

1. 在现有 RPM 基础上增加 TPM 与并发维度的数据结构，明确预占、回填和失败释放口径。
2. 为 `control-plane` 增加 quota policy CRUD，并让 gateway 按短 TTL 缓存策略。
3. 接入 usage event 回填，支持按实际 token 修正预估值和预算消耗。
4. 补边界测试：分钟切换、流式请求、失败释放、多 key 绕过账户级限额。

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
