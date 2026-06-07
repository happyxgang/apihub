# 多租户实体、用户与 RBAC - 当前实现情况

## 状态

**部分实现**

## 已实现

- 已实现 Account、Team、ApiKey、Wallet 的基本关系。
- usage 可按 account_id 归属。

## 未实现 / 缺口

- 没有 Organization、Project、User、Customer 表。
- 没有 OIDC/JWT 登录。
- 没有角色权限矩阵执行。

## 代码或文档证据

- `llmhub/services/common/llmhub_common/models.py`
- `llmhub/services/control-plane/app/main.py`

## 建议下一步

- 后续方案以同目录 `DESIGN.md` 的 `架构与组件` 和 `技术实现路径` 为准，状态文档只记录实现证据与缺口。
- 补 User/Organization/Project 数据模型。
- 替换静态 admin key 为 OIDC/JWT + RBAC 中间件。
