# 模型路由、Provider 偏好与故障转移 - 当前实现情况

## 状态

**未实现（仅有单上游透传）**

## 已实现

- 当前 `model_name: "*"` 统一透传到 `openai/* @ UPSTREAM_BASE_URL`。

## 未实现 / 缺口

- 没有 provider/deployment 表。
- 没有 fallback 链、provider 偏好、成本路由或 cooldown 状态。

## 代码或文档证据

- `llmhub/services/gateway/litellm_config.yaml`

## 建议下一步

- 后续方案以同目录 `DESIGN.md` 的 `架构与组件` 和 `技术实现路径` 为准，状态文档只记录实现证据与缺口。
- 先实现多 deployment 静态配置与 fallback。
- 再补 control-plane 的 provider/deployment CRUD。
