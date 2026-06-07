# 控制台、自助体验与 Console BFF - 设计文档

> 迁移来源：历史 `docs/02-架构设计文档.md` 与 `docs/reference/litellm-integration.md`。本文是本功能域工程详设、组件关系和技术实现路径的权威维护点；当前拓扑摘要由 `docs/02-架构设计文档.md` 承接。

## 设计原则

- 前端采用 React + TypeScript + Vite。
- Console BFF 在有 UI 后引入，避免前端直接拼多个后端服务。
- 权限由 JWT/RBAC 控制，推理 key 不用于控制台登录。

## 架构与组件

- `console-bff` 是未来表现层聚合，面向 React 控制台隐藏 control-plane、billing 和 analytics 的内部 API 差异。
- `control-plane` 提供身份、key、catalog、quota、pricing、audit 等管理能力。
- `billing` 和 `12-usage-analytics` 提供钱包、账单、用量和对账视图。
- RBAC 必须在后端执行，前端只负责展示授权后的能力。

## 技术实现路径

1. 先定义控制台信息架构和 BFF API contract，不直接铺大前端。
2. 按自助闭环优先级实现 key 签发、模型目录、用量、钱包/账单四个页面接口。
3. 接入 RBAC、审计和错误码规范，确保管理操作可追溯。
4. 补 BFF contract tests、权限矩阵测试和关键自助流程 e2e。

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
