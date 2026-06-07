# 定价、成本计算与价格版本 - 设计文档

> 迁移来源：历史 `docs/02-架构设计文档.md` 与 `docs/reference/litellm-integration.md`。本文是本功能域工程详设、组件关系和技术实现路径的权威维护点；当前拓扑摘要由 `docs/02-架构设计文档.md` 承接。

## 设计原则

- 成本计算是平台权威，不直接信任 LiteLLM response_cost。
- 中间结果保留高精度，钱包流水按 micro-dollar 规则落账。
- 价格计划通过 control-plane 写入，billing 查询 active plan。

## 架构与组件

- `billing` 内的 pricing engine 根据 PricingPlan、model family、variant、region、input/output/cached/reasoning 和 tier 计算权威成本。
- `control-plane` 管理价格版本、上下架、审核和生效时间，不能让 gateway 直接编辑价格。
- `gateway` 只传递 usage 分项与命中模型上下文，不参与价格计算。
- 对账同时保留平台权威成本与 LiteLLM response cost，差异作为 reconciliation 信号。

## 技术实现路径

1. 固化 `compute_cost` 黄金向量，覆盖分项、分档、cached/reasoning 和精度舍入。
2. 补 pricing CRUD、版本生效和回滚能力，所有变更写审计。
3. 将 catalog model、deployment 命中和 pricing plan 匹配关系显式化，避免兜底价格掩盖配置缺失。
4. 补与钱包扣减、账单、对账的端到端金额一致性测试。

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
