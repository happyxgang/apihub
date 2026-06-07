# 功能域文档索引

> 本目录是功能级需求、设计与实现状态的权威维护点。原先较大的 PRD 与架构文档已经反转为总纲和索引；功能域内每个目录包含 `PRD.md`、`DESIGN.md`、`STATUS.md` 三份文档。

## 使用方式

- 讨论产品范围时优先看对应目录的 `PRD.md`。
- 讨论工程落地时优先看 `DESIGN.md`，其中 `架构与组件` 说明目标组件关系，`技术实现路径` 说明分阶段落地顺序。
- 判断当前代码是否已实现时看 `STATUS.md`；状态文档只记录证据和缺口，不重复维护大段方案。
- `docs/00-设计基线-Design-Spine.md` 仍作为全局术语、数字和命名基线；当前服务拓扑摘要以 `docs/02-架构设计文档.md` 为准，功能域落地路径以本目录 `DESIGN.md` 为准。
- `docs/01-产品需求文档-PRD.md` 与 `docs/02-架构设计文档.md` 只保留总纲和反向索引，不作为功能细节权威。
- LiteLLM 扩展点、字段签名和 PoC 风险等跨功能核验底稿放在 `docs/reference/litellm-integration.md`，功能域文档只引用与本域相关的结论。

## 功能域列表

| 目录 | 功能域 | 对应基线 | 当前状态 |
|---|---|---|---|
| [`01-inference-api`](./01-inference-api/PRD.md) | 统一推理 API 与协议兼容 | #1, #3, #4, #5，以及 Anthropic 协议扩展项 | 部分实现 |
| [`02-routing-provider`](./02-routing-provider/PRD.md) | 模型路由、Provider 偏好与故障转移 | #7, #8, #9, #10, #11 | 未实现（仅有单上游透传） |
| [`03-model-catalog-gallery`](./03-model-catalog-gallery/PRD.md) | 模型目录与 Model Gallery | #6 | 未实现（只有定价 seed） |
| [`04-keys-auth-access`](./04-keys-auth-access/PRD.md) | API Key、Management Key 与访问范围 | #12, #13 | 部分实现 |
| [`05-tenancy-rbac`](./05-tenancy-rbac/PRD.md) | 多租户实体、用户与 RBAC | #40, #41 | 部分实现 |
| [`06-quota-rate-limit`](./06-quota-rate-limit/PRD.md) | 配额、RPM/TPM/并发限流与策略中心 | #28, #29, #30 | 部分实现 |
| [`07-metering-usage-events`](./07-metering-usage-events/PRD.md) | 计量事件、幂等与用量摄取 | #17, #18, #20, #43 的计量部分 | 部分实现（核心闭环已实现，Kafka 未实现） |
| [`08-pricing-cost`](./08-pricing-cost/PRD.md) | 定价、成本计算与价格版本 | #18, #19, #20, #21, #22 | 大部分实现 |
| [`09-wallet-credits-arrears`](./09-wallet-credits-arrears/PRD.md) | 预付费钱包、Credits 与欠费冻结 | #23, #25, #26, #27 | 部分实现 |
| [`10-billing-invoice-reconciliation`](./10-billing-invoice-reconciliation/PRD.md) | 后付费账单、发票与对账 | #24, #43 | 部分实现（只有对账雏形） |
| [`11-online-inference-services`](./11-online-inference-services/PRD.md) | Online Inference、Custom Service 与 TPM Reservation | #14, #15, #16 | 未实现 |
| [`12-usage-analytics`](./12-usage-analytics/PRD.md) | 用量统计、趋势与 OLAP | #31, #32 | 部分实现 |
| [`13-monitoring-observability`](./13-monitoring-observability/PRD.md) | 模型监控与可观测性 | #33, #34 | 未实现（仅有基础日志） |
| [`14-guardrails-privacy-byok`](./14-guardrails-privacy-byok/PRD.md) | Guardrails、隐私路由与 BYOK | #36, #37, #38，以及 BYOK 扩展项 | 未实现 |
| [`15-sla-notification-audit`](./15-sla-notification-audit/PRD.md) | SLA、通知与审计 | #27, #42, #48 | 部分实现（审计雏形） |
| [`16-console-self-serve`](./16-console-self-serve/PRD.md) | 控制台、自助体验与 Console BFF | #44，关联 Model Gallery、Experience Center、API Key、Usage、Billing | 未实现 |
| [`17-migration-deployment-resilience`](./17-migration-deployment-resilience/PRD.md) | 迁移工具、部署与多区域容灾 | #45, #46，关联技术选型与 SLO | 部分实现（单集群部署已实现） |
| [`18-caching`](./18-caching/PRD.md) | Caching 与缓存计费 | #35，关联 #18 cached input 独立计价 | 部分实现（仅计价字段支持，未启用响应缓存） |

## 与合并后 GA 拓扑的关系

当前代码不是 17 个微服务实现，而是 `gateway`、`control-plane`、`billing` 三个核心服务加 Redis/Postgres。功能域文档里的服务边界按“当前合并服务 + 未来抽取条件”描述，避免回到过早微服务化；三服务拓扑摘要见 `docs/02-架构设计文档.md`，具体服务归属和后续拆分条件见各功能域 `DESIGN.md`。

## DESIGN.md 维护规则

- `设计原则` 写该功能域不可破坏的约束。
- `架构与组件` 写目标状态下组件职责、数据流、关键存储和跨功能依赖。
- `技术实现路径` 写最小可落地顺序，优先按 schema/API、gateway hook、业务模块、异步任务、测试验证推进。
- `服务归属` 和 `后续拆分条件` 只保留当前拓扑下的归属与未来抽取触发条件，不重复早期 17 服务清单。

## 后续维护规则

- 新增或修改功能时，先更新对应功能域目录，再视需要同步全局基线。
- `STATUS.md` 必须引用实际代码路径或明确说明“未实现”。
- 若一个功能跨多个目录，以主责任目录为准，其他目录只保留引用。
- 若设计依赖外部系统能力，先把可复核事实沉淀到 `docs/reference/`，再在对应功能域 `DESIGN.md` 中引用。
- `01` / `02` 不再承接新的功能级细节；若需要总览，只更新索引或摘要。
