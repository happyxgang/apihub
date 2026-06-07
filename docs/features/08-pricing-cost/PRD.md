# 定价、成本计算与价格版本 - 产品需求文档

> 迁移来源：`docs/00-设计基线-Design-Spine.md` 与历史 `docs/01-产品需求文档-PRD.md`。本文是本功能域需求、场景和验收口径的权威维护点。

## 范围

- 对应基线：功能矩阵 #18, #19, #20, #21, #22
- 产品层级：L3 财务面
- 目标：按 input/output/cached/reasoning/cache_creation 等 token 分项独立计价，并支持阶梯、区域、变体、margin 和价格版本快照。

## 核心需求

- 单价单位为 USD / 1,000,000 tokens。
- 支持按 prompt length 任意阈值分档。
- 计价时记录 pricing_version 与 unit_price_snapshot。
- 支持 region、variant、margin/markup。

## 实现前后差别

| 场景 | 当前/实现前 | 目标/实现后 |
|---|---|---|
| MiniMax-M3 长上下文 | 实现前：若只依赖固定成本表，无法表达 >512k 后价格翻倍。 | 实现后：PricingTier 可配置 `min_input_tokens=512000` 后使用另一套单价。 |

## 验收口径

- 功能行为与设计基线中对应功能项一致。
- 所有用户可见错误返回遵循统一错误码体系。
- 影响计费、权限、限流或 SLA 的行为必须有自动化测试或可重复 smoke case。
- 如该功能尚未纳入 GA，应在 `STATUS.md` 中明确残缺项和下一步。
