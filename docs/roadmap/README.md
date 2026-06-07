# Roadmap 文档索引

> 本目录用于维护阶段性 roadmap 的规划内容与验收记录。`features/*` 仍是功能域 PRD、DESIGN、STATUS 的权威入口；roadmap 文档只负责把某一阶段的工程目标、范围边界、交付证据和后续输入串起来。

## 文档定位

- **规划文档**：说明该 roadmap 的目标、范围、里程碑、已知取舍和对后续 roadmap 的输入。
- **验收文档**：记录该 roadmap 的验收项、测试命令、证据文件、已通过范围、未覆盖范围和风险。
- **事实来源**：全局术语、指标、命名和计费口径仍以 [`../00-设计基线-Design-Spine.md`](../00-设计基线-Design-Spine.md) 为准；当前服务拓扑以 [`../02-架构设计文档.md`](../02-架构设计文档.md) 为准；实现状态以 [`../features/README.md`](../features/README.md) 及各功能域 `STATUS.md` 为准。

## Roadmap 列表

| Roadmap | 定位 | 规划 | 验收 |
|---|---|---|---|
| Roadmap 1 | 三服务 GA-core / MVP 纵切：推理、鉴权、计量、计价、钱包扣款、基础部署与测试闭环 | [`roadmap-1/PLAN.md`](./roadmap-1/PLAN.md) | [`roadmap-1/ACCEPTANCE.md`](./roadmap-1/ACCEPTANCE.md) |

## 目录约定

每个 roadmap 使用独立目录：

```text
roadmap-N/
├── PLAN.md
└── ACCEPTANCE.md
```

如后续需要补充发布说明、风险复盘或迁移说明，可在对应 `roadmap-N/` 目录内新增文件，但 `PLAN.md` 与 `ACCEPTANCE.md` 必须保持为该阶段的主入口。

## 维护规则

1. Roadmap 文档不得替代功能域文档。若功能需求、工程设计或实现状态发生变化，先更新对应 `docs/features/*/{PRD,DESIGN,STATUS}.md`。
2. Roadmap 规划必须明确“范围内”和“范围外”，避免把后续阶段能力写成本阶段已交付。
3. Roadmap 验收必须引用可复核证据：代码路径、测试命令、集成报告、部署脚本或归档报告。
4. 历史归档文档只能作为审计追溯，不作为当前事实源；若归档报告与当前脚本不一致，验收文档必须显式区分。
5. 后续 Roadmap 可以复用上一阶段的缺口清单，但应重新对照最新 `STATUS.md` 和代码实现。
