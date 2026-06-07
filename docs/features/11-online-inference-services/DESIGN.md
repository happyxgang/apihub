# Online Inference、Custom Service 与 TPM Reservation - 设计文档

> 迁移来源：历史 `docs/02-架构设计文档.md` 与 `docs/reference/litellm-integration.md`。本文是本功能域工程详设、组件关系和技术实现路径的权威维护点；当前拓扑摘要由 `docs/02-架构设计文档.md` 承接。

## 设计原则

- InferenceService 元数据归 control-plane，运行态路由在 gateway。
- 状态机变更写 audit log，并与钱包欠费状态联动。
- TPM Reservation 由 billing 按服务维度计算预留消耗与超量。

## 架构与组件

- `control-plane` 管理 Default/Custom 推理服务实例、状态机、endpoint、TPM Reservation 和配置变更。
- `gateway` 根据 service_id 或模型别名路由到默认模型、专属 deployment 或自定义 endpoint。
- `billing` 负责服务级计费模式：pay-as-you-go、TPM reservation、专属资源费用和用量归因。
- `worker` 未来处理创建/停止/释放、健康检查、容量续约和宽限期清理。

## 技术实现路径

1. 先定义 InferenceService 表和状态机，不立即实现专属资源调度。
2. 在 gateway 支持 service_id 到 model/deployment 的映射，保持 `/v1` 协议兼容。
3. 为 TPM Reservation 增加最小账本字段，避免后续计费模型返工。
4. 补状态迁移、停服后调用、服务级用量归因和欠费冻结测试。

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
