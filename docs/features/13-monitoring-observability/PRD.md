# 模型监控与可观测性 - 产品需求文档

> 迁移来源：`docs/00-设计基线-Design-Spine.md` 与历史 `docs/01-产品需求文档-PRD.md`。本文是本功能域需求、场景和验收口径的权威维护点。

## 范围

- 对应基线：功能矩阵 #33, #34
- 产品层级：L3 平台运营 / SRE
- 目标：提供 TTFT、TPOT、RPM、TPM、错误率、fallback、cache hit 等监控指标，并对接 Prometheus/OTEL/Grafana/Datadog。

## 核心需求

- TTFT 是收到完整请求到第一个 token 的耗时。
- TPOT 是首 token 之后每个 output token 的平均耗时。
- 分位统计使用 5 分钟滚动窗口，提供 p50/p95/p99 和 max/min/avg。
- 导出标准 metrics 和 traces。

## 实现前后差别

| 场景 | 当前/实现前 | 目标/实现后 |
|---|---|---|
| 模型变慢 | 实现前：只能看到请求成功和 token 数。 | 实现后：Grafana 显示某 provider TTFT p99 飙升，并触发告警或路由降权。 |

## 验收口径

- 功能行为与设计基线中对应功能项一致。
- 所有用户可见错误返回遵循统一错误码体系。
- 影响计费、权限、限流或 SLA 的行为必须有自动化测试或可重复 smoke case。
- 如该功能尚未纳入 GA，应在 `STATUS.md` 中明确残缺项和下一步。
