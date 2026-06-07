# 统一推理 API 与协议兼容 - 当前实现情况

## 状态

**部分实现**

## 已实现

- 已通过 LiteLLM Proxy 暴露 OpenAI 兼容 `/v1/chat/completions`。
- 已开启流式 usage 汇总与参数容忍：`stream_options.include_usage`、`drop_params`。
- Function Calling 由 LiteLLM 透传。

## 未实现 / 缺口

- 未实现 Anthropic `/v1/messages` 平台入口与事件流语义对齐。
- reasoning 字段计量已有数据结构支持，但协议级兼容与专项测试不足。

## 代码或文档证据

- `llmhub/services/gateway/litellm_config.yaml`
- `llmhub/services/gateway/callbacks/metering_logger.py`

## 建议下一步

- 后续方案以同目录 `DESIGN.md` 的 `架构与组件` 和 `技术实现路径` 为准，状态文档只记录实现证据与缺口。
- 补 Anthropic 适配 PoC。
- 为 OpenAI/Anthropic 双协议增加 golden tests。
