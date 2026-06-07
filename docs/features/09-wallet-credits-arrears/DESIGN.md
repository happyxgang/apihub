# 预付费钱包、Credits 与欠费冻结 - 设计文档

> 迁移来源：历史 `docs/02-架构设计文档.md` 与 `docs/reference/litellm-integration.md`。本文是本功能域工程详设、组件关系和技术实现路径的权威维护点；当前拓扑摘要由 `docs/02-架构设计文档.md` 承接。

## 设计原则

- billing 负责钱包账本和幂等扣款。
- gateway 在鉴权后调用或缓存账户计费状态，做欠费快速拦截。
- 充值/退款接支付系统，异步回调必须幂等。
- 宽限期和通知属于未来 worker。

## 架构与组件

- `billing` 维护 wallet、ledger 和 WalletTransaction，钱包扣减必须与 UsageEvent charge 在同一事务边界内完成。
- `control-plane` 暴露充值、credits、自动 top-up、欠费状态和冻结策略的管理接口。
- `gateway` 在可缓存的账户状态基础上执行欠费 fail-closed，避免余额为负后继续放量。
- `worker` 未来处理余额告警、宽限期提醒、过期 credits 和自动恢复。

## 技术实现路径

1. 在现有钱包扣减基础上补充值/退款/credits 账本类型与幂等键。
2. 定义欠费状态机：正常、低余额、冻结、宽限期、恢复，并明确 gateway 缓存策略。
3. 接入通知任务和控制台展示，先用 CronJob/worker 模块承载异步逻辑。
4. 补并发扣减、重复事件、余额不足、充值恢复和跨租户钱包隔离测试。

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
