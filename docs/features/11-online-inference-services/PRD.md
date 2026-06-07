# Online Inference、Custom Service 与 TPM Reservation - 产品需求文档

> 迁移来源：`docs/00-设计基线-Design-Spine.md` 与历史 `docs/01-产品需求文档-PRD.md`。本文是本功能域需求、场景和验收口径的权威维护点。

## 范围

- 对应基线：功能矩阵 #14, #15, #16
- 产品层级：L2 企业层
- 目标：支持默认共享服务和企业专属 Custom Service，具备生命周期状态机、专属 endpoint 与预留容量计费。

## 核心需求

- Default 服务使用模型 API 参数名。
- Custom Service 使用 `ep-` + 8 位 hex ID。
- 状态包括 NotEnabled、Creating、Running、Stopped。
- 支持 pay-as-you-go 和 TPM Reservation 两种 billing_mode。

## 实现前后差别

| 场景 | 当前/实现前 | 目标/实现后 |
|---|---|---|
| 企业专属服务 | 实现前：所有账户共享同一上游与模型名。 | 实现后：企业创建 `ep-3f9ab2c1`，绑定专属 provider/deployment、独立 endpoint、独立配额和账单。 |

## 验收口径

- 功能行为与设计基线中对应功能项一致。
- 所有用户可见错误返回遵循统一错误码体系。
- 影响计费、权限、限流或 SLA 的行为必须有自动化测试或可重复 smoke case。
- 如该功能尚未纳入 GA，应在 `STATUS.md` 中明确残缺项和下一步。
