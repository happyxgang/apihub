# Caching 与缓存计费 - 当前实现情况

## 状态

**部分实现（仅计价字段支持，未启用响应缓存）**

## 已实现

- `UsageEvent` 已包含 `cached_input_tokens` 和 `cache_creation_tokens`。
- 定价引擎已支持 cached/cache_creation 分项计价。
- Redis 已部署，但当前只用于 RPM 限流。

## 未实现 / 缺口

- 未配置 LiteLLM response caching 或 prompt caching 策略。
- 未实现缓存开关、TTL、容量和租户级策略。
- 未采集 cache_hit/cache_miss 指标。

## 代码或文档证据

- `llmhub/services/common/llmhub_common/models.py`
- `llmhub/services/common/llmhub_common/pricing.py`
- `llmhub/services/gateway/litellm_config.yaml`
- `llmhub/deploy/helm/llmhub/templates/redis.yaml`

## 建议下一步

- 后续方案以同目录 `DESIGN.md` 的 `架构与组件` 和 `技术实现路径` 为准，状态文档只记录实现证据与缺口。
- PoC LiteLLM caching 配置，并验证 `usage_object` 中 cached token 字段。
- 增加缓存命中/未命中的集成测试与计费 golden case。
