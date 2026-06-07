# 控制台、自助体验与 Console BFF - 产品需求文档

> 迁移来源：`docs/00-设计基线-Design-Spine.md` 与历史 `docs/01-产品需求文档-PRD.md`。本文是本功能域需求、场景和验收口径的权威维护点。

## 范围

- 对应基线：功能矩阵 #44，关联 Model Gallery、Experience Center、API Key、Usage、Billing
- 产品层级：L1/L2 产品表现层
- 目标：让开发者和企业用户通过浏览器自助创建 key、查看用量、充值/账单、体验模型和管理团队。

## 核心需求

- 开发者可自助创建/吊销 API Key。
- 体验中心可直接选择模型并试 prompt。
- 财务角色可查看账单、钱包和发票。
- Console BFF 聚合 control-plane、billing 和 catalog 数据。

## 实现前后差别

| 场景 | 当前/实现前 | 目标/实现后 |
|---|---|---|
| 创建 key | 实现前：运营通过 curl + `X-Admin-Key` 调 API。 | 实现后：developer 登录控制台，点击创建 key，并只能看到自己范围内的 key。 |

## 验收口径

- 功能行为与设计基线中对应功能项一致。
- 所有用户可见错误返回遵循统一错误码体系。
- 影响计费、权限、限流或 SLA 的行为必须有自动化测试或可重复 smoke case。
- 如该功能尚未纳入 GA，应在 `STATUS.md` 中明确残缺项和下一步。
