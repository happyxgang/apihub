# 模型目录与 Model Gallery - 当前实现情况

## 状态

**未实现（只有定价 seed）**

## 已实现

- seed 脚本会写入一批模型定价计划。

## 未实现 / 缺口

- 没有 Model/Provider ORM 表。
- 没有模型能力标签和 Gallery API/UI。

## 代码或文档证据

- `llmhub/db/seed/seed.py`
- `llmhub/services/common/llmhub_common/models.py`

## 建议下一步

- 后续方案以同目录 `DESIGN.md` 的 `架构与组件` 和 `技术实现路径` 为准，状态文档只记录实现证据与缺口。
- 增加 Model/Provider 元数据表。
- 在 control-plane 暴露 catalog 查询 API。
