# 计量事件、幂等与用量摄取 - 产品需求文档

> 迁移来源：`docs/00-设计基线-Design-Spine.md` 与历史 `docs/01-产品需求文档-PRD.md`。本文是本功能域需求、场景和验收口径的权威维护点。

## 范围

- 对应基线：功能矩阵 #17, #18, #20, #43 的计量部分
- 产品层级：L3 财务面 / 旁路
- 目标：把每次推理的原始 usage 标准化为 canonical UsageEvent，并保证不丢不重、可重放、可对账。

## 核心需求

- UsageEvent 包含 request_id、event_id、account_id、api_key、model、provider、token 分项、状态和时间戳。
- event_id 使用 `sha256(request_id:attempt_no)`。
- 失败请求无可计费用量时跳过计费。
- 规模化后 usage event 先落 Kafka，再异步入库和扣款。

## 实现前后差别

| 场景 | 当前/实现前 | 目标/实现后 |
|---|---|---|
| billing 短暂不可用 | 实现前：gateway HTTP POST billing 失败时只记录日志，存在补扣依赖。 | 实现后：gateway 写入 Kafka，billing 恢复后继续消费，不丢 usage event。 |

## 验收口径

- 功能行为与设计基线中对应功能项一致。
- 所有用户可见错误返回遵循统一错误码体系。
- 影响计费、权限、限流或 SLA 的行为必须有自动化测试或可重复 smoke case。
- 如该功能尚未纳入 GA，应在 `STATUS.md` 中明确残缺项和下一步。
