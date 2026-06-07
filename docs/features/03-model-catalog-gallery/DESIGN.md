# 模型目录与 Model Gallery - 设计文档

> 迁移来源：历史 `docs/02-架构设计文档.md` 与 `docs/reference/litellm-integration.md`。本文是本功能域工程详设、组件关系和技术实现路径的权威维护点；当前拓扑摘要由 `docs/02-架构设计文档.md` 承接。

## 设计原则

- catalog 先归入 control-plane，成为模型/provider 元数据模块。
- 价格数据引用 `pricing_plans`，避免模型目录和计费单价分叉。
- 未来产品化后可抽出 catalog-svc。

## 架构与组件

- `control-plane` 是模型、provider、能力标签、上下文窗口、定价版本和上下架状态的权威。
- `gateway` 只消费可路由模型快照，不承担目录编辑逻辑。
- `billing` 复用 catalog 中的 model family、variant、region 与 pricing_version 做计价匹配。
- 未来控制台和 Model Gallery 通过 `control-plane` 读模型目录，并与 `08-pricing-cost` 共享定价视图。

## 技术实现路径

1. 把 seed 中的模型/定价数据拆成 catalog 元数据与 pricing plan 两类事实。
2. 新增模型目录查询 API，支持 provider、能力标签、上下文窗口和可用状态筛选。
3. 让 gateway `model_list` 由 catalog/deployment 快照生成，保留静态配置回退。
4. 补目录与定价版本一致性测试，避免上架模型缺少价格或路由配置。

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
