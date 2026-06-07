# 用量统计、趋势与 OLAP - 产品需求文档

> 迁移来源：`docs/00-设计基线-Design-Spine.md` 与历史 `docs/01-产品需求文档-PRD.md`。本文是本功能域需求、场景和验收口径的权威维护点。

## 范围

- 对应基线：功能矩阵 #31, #32
- 产品层级：L1/L3 数据分析层
- 目标：提供服务、模型、Key、项目、customer 等维度的用量查询和多粒度趋势图。

## 核心需求

- 统计维度包括 service/model/api_key/project/customer。
- 时间粒度支持 1 分钟、5 分钟、1 小时。
- 指标包括 requests、input/output/cached/reasoning tokens、spend。
- 规模化查询使用 ClickHouse。

## 实现前后差别

| 场景 | 当前/实现前 | 目标/实现后 |
|---|---|---|
| 七日趋势 | 实现前：Postgres 做 account 级简单聚合。 | 实现后：控制台秒级查询过去 7 天按 key 拆分的 TPM 曲线。 |

## 验收口径

- 功能行为与设计基线中对应功能项一致。
- 所有用户可见错误返回遵循统一错误码体系。
- 影响计费、权限、限流或 SLA 的行为必须有自动化测试或可重复 smoke case。
- 如该功能尚未纳入 GA，应在 `STATUS.md` 中明确残缺项和下一步。
