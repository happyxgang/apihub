# Reference 文档索引

本目录保存跨功能域的外部系统核验底稿、字段签名、PoC 风险和版本兼容说明。

## 当前文档

| 文件 | 主题 | 用途 |
|---|---|---|
| [`litellm-integration.md`](./litellm-integration.md) | LiteLLM 扩展点与集成清单 | 记录 Router、callback、guardrail、virtual key、pricing、caching 等已核验集成面，供功能域 `DESIGN.md` 引用。 |

## 维护规则

- 功能主方案写在 `docs/features/*/DESIGN.md`，本目录只保留可复核的 reference。
- 一个 reference 结论影响多个功能域时，先更新本目录，再同步到主责任功能域。
- PoC 未验证或需源码确认的项，必须保留状态标记，不能在功能域文档中写成已实现事实。
