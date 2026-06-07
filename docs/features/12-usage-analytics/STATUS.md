# 用量统计、趋势与 OLAP - 当前实现情况

## 状态

**部分实现**

## 已实现

- billing 已提供 `/v1/usage?account_id=` 简单汇总。

## 未实现 / 缺口

- 无 ClickHouse、无趋势粒度、无 service/key/project/customer 多维 API。

## 代码或文档证据

- `llmhub/services/billing/app/main.py`

## 建议下一步

- 后续方案以同目录 `DESIGN.md` 的 `架构与组件` 和 `技术实现路径` 为准，状态文档只记录实现证据与缺口。
- 设计 ClickHouse 表。
- 补 usage query API 的维度/粒度参数。
