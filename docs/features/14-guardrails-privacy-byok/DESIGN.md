# Guardrails、隐私路由与 BYOK - 设计文档

> 迁移来源：历史 `docs/02-架构设计文档.md` 与 `docs/reference/litellm-integration.md`。本文是本功能域工程详设、组件关系和技术实现路径的权威维护点；当前拓扑摘要由 `docs/02-架构设计文档.md` 承接。

## 设计原则

- Guardrails 执行点在 gateway，策略配置在 control-plane。
- Provider/Deployment 元数据需要标注数据保留、region、BYOK 支持。
- BYOK 凭证加密存储，解密仅在 gateway/provider adapter 热路径发生。

## 架构与组件

- `gateway` 是 Guardrail、隐私路由和 BYOK 执行点，必须在上游调用前完成策略判断。
- `control-plane` 管理 GuardrailPolicy、data_policy、BYOK provider credential、KMS/Vault 引用和审计。
- LiteLLM CustomGuardrail、provider routing 和 encrypted key 管理是主要集成面。
- `billing` 仍按实际命中的 provider/model/service 计费，隐私策略不能绕过计量。

## 技术实现路径

1. 先实现策略数据模型和 dry-run 审计，不直接阻断流量。
2. 接入 LiteLLM CustomGuardrail PoC，覆盖 PII/内容安全/敏感模型策略。
3. 实现 BYOK 凭证保存、轮换和调用时 provider credential 选择，密钥只存 KMS/Vault 引用。
4. 补策略命中、阻断、隐私路由、BYOK 失败回退和审计测试。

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
