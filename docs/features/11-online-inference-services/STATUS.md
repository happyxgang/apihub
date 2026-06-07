# Online Inference、Custom Service 与 TPM Reservation - 当前实现情况

## 状态

**未实现**

## 已实现

- 暂无 InferenceService 表或 API。`billing_mode` 仅在 UsageEvent 中以默认值存在。

## 未实现 / 缺口

- 无服务实例、状态机、专属 endpoint、预留容量逻辑。

## 代码或文档证据

- `llmhub/services/common/llmhub_common/models.py`

## 建议下一步

- 后续方案以同目录 `DESIGN.md` 的 `架构与组件` 和 `技术实现路径` 为准，状态文档只记录实现证据与缺口。
- 定义 InferenceService ORM 和状态机。
- 让 gateway 支持 service_id 到 model/deployment 的解析。
