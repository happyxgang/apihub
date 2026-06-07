# SLA、通知与审计 - 当前实现情况

## 状态

**部分实现（审计雏形）**

## 已实现

- 已存在 AuditLog 表和 `/v1/audit` 查询。
- control-plane 部分操作写审计。

## 未实现 / 缺口

- 无通知系统。
- 无 SLA 计算、补偿、代金券发放。
- 审计覆盖不完整。

## 代码或文档证据

- `llmhub/services/common/llmhub_common/models.py`
- `llmhub/services/control-plane/app/main.py`
- `llmhub/services/control-plane/app/service.py`

## 建议下一步

- 后续方案以同目录 `DESIGN.md` 的 `架构与组件` 和 `技术实现路径` 为准，状态文档只记录实现证据与缺口。
- 统一 control-plane 审计中间件。
- 新增 Notification/SlaRecord/Voucher 表和 worker。
