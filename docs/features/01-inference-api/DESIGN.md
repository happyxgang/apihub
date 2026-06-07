# 统一推理 API 与协议兼容 - 设计文档

> 迁移来源：历史 `docs/02-架构设计文档.md` 与 `docs/reference/litellm-integration.md`。本文是本功能域工程详设、组件关系和技术实现路径的权威维护点；当前拓扑摘要由 `docs/02-架构设计文档.md` 承接。

## 设计原则

- gateway 继续以 LiteLLM Proxy 作为协议入口，保持热路径轻量。
- OpenAI 协议优先复用 LiteLLM 原生能力；Anthropic 协议在 gateway 层做请求/响应/错误码适配。
- 计量字段从 LiteLLM `standard_logging_object.metadata.usage_object` 中提取，不能信任单一 flat token 字段。
- 错误响应遵循设计基线 §9.3：`authentication_error`、`model_not_available`、`rate_limit_exceeded` 等。

## 架构与组件

- `gateway` 以 LiteLLM Proxy 承接 `/v1/chat/completions`、流式响应和 OpenAI 兼容参数，Anthropic `/v1/messages` 在同一数据面做协议适配。
- `gateway` 的 `MeteringLogger` 从 `standard_logging_object.metadata.usage_object` 提取 input/output/cached/reasoning 分项，并把 request、model、attempt 上下文交给 `billing`。
- `control-plane` 只提供密钥、模型目录和协议开关配置；热路径不得为协议转换同步查询控制面。
- `billing` 以 UsageEvent 为事实源，不从客户端响应反推计费字段。

## 技术实现路径

1. 固化 OpenAI 兼容面：补齐 chat、stream、function calling、错误码和 `stream_options.include_usage` 的 golden tests。
2. 实现 Anthropic adapter PoC：请求转换、SSE 事件映射、错误码归一化和 usage 分项回填。
3. 把 reasoning/cache usage 字段纳入协议级回归，确保透传、计量和计价字段一致。
4. 补跨协议端到端测试：同一虚拟密钥、同一租户归属、同一计量链路分别覆盖 OpenAI 与 Anthropic。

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
