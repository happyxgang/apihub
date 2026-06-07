# Guardrails、隐私路由与 BYOK - 产品需求文档

> 迁移来源：`docs/00-设计基线-Design-Spine.md` 与历史 `docs/01-产品需求文档-PRD.md`。本文是本功能域需求、场景和验收口径的权威维护点。

## 范围

- 对应基线：功能矩阵 #36, #37, #38，以及 BYOK 扩展项
- 产品层级：L2 企业层 / 安全合规
- 目标：支持内容安全、PII 脱敏、默认不记录 prompt/completion、隐私路由和用户自带 provider key。

## 核心需求

- 默认不保存 prompt/completion，开启日志需按组织授权和 retention 控制。
- Guardrails 可在请求前/响应后执行，支持拦截或脱敏。
- 隐私路由根据 data_collection/zdr 策略只选符合条件的 provider。
- BYOK 允许企业绑定自己的 provider key，并定义平台收费方式。

## 实现前后差别

| 场景 | 当前/实现前 | 目标/实现后 |
|---|---|---|
| PII 请求 | 实现前：prompt 原样透传上游。 | 实现后：身份证号被脱敏，或策略拒绝并返回可解释错误。 |
| ZDR 路由 | 实现前：无法表达 zero data retention。 | 实现后：带 `data_collection=deny` 的请求只路由到 ZDR deployment。 |

## 验收口径

- 功能行为与设计基线中对应功能项一致。
- 所有用户可见错误返回遵循统一错误码体系。
- 影响计费、权限、限流或 SLA 的行为必须有自动化测试或可重复 smoke case。
- 如该功能尚未纳入 GA，应在 `STATUS.md` 中明确残缺项和下一步。
