# 多租户实体、用户与 RBAC - 产品需求文档

> 迁移来源：`docs/00-设计基线-Design-Spine.md` 与历史 `docs/01-产品需求文档-PRD.md`。本文是本功能域需求、场景和验收口径的权威维护点。

## 范围

- 对应基线：功能矩阵 #40, #41
- 产品层级：L2 企业层 / 控制面
- 目标：建立 Account → Organization → Team → Project/User 的企业治理模型，并用 RBAC 控制 key、账单、定价和审计权限。

## 核心需求

- Account 是钱包和账单边界。
- Team 是预算与权限子边界；Project 是用量归集维度。
- 控制台用户通过 OIDC/OAuth2 登录，JWT 携带角色。
- 角色包括 platform_admin、org_admin、team_admin、developer、finance、billing_viewer、customer。

## 实现前后差别

| 场景 | 当前/实现前 | 目标/实现后 |
|---|---|---|
| 权限隔离 | 实现前：一个静态 `X-Admin-Key` 可以管理所有账户。 | 实现后：finance 只能看账单，developer 只能创建自己的 key，platform_admin 才能改全局定价。 |

## 验收口径

- 功能行为与设计基线中对应功能项一致。
- 所有用户可见错误返回遵循统一错误码体系。
- 影响计费、权限、限流或 SLA 的行为必须有自动化测试或可重复 smoke case。
- 如该功能尚未纳入 GA，应在 `STATUS.md` 中明确残缺项和下一步。
