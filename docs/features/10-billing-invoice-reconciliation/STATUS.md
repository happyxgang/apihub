# 后付费账单、发票与对账 - 当前实现情况

## 状态

**部分实现（只有对账雏形）**

## 已实现

- 已实现 `/v1/reconcile`，可重驱动 pending charge 并汇总 charged_usage 与 wallet_debit。

## 未实现 / 缺口

- 没有 Bill/Invoice 表。
- 没有出账周期、PDF、发票状态和冲正流程。
- 没有 LiteLLM SpendLogs 三方比对接入。

## 代码或文档证据

- `llmhub/services/billing/app/main.py`
- `llmhub/services/billing/app/pricing.py`

## 建议下一步

- 后续方案以同目录 `DESIGN.md` 的 `架构与组件` 和 `技术实现路径` 为准，状态文档只记录实现证据与缺口。
- 增加 Invoice/InvoiceLineItem ORM。
- 把 reconcile 拆成计划任务并保留结果表。
