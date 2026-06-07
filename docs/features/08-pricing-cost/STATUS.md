# 定价、成本计算与价格版本 - 当前实现情况

## 状态

**大部分实现**

## 已实现

- 已实现 PricingPlan/PricingTier、任意阈值阶梯、cached/reasoning/cache_creation 分项处理。
- 已实现 control-plane 定价 upsert 和 billing 查询 active plan。

## 未实现 / 缺口

- margin/markup 逻辑未实现。
- 多 region/variant 虽有字段但缺完整业务流。
- 价格变更通知与 30 天弃用策略未实现。

## 代码或文档证据

- `llmhub/services/common/llmhub_common/pricing.py`
- `llmhub/services/billing/app/pricing.py`
- `llmhub/services/common/llmhub_common/models.py`

## 建议下一步

- 后续方案以同目录 `DESIGN.md` 的 `架构与组件` 和 `技术实现路径` 为准，状态文档只记录实现证据与缺口。
- 补 margin 字段和计算规则。
- 补 price effective window 和审计回滚。
