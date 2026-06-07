# SLA、通知与审计 - 设计文档

> 迁移来源：历史 `docs/02-架构设计文档.md` 与 `docs/reference/litellm-integration.md`。本文是本功能域工程详设、组件关系和技术实现路径的权威维护点；当前拓扑摘要由 `docs/02-架构设计文档.md` 承接。

## 设计原则

- 通知和 SLA 计算属于未来 worker/CronJob。
- 审计基础表归 control-plane，所有管理 API 必须写 audit。
- SLA 依赖监控指标和请求日志，不应从账单表倒推。

## 架构与组件

- `control-plane` 保存审计日志、通知订阅、SLA 配置和补偿策略。
- `gateway` 与 `billing` 产出可用性、错误、计费和管理事件，供 SLA 与审计消费。
- `worker` 未来按 5 分钟桶计算可用性、生成补偿凭证并发送通知。
- `billing` 承接补偿券、credits 或账单抵扣，保证财务动作可追溯。

## 技术实现路径

1. 先把管理操作审计补齐到关键端点：key、pricing、quota、tenant、billing。
2. 定义 SLA 事件和 5 分钟桶聚合模型，短期用 CronJob 计算。
3. 接入通知通道抽象，先支持站内/邮件占位和可重试状态。
4. 补审计不可篡改字段、SLA 桶边界、补偿幂等和通知重试测试。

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
