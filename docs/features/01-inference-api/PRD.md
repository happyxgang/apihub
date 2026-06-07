# 统一推理 API 与协议兼容 - 产品需求文档

> 迁移来源：`docs/00-设计基线-Design-Spine.md` 与历史 `docs/01-产品需求文档-PRD.md`。本文是本功能域需求、场景和验收口径的权威维护点。

## 范围

- 对应基线：功能矩阵 #1, #3, #4, #5，以及 Anthropic 协议扩展项
- 产品层级：L1 开发者自助层 / 数据面
- 目标：让开发者通过 OpenAI 兼容接口接入平台，并逐步补齐 Anthropic Messages、SSE、工具调用与 reasoning 字段兼容。

## 核心需求

- 提供 OpenAI `/v1/chat/completions` 兼容入口，支持普通响应与 SSE 流式输出。
- 透传 Function Calling / tool_calls 等 OpenAI 协议字段。
- 识别并计量 reasoning 相关 token，保证计费可追溯。
- 后续补齐 Anthropic `/v1/messages` 协议入口，支持 Claude Code 等客户端只改 base URL 接入。

## 实现前后差别

| 场景 | 当前/实现前 | 目标/实现后 |
|---|---|---|
| OpenAI SDK | 实现前：客户端可用 OpenAI SDK 调 `/v1/chat/completions`。 | 实现后：保持 OpenAI SDK 兼容，同时字段、错误码、流式行为有完整回归用例。 |
| Anthropic SDK | 实现前：没有平台级 `/v1/messages` 适配层。 | 实现后：`ANTHROPIC_BASE_URL` 指向 Hub 后，Claude Code 可直接通过 Messages API 使用。 |

## 验收口径

- 功能行为与设计基线中对应功能项一致。
- 所有用户可见错误返回遵循统一错误码体系。
- 影响计费、权限、限流或 SLA 的行为必须有自动化测试或可重复 smoke case。
- 如该功能尚未纳入 GA，应在 `STATUS.md` 中明确残缺项和下一步。
