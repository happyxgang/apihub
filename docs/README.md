# LLM Hub 交付文档集（基于 LiteLLM 的类 OpenRouter / 对标腾讯云 TokenHub 平台）

本目录是「在 LiteLLM 之上构建生产级商用 LLM Hub」的需求、架构与交付文档集。当前维护方式已从根目录大文档转向按功能域维护：全局事实看设计基线，功能细节看 `features/`，当前架构总纲看 `02`。

## 当前权威链路

1. [`00-设计基线-Design-Spine.md`](./00-设计基线-Design-Spine.md)：全局术语、规模目标、计量口径、指标定义和命名基线。
2. [`features/`](./features/README.md)：按 18 个功能域维护产品需求、工程设计、实现状态、架构与技术实现路径。
3. [`02-架构设计文档.md`](./02-架构设计文档.md)：架构总纲、当前 `gateway / control-plane / billing + Redis + Postgres` 拓扑摘要、ADR 索引和功能域 DESIGN 反向索引。
4. [`01-产品需求文档-PRD.md`](./01-产品需求文档-PRD.md)：产品总纲、路线图摘要和功能域 PRD 反向索引。
5. [`03-GA范围与优先级建议.md`](./03-GA范围与优先级建议.md)：GA 范围裁剪、延后项和必须保留的架构骨缝。
6. [`roadmap/`](./roadmap/README.md)：阶段性 Roadmap 规划与验收记录，串联当前实现、交付范围和后续输入。
7. [`reference/`](./reference/README.md)：跨功能域核验底稿与外部系统集成 reference，不作为功能主设计入口。

## 文档清单

| 文件 | 文档 | 当前用途 | 读者 |
|---|---|---|---|
| [`00-设计基线-Design-Spine.md`](./00-设计基线-Design-Spine.md) | 设计基线 (Design Spine) | 唯一事实来源：产品定位、功能矩阵、规模与 SLO、技术栈、计量计费标准、核心实体、指标定义、命名、RBAC 模型。服务划分以 `02` 的 3 服务拓扑摘要和功能域设计为当前落地口径。 | 全体 |
| [`features/`](./features/README.md) | 功能域文档 | 功能级 PRD、DESIGN、STATUS 的权威维护点。 | 产品 / 研发 / 测试 / 架构 |
| [`01-产品需求文档-PRD.md`](./01-产品需求文档-PRD.md) | 产品需求总纲 | 产品背景、价值主张、阶段路线图和功能域 PRD 反向索引；不再承载功能级详细需求。 | 产品 / 研发 / 测试 / 商务 |
| [`02-架构设计文档.md`](./02-架构设计文档.md) | 架构设计总纲 | 架构原则、ADR、跨域约束和功能域 DESIGN 反向索引；不再承载功能域详设。 | 架构 / 研发 / SRE / 安全 |
| [`03-GA范围与优先级建议.md`](./03-GA范围与优先级建议.md) | GA 范围与优先级建议 | 保留 GA 红线、延后项、架构骨缝和版本切线。 | 产品 / 架构 / 项目管理 |
| [`roadmap/`](./roadmap/README.md) | Roadmap 文档 | 阶段性规划与验收记录，当前包含 Roadmap 1 的 GA-core / MVP 纵切规划和验收。 | 产品 / 研发 / 测试 / 项目管理 |
| [`reference/`](./reference/README.md) | Reference 文档 | 保留 LiteLLM 等外部系统集成核验底稿，供功能域设计引用。 | 架构 / 研发 |
| [`archive/`](./archive/README.md) | 归档文档 | 保留已被当前文档链路取代的实现报告、首版 runbook 与原始集成测试报告，不再作为当前事实源。 | 研发 / SRE / 项目管理 |

> 阅读顺序建议：`00` → `features/README.md` → 相关功能域 `PRD/DESIGN/STATUS` → `02` → `03`；需要阶段性交付和验收口径时看 `roadmap/`，需要产品总览时看 `01`，需要核验 LiteLLM 扩展点时再查 `reference/litellm-integration.md`。

## 功能域拆分文档

当前较大的 PRD 与架构文档已按功能域拆分到 [`features/`](./features/README.md)。每个功能域目录包含：

- `PRD.md`：该功能域的产品需求、场景和验收口径。
- `DESIGN.md`：当前 3 服务拓扑下的工程设计，包含 `架构与组件`、`技术实现路径`、服务归属和拆分条件。
- `STATUS.md`：对照当前 `llmhub/` 代码的实现状态、缺口和下一步。

全局数字、术语和命名仍以 `00-设计基线-Design-Spine.md` 为准；后续新增功能应优先维护对应功能域目录，只有跨功能域的事实源变更才同步根文档。

## 产品一句话

> 一个以 **LiteLLM 为路由内核**、**OpenAI 协议兼容**的商用 LLM Hub：统一聚合多家大模型 provider，提供智能路由与故障转移、按 token 精确计费与对账、细粒度多租户密钥与配额、以及生产级监控与用量统计。能力对标 **OpenRouter**，商用形态（计费 / SLA / 合规 / 控制台）对标 **腾讯云 TokenHub**，内核复用 **LiteLLM**。

## 重要假设与说明

1. **当前部署拓扑**：以 `02` 的 `gateway / control-plane / billing + Redis + Postgres` 摘要和各功能域 `DESIGN.md` 为准，早期 17 服务只作领域边界和未来抽取参考。
2. **定价与模型清单为示例**：上线前须以官方报价核对定版；文档中的示例价值在于定义数据结构、计费维度与验收口径。
3. **SLA / 计费口径对齐 TokenHub 公开文档**：可用性公式、失败请求定义、补偿阶梯、计费项拆解和监控指标定义均参考公开文档并结合 OpenRouter 与 LiteLLM 能力设计。
4. **维护规则**：功能域细节优先维护 `features/`，`01/02` 只维护总纲和反向索引，当前拓扑摘要由 `02` 承接。

## 调研来源

- 腾讯云 TokenHub 公开文档（product/1300）。
- OpenRouter 产品文档（统一 API、provider/model routing、credits 计费、provisioning keys、数据策略、限流）。
- LiteLLM 官方文档（统一 OpenAI 兼容接口、Router、cost tracking、virtual keys、分层预算、logging/callbacks、生产部署最佳实践）。集成面核验结论见 [`reference/litellm-integration.md`](./reference/litellm-integration.md)。
