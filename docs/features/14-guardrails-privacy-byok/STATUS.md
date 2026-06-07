# Guardrails、隐私路由与 BYOK - 当前实现情况

## 状态

**未实现**

## 已实现

- 没有相关业务代码；仅可复用 LiteLLM 的扩展能力。

## 未实现 / 缺口

- 无 guardrail 策略、无 provider 数据策略、无 BYOK 凭证存储。

## 代码或文档证据

- `docs/reference/litellm-integration.md`

## 建议下一步

- 后续方案以同目录 `DESIGN.md` 的 `架构与组件` 和 `技术实现路径` 为准，状态文档只记录实现证据与缺口。
- 先做默认不记录 prompt/completion 的配置确认。
- PoC LiteLLM CustomGuardrail。
