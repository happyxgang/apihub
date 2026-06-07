# API Key、Management Key 与访问范围 - 设计文档

> 迁移来源：历史 `docs/02-架构设计文档.md` 与 `docs/reference/litellm-integration.md`。本文是本功能域工程详设、组件关系和技术实现路径的权威维护点；当前拓扑摘要由 `docs/02-架构设计文档.md` 承接。

## 设计原则

- control-plane 作为 key 的权威存储与校验服务。
- gateway 通过 `custom_auth` 调 `/v1/auth/verify`，并缓存短 TTL 降低热路径延迟。
- 访问范围在 verify 响应中返回，由 gateway 在转发前执行。
- Management Key 使用独立表和权限模型，避免与推理 key 混用。

## 架构与组件

- `gateway` 的 `custom_auth` 是推理 API 的执行点，负责校验虚拟密钥、解析 account/team/project 和 accessible range。
- `control-plane` 管理 API Key、Management Key、轮换、吊销、掩码展示、审计和校验端点。
- Redis 缓存短 TTL 鉴权结果和吊销版本，降低热路径控制面依赖。
- `billing` 只信任 gateway 透传的已校验归属字段，把 key/account/team 写入 UsageEvent。

## 技术实现路径

1. 完善 key 数据模型：类型、范围、状态、过期时间、掩码、hash 与归属层级。
2. 补 Management Key 与推理 Key 分离的控制面 API 和鉴权依赖。
3. 实现吊销/轮换后的缓存失效策略，短期可用低 TTL，后续接 Redis pub/sub。
4. 补越权访问、吊销后调用、跨租户计费归属和审计日志测试。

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
