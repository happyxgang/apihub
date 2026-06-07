# 后付费账单、发票与对账 - 设计文档

> 迁移来源：历史 `docs/02-架构设计文档.md` 与 `docs/reference/litellm-integration.md`。本文是本功能域工程详设、组件关系和技术实现路径的权威维护点；当前拓扑摘要由 `docs/02-架构设计文档.md` 承接。

## 设计原则

- 实时扣费和月度出账共享 UsageEvent canonical schema。
- Bill/Invoice 是汇总快照，不能替代 usage event 明细。
- reconcile 作业短期可在 billing 端点触发，规模化后放入 worker/CronJob。

## 架构与组件

- `billing` 负责账单周期、invoice、line item、reconciliation 和 wallet/usage 三方核对。
- Postgres 保存账单和对账结果，S3 兼容对象存储未来保存 PDF/CSV 导出。
- `worker` 未来执行 T+1 对账、月度出账、发票生成和异常告警。
- `control-plane` 提供账单查询、下载、状态流转和管理审计接口。

## 技术实现路径

1. 把 `/v1/reconcile` 从手动端点沉淀为可调度 job，保留按 account/period 重跑能力。
2. 新增 invoice/bill line 数据模型，先生成 draft，再支持 final/paid/cancelled 状态。
3. 接入 UsageEvent、WalletTransaction 和 LiteLLM cost 的三方差异明细。
4. 补账期切分、舍入尘、重跑幂等、异常恢复和导出文件校验测试。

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
