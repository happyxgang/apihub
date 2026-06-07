# 产品需求文档 (PRD)：LLM Hub 总纲

> 维护说明：本文已从“功能级需求权威大文档”收敛为产品总纲与功能域索引。功能域级需求、场景、验收口径和后续补充以 `docs/features/*/PRD.md` 为准；当前服务拓扑摘要以 `docs/02-架构设计文档.md` 为准；全局术语、命名、规模目标、计量口径和指标定义以 `docs/00-设计基线-Design-Spine.md` 为准。

---

## 1. 文档定位

本文面向产品、研发、测试、运营、商务与合规团队，保留 LLM Hub 的产品背景、价值主张、阶段路线图和功能域入口，不再维护大段功能级 PRD。

权威维护规则：

- 全局事实：`docs/00-设计基线-Design-Spine.md`。
- 功能需求：对应 `docs/features/*/PRD.md`。
- 工程设计：对应 `docs/features/*/DESIGN.md`。
- 实现状态：对应 `docs/features/*/STATUS.md`。
- 当前服务拓扑摘要：`docs/02-架构设计文档.md`。
- GA 范围裁剪与延后项：`docs/03-GA范围与优先级建议.md`。

若本文与功能域文档出现冲突，以 `00` 的全局事实和对应功能域文档为准；本文只同步必要的总纲摘要和链接。

## 2. 产品一句话

一个以 **LiteLLM 为路由内核**、**OpenAI 协议兼容**的商用 LLM Hub：统一聚合多家大模型 provider，提供智能路由与故障转移、按 token 精确计费与对账、细粒度多租户密钥与配额、以及生产级监控与用量统计。

能力对标 **OpenRouter** 的统一网关、路由与 credits 体验；商用形态对标 **腾讯云 TokenHub** 的计费、SLA、合规、控制台和状态机；工程内核复用 **LiteLLM** 的 proxy、router、virtual keys、budget、spend tracking、callbacks 与 observability 扩展点。

## 3. 产品目标与边界

### 3.1 核心目标

- 开发者通过 OpenAI 兼容接口接入，优先做到“改 `base_url` 即可用”。
- 平台以 LiteLLM 为路由内核，补齐商用业务层：租户、Key、定价、钱包、对账、审计、SLA 与控制台。
- 计量计费以平台 UsageEvent、PricingPlan、WalletTransaction 为权威事实源，LiteLLM 成本与 SpendLogs 只作交叉校验。
- 当前 GA 实现坚持 `gateway / control-plane / billing + Redis + Postgres` 的合并拓扑，避免回到 17 服务的过早微服务化。

### 3.2 分期口径

- **MVP**：开发者自助闭环，覆盖推理入口、密钥、基础定价、usage event、预付费钱包、基础用量查询。
- **GA**：商用上线闭环，覆盖核心推理、精确计费、对账、钱包欠费、基础统计/监控、审计、安全、SLA 可测量与必要架构骨缝。
- **Fast-follow**：体验中心、模型对比、高级路由、监控面板、SMS、auto-topup、报表订阅、隐私路由自助、SLA 自动补偿、Custom 实例、后付费出账。
- **V1.x / V2**：多组织、SSO/SCIM、多区域多活、折扣引擎、阶梯量、迁移工具、Auto Router。

详细裁剪、延后条件和骨缝清单见 `docs/03-GA范围与优先级建议.md`。

## 4. 功能域索引

下表是功能需求的权威入口。本文不再重复维护每个功能的 API 契约、详细验收条件或界面字段。

| 功能域目录 | 功能域 | 对应基线 | 当前服务归属 | 当前状态 |
|---|---|---|---|---|
| [`01-inference-api`](./features/01-inference-api/PRD.md) | 统一推理 API 与协议兼容 | #1, #3, #4, #5，以及 Anthropic 协议扩展项 | gateway | 部分实现 |
| [`02-routing-provider`](./features/02-routing-provider/PRD.md) | 模型路由、Provider 偏好与故障转移 | #7, #8, #9, #10, #11 | gateway + control-plane | 未实现（仅有单上游透传） |
| [`03-model-catalog-gallery`](./features/03-model-catalog-gallery/PRD.md) | 模型目录与 Model Gallery | #6 | control-plane | 未实现（只有定价 seed） |
| [`04-keys-auth-access`](./features/04-keys-auth-access/PRD.md) | API Key、Management Key 与访问范围 | #12, #13 | control-plane + gateway 缓存校验 | 部分实现 |
| [`05-tenancy-rbac`](./features/05-tenancy-rbac/PRD.md) | 多租户实体、用户与 RBAC | #40, #41 | control-plane | 部分实现 |
| [`06-quota-rate-limit`](./features/06-quota-rate-limit/PRD.md) | 配额、RPM/TPM/并发限流与策略中心 | #28, #29, #30 | gateway + Redis，配置在 control-plane | 部分实现 |
| [`07-metering-usage-events`](./features/07-metering-usage-events/PRD.md) | 计量事件、幂等与用量摄取 | #17, #18, #20, #43 的计量部分 | gateway callback + billing | 部分实现（核心闭环已实现，Kafka 未实现） |
| [`08-pricing-cost`](./features/08-pricing-cost/PRD.md) | 定价、成本计算与价格版本 | #18, #19, #20, #21, #22 | billing + control-plane 定价配置 | 大部分实现 |
| [`09-wallet-credits-arrears`](./features/09-wallet-credits-arrears/PRD.md) | 预付费钱包、Credits 与欠费冻结 | #23, #25, #26, #27 | billing | 部分实现 |
| [`10-billing-invoice-reconciliation`](./features/10-billing-invoice-reconciliation/PRD.md) | 后付费账单、发票与对账 | #24, #43 | billing / worker（未来） | 部分实现（只有对账雏形） |
| [`11-online-inference-services`](./features/11-online-inference-services/PRD.md) | Online Inference、Custom Service 与 TPM Reservation | #14, #15, #16 | control-plane + gateway，专属实例未来独立 | 未实现 |
| [`12-usage-analytics`](./features/12-usage-analytics/PRD.md) | 用量统计、趋势与 OLAP | #31, #32 | billing 读侧，OLAP 未来抽取 | 部分实现 |
| [`13-monitoring-observability`](./features/13-monitoring-observability/PRD.md) | 模型监控与可观测性 | #33, #34 | 各服务指标 + gateway 埋点 | 未实现（仅有基础日志） |
| [`14-guardrails-privacy-byok`](./features/14-guardrails-privacy-byok/PRD.md) | Guardrails、隐私路由与 BYOK | #36, #37, #38，以及 BYOK 扩展项 | gateway 执行 + control-plane 配置 | 未实现 |
| [`15-sla-notification-audit`](./features/15-sla-notification-audit/PRD.md) | SLA、通知与审计 | #27, #42, #48 | control-plane 审计 + worker（未来） | 部分实现（审计雏形） |
| [`16-console-self-serve`](./features/16-console-self-serve/PRD.md) | 控制台、自助体验与 Console BFF | #44，关联 Model Gallery、Experience Center、API Key、Usage、Billing | control-plane / console-bff（未来） | 未实现 |
| [`17-migration-deployment-resilience`](./features/17-migration-deployment-resilience/PRD.md) | 迁移工具、部署与多区域容灾 | #45, #46，关联技术选型与 SLO | 部署层 + 三服务拓扑 | 部分实现（单集群部署已实现） |
| [`18-caching`](./features/18-caching/PRD.md) | Caching 与缓存计费 | #35，关联 #18 cached input 独立计价 | gateway + billing | 部分实现（仅计价字段支持，未启用响应缓存） |

## 5. 历史章节迁移矩阵

原大 PRD 的功能级章节已经迁移到功能域文档，后续修改应落在目标功能域。

| 原 PRD 章节 | 当前权威入口 | 说明 |
|---|---|---|
| §8 | `01-inference-api` | OpenAI / Anthropic 协议兼容、流式与工具调用 |
| §9 | `02-routing-provider` | 路由策略、provider 偏好、fallback/retry/cooldown |
| §10、§12 | `03-model-catalog-gallery` | 模型目录、provider 元数据、模型卡片、筛选与对比 |
| §11 | `11-online-inference-services` | Online Inference、Custom Service、TPM Reservation |
| §13、§21 | `16-console-self-serve` | Playground、控制台 Dashboard、自助体验 |
| §14 | `13-monitoring-observability` | 模型监控、TTFT/TPOT、告警订阅 |
| §15 | `07/08/09/10` | 计量事件、定价成本、钱包欠费、账单对账 |
| §16 | `12-usage-analytics` | 用量统计、趋势、TopN、导出与报表 |
| §17 | `06-quota-rate-limit` | RPM/TPM/并发限流、预算告警、策略中心 |
| §18 | `05-tenancy-rbac` | 账户/组织/团队/项目、用户生命周期、RBAC |
| §19 | `04-keys-auth-access` | API Key、Management Key、Accessible Range、密钥生命周期 |
| §20 | `15 + 14` | 审计日志、合规留痕、隐私与内容安全 |
| §22-§26 | `00 / 02 / 03 / features` | 非功能、指标、计费验收、路线图、风险依赖 |

## 6. 需求维护规则

1. 新增或修改功能需求时，先更新对应 `docs/features/*/PRD.md`。
2. 需求变化影响工程落地时，同步更新同域 `DESIGN.md`；影响实现状态时，同步更新 `STATUS.md`。
3. 跨功能域的术语、命名、规模目标、计量口径、指标定义变更，先更新 `00`，再回写相关功能域。
4. GA 范围、延后项和版本切线变更，优先更新 `03`，再在相关功能域中调整状态和验收口径。
5. 本文只保留产品总纲、功能域索引和迁移矩阵，不再增加新的功能级章节。

## 7. 调研与外部来源

- 腾讯云 TokenHub 公开文档：计费、SLA、欠费、用量统计、监控指标、服务状态机等商用形态参考。
- OpenRouter 产品文档：统一 API、provider/model routing、credits、provisioning keys、数据策略与限流参考。
- LiteLLM 官方文档：OpenAI 兼容 proxy、Router、cost tracking、virtual keys、callbacks、Prometheus/OTEL、生产部署约束。核验底稿见 `docs/reference/litellm-integration.md`。
