# Caching 与缓存计费 - 产品需求文档

> 迁移来源：`docs/00-设计基线-Design-Spine.md` 与历史 `docs/01-产品需求文档-PRD.md`。本文是本功能域需求、场景和验收口径的权威维护点。

## 范围

- 对应基线：功能矩阵 #35，关联 #18 cached input 独立计价。
- 产品层级：L1 开发者自助层 / L3 成本优化与性能层。
- 目标：通过 LiteLLM 支持的内存/Redis 缓存降低重复请求的延迟和上游成本，并把缓存命中的 input token 按低价正确计费。

## 核心需求

- 支持响应缓存或 prompt/cache-control 相关缓存能力，优先复用 LiteLLM caching。
- 缓存命中时仍必须生成 usage event，且区分普通 input 与 cached input。
- 支持按模型、账户、key 或请求参数控制缓存开关。
- 缓存命中率、缓存延迟和缓存节省成本需要进入监控与用量统计。

## 实现前后差别

| 场景 | 当前/实现前 | 目标/实现后 |
|---|---|---|
| 重复请求 | 相同 prompt 每次都打到上游，延迟和成本不变。 | 第二次命中缓存，延迟下降，cached input 按低价计费。 |
| 计费归因 | 已能存 `cached_input_tokens`，但没有真正响应缓存来源。 | usage event 明确记录 cached tokens，账单展示缓存节省金额。 |

## 验收口径

- 缓存命中不改变 OpenAI 兼容响应语义。
- 缓存命中与未命中都能生成可对账 usage event。
- 缓存相关费用与 `PricingPlan` 中 cached 单价一致。
