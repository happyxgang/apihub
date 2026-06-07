# 配额、RPM/TPM/并发限流与策略中心 - 当前实现情况

## 状态

**部分实现**

## 已实现

- 已实现每 key 每分钟 RPM 计数，Redis 故障 fail-open。

## 未实现 / 缺口

- 无 TPM、并发、账户级全局限流。
- 无 quota policy 表和管理 API。
- 当前 minute bucket 不是滑动窗口。

## 代码或文档证据

- `llmhub/services/gateway/callbacks/custom_auth.py`
- `llmhub/services/common/llmhub_common/models.py`

## 建议下一步

- 后续方案以同目录 `DESIGN.md` 的 `架构与组件` 和 `技术实现路径` 为准，状态文档只记录实现证据与缺口。
- 增加 Quota/RateLimitPolicy 表。
- 实现账户级和模型级 Redis key 设计。
