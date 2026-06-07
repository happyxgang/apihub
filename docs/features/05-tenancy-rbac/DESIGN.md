# 多租户实体、用户与 RBAC - 设计文档

> 迁移来源：历史 `docs/02-架构设计文档.md` 与 `docs/reference/litellm-integration.md`。本文是本功能域工程详设、组件关系和技术实现路径的权威维护点；当前拓扑摘要由 `docs/02-架构设计文档.md` 承接。

## 设计原则

- 短期继续把 tenant/auth/key 合并在 control-plane 内部模块。
- RBAC 在管理 API 入口统一校验，推理 API 仍使用虚拟 key。
- 所有跨账户查询必须以 account_id/org_id/team_id 作为强过滤条件。

## 架构与组件

- `control-plane` 管理 account、org、team、project、user、membership 与 role binding，是租户边界事实源。
- `gateway` 只消费鉴权解析后的 account/team/project，不在热路径做复杂 RBAC 判断。
- Postgres 保存租户层级、成员关系和角色绑定；审计日志记录管理操作主体与目标租户。
- `billing`、usage analytics、console 查询都必须显式带 account_id 等租户边界字段。

## 技术实现路径

1. 补齐组织/团队/项目/用户与 membership 表，先覆盖 account/team 最小闭环。
2. 实现 RBAC policy 判断库，并在 `control-plane` 管理 API 上强制执行。
3. 把 key 签发、目录管理、定价管理、账单查看等操作绑定到角色权限。
4. 补跨租户读写隔离、角色降权、成员移除后访问失效和审计测试。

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
