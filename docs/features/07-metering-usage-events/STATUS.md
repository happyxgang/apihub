# 计量事件、幂等与用量摄取 - 当前实现情况

## 状态

**部分实现（核心闭环已实现，Kafka 未实现）**

## 已实现

- 已实现 usage 规范化、event_id 幂等、UsageEvent 持久化、失败跳过、pending 恢复。

## 未实现 / 缺口

- 未接 Kafka/Redis Stream。
- attempt_no 与 fallback 场景尚未完整产生多事件。

## 代码或文档证据

- `llmhub/services/gateway/callbacks/metering_logger.py`
- `llmhub/services/billing/app/metering.py`
- `llmhub/services/common/llmhub_common/idempotency.py`
- `llmhub/tests/integration/test_flow.py`

## 建议下一步

- 后续方案以同目录 `DESIGN.md` 的 `架构与组件` 和 `技术实现路径` 为准，状态文档只记录实现证据与缺口。
- 引入 Kafka topic 设计。
- 把 gateway emission 从 HTTP 直连演进到持久化队列。
