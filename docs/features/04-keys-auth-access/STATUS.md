# API Key、Management Key 与访问范围 - 当前实现情况

## 状态

**部分实现**

## 已实现

- 已支持推理 key 签发、hash 存储、verify、list、revoke。
- gateway 已接入 `custom_auth` 并设置约 8s 缓存。

## 未实现 / 缺口

- 没有 Management Key。
- 没有模型/服务白名单 accessible_range。
- 没有二次确认、轮换和掩码展示完整规则。

## 代码或文档证据

- `llmhub/services/control-plane/app/main.py`
- `llmhub/services/control-plane/app/service.py`
- `llmhub/services/gateway/callbacks/custom_auth.py`
- `llmhub/services/common/llmhub_common/auth.py`

## 建议下一步

- 后续方案以同目录 `DESIGN.md` 的 `架构与组件` 和 `技术实现路径` 为准，状态文档只记录实现证据与缺口。
- 扩展 `api_keys` 表字段：accessible_range、description、tpm_limit、max_budget。
- 增加 Management Key 表与中间件。
