# Caching 与缓存计费 - 设计文档

> 迁移来源：历史 `docs/02-架构设计文档.md` 与 `docs/reference/litellm-integration.md`。本文是本功能域工程详设、组件关系和技术实现路径的权威维护点；当前拓扑摘要由 `docs/02-架构设计文档.md` 承接。

## 设计原则

- 优先复用 LiteLLM caching，不在业务层重复实现缓存协议。
- Redis 可同时服务限流与缓存，但 key namespace、TTL 和容量策略必须隔离。
- 缓存命中仍走 MeteringLogger，不能因为未调用上游而跳过计费和统计。
- cached input 的计价在 billing 中完成，gateway 只负责传递 usage 分项。

## 架构与组件

- `gateway` 优先复用 LiteLLM caching，Redis 作为缓存后端时必须与限流 key namespace 和容量策略隔离。
- 缓存命中仍通过 `MeteringLogger` 产生 usage 事件，不能绕过鉴权、限流、欠费和计量。
- `billing` 根据 `cached_input_tokens` 或 cache creation/read 分项使用 cached 单价计费。
- `13-monitoring-observability` 负责 cache_hit、cache_miss、节省成本和缓存延迟指标。

## 技术实现路径

1. 验证 LiteLLM caching 在当前 proxy 配置下的 key、TTL、命中字段和回调行为。
2. 定义租户/模型/策略级缓存开关，默认关闭高风险模型或隐私策略流量。
3. 把 cached input 和 cache creation tokens 纳入 UsageEvent、PricingPlan 和成本黄金向量。
4. 补缓存命中计费、权限不绕过、TTL 生效、敏感 prompt hash 和指标测试。

## 服务归属

- `gateway`：配置 LiteLLM caching，执行缓存读取/写入，并把 usage 分项带到 metering。
- `billing`：根据 `cached_input_tokens` 使用 cached 单价计费。
- `monitoring`（未来）：统计 cache_hit、cache_miss、节省成本和缓存延迟。

## 数据与接口约束

- 缓存 key 不得包含明文敏感信息；如必须包含 prompt，应使用 hash。
- 缓存 TTL 需要按模型、租户或策略配置。
- 缓存命中不能绕过权限、欠费和限流检查。

## 后续拆分条件

- 当缓存容量、命中率优化或多区域一致性成为独立问题时，再抽出专门的 cache policy 模块。
