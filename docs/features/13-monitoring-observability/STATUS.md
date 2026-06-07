# 模型监控与可观测性 - 当前实现情况

## 状态

**未实现（仅有基础日志）**

## 已实现

- gateway callbacks 使用 Python logging。
- LiteLLM 可返回成本/调用 ID 相关 header。

## 未实现 / 缺口

- 无 TTFT/TPOT 埋点。
- 无 Prometheus metrics、OTEL trace、Grafana dashboard。

## 代码或文档证据

- `llmhub/services/gateway/callbacks/metering_logger.py`
- `llmhub/services/gateway/litellm_config.yaml`

## 建议下一步

- 后续方案以同目录 `DESIGN.md` 的 `架构与组件` 和 `技术实现路径` 为准，状态文档只记录实现证据与缺口。
- 给 gateway 增加 stream timing callback。
- 定义 Prometheus 指标名和标签基数限制。
