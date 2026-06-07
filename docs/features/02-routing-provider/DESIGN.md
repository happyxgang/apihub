# 模型路由、Provider 偏好与故障转移 - 设计文档

> 迁移来源：历史 `docs/02-架构设计文档.md` 与 `docs/reference/litellm-integration.md`。本文是本功能域工程详设、组件关系和技术实现路径的权威维护点；当前拓扑摘要由 `docs/02-架构设计文档.md` 承接。

## 设计原则

- 短期在 gateway 的 LiteLLM `model_list` 中配置多个 deployment 与 fallback。
- control-plane 负责维护 provider/deployment 元数据，gateway 定期或事件驱动热加载。
- routing 决策必须把命中 deployment、provider、attempt_no 写入计量上下文。
- Auto Router 初期采用规则策略，后续可引入质量评分和 prompt 分类。

## 架构与组件

- `gateway` 通过 LiteLLM Router 管理多个 deployment、fallback、retry、cooldown 与 provider 偏好，路由决策必须留在低延迟数据面。
- `control-plane` 维护 provider、deployment、routing policy、model alias 与热加载版本，向 gateway 下发只读配置快照。
- Redis 可承载短 TTL 健康状态、cooldown 和策略版本缓存；Postgres 保存权威元数据。
- `billing` 记录实际命中的 provider、deployment、attempt_no 和 fallback 链路，支持成本归因与对账。

## 技术实现路径

1. 先把现有单上游配置扩展为多 deployment `model_list`，验证 LiteLLM fallback 和 cooldown 行为。
2. 在 `control-plane` 增加 provider/deployment/routing policy CRUD 与配置版本号。
3. 实现 gateway 热加载或短周期拉取，失败时继续使用上一版有效配置。
4. 把命中 provider、deployment、attempt_no 写入 usage metadata，并补故障转移与成本归因测试。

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
