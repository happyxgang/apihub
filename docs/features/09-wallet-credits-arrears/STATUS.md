# 预付费钱包、Credits 与欠费冻结 - 当前实现情况

## 状态

**部分实现**

## 已实现

- 已实现 Wallet、WalletTransaction 和按 event_id 幂等 debit。
- 创建账户时可初始化 fund_usd。

## 未实现 / 缺口

- 没有充值接口、退款、过期、自动 top-up。
- voucher_balance 字段未参与逻辑。
- 没有 gateway 欠费拦截和宽限期状态机。

## 代码或文档证据

- `llmhub/services/common/llmhub_common/models.py`
- `llmhub/services/billing/app/pricing.py`
- `llmhub/services/control-plane/app/main.py`

## 建议下一步

- 后续方案以同目录 `DESIGN.md` 的 `架构与组件` 和 `技术实现路径` 为准，状态文档只记录实现证据与缺口。
- 增加 wallet transaction API。
- 在 verify 响应中返回 billing_status 并由 gateway 拦截欠费账户。
