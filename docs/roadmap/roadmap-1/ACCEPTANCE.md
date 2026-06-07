# Roadmap 1 验收：三服务 GA-core 纵切

> 本文记录 Roadmap 1 的验收范围、证据和风险。Roadmap 1 的验收结论只覆盖当前 `gateway / control-plane / billing + Redis + Postgres` 纵切，不等价于完整商用 GA 通过。

## 1. 验收结论

Roadmap 1 可验收为：

> 已跑通 “OpenAI 兼容推理 → 虚拟密钥鉴权 → usage 采集 → 分项/分档计价 → 钱包扣款 → 基础查询/对账” 的最小闭环，并具备 Helm/minikube 部署和自动化测试基线。

当前不验收为：

- 完整多 provider 路由与故障转移。
- 完整企业控制台或自助 UI。
- 完整生产 GA、SLA、合规和多区域容灾能力。
- 完整支付、充值、欠费冻结、发票和后付费出账。

## 2. 验收范围

| 域 | 验收项 | 结论 | 证据 |
|---|---|---|---|
| 推理入口 | OpenAI `/v1/chat/completions` 主链路可调用 | 通过 | `llmhub/services/gateway/litellm_config.yaml`、`llmhub/deploy/scripts/smoke-test.sh` |
| 鉴权 | 无效 key 返回 401，动态签发 key 可调用 | 通过 | `llmhub/services/gateway/callbacks/custom_auth.py`、`llmhub/tests/integration/test_control_plane.py` |
| 租户归属 | 不同 key 归属不同账户，钱包和 usage 不串号 | 通过 | `llmhub/deploy/scripts/smoke-test.sh`、`../../archive/07-集成测试报告.md` |
| 限流 | 每 key RPM 超限返回 429 | 通过 | `llmhub/services/gateway/callbacks/custom_auth.py`、`llmhub/deploy/scripts/smoke-test.sh` |
| UsageEvent | usage 归一化、幂等落账、失败请求不计费 | 通过 | `llmhub/services/billing/app/metering.py`、`llmhub/tests/integration/test_flow.py` |
| 计价 | input/output/cached/reasoning/cache_creation 与 tiered 计价 | 通过 | `llmhub/services/common/llmhub_common/pricing.py`、`llmhub/tests/test_kernel.py` |
| 钱包 | 同一 event 不重复扣款，pending 可重驱动 | 通过 | `llmhub/services/billing/app/main.py`、`llmhub/tests/integration/test_flow.py` |
| 查询 | wallet、usage、usage event、pricing 查询可用 | 通过 | `llmhub/services/billing/app/main.py` |
| 对账 | 手动 `/v1/reconcile` 暴露 usage 与 wallet 差异 | 通过雏形 | `llmhub/services/billing/app/main.py`、`../../archive/07-集成测试报告.md` |
| 部署 | Helm/minikube 可部署三服务、Postgres、Redis | 通过 | `llmhub/deploy/helm/llmhub/`、`llmhub/deploy/scripts/deploy-minikube.sh` |

## 3. 自动化测试

### 3.1 单元与进程内集成

命令：

```bash
cd llmhub
make test
```

覆盖：

| 测试文件 | 覆盖点 |
|---|---|
| `llmhub/tests/test_kernel.py` | usage 归一化、分项计价、512k 分档、精度、幂等键 |
| `llmhub/tests/integration/test_flow.py` | metering → pricing → wallet、重放幂等、失败不计费、pending 恢复、provider 前缀匹配 |
| `llmhub/tests/integration/test_control_plane.py` | 账户、密钥签发、verify、revoke、鉴权生命周期 |

验收口径：

- 以上测试通过即可证明 Roadmap 1 的计费内核和控制面主链路具备可回归保障。
- 当前仓库归档报告记录单元+集成合计 `21 passed`；如代码继续演进，以实际 `make test` 输出为准。

### 3.2 集群 Smoke

命令：

```bash
cd llmhub
make deploy
make smoke
```

当前 `llmhub/deploy/scripts/smoke-test.sh` 覆盖 5 段：

1. 无效密钥调用返回 401。
2. `control-plane` 动态签发 key，签发后立即调用成功。
3. key A 调用后 `acct_demo` 产生 usage event 并扣款。
4. key B 调用后 `acct_team_b` 独立扣款，且不影响 `acct_demo`。
5. key B 触发 per-key RPM 限流，部分请求返回 429。

验收口径：

- `make smoke` 通过即可证明 Roadmap 1 在部署环境中具备真实端到端闭环。
- `../../archive/07-集成测试报告.md` 记录过合并后 GA-core 拓扑的 8 项集群实测，其中包含失败请求不计费和 `/v1/reconcile`。该报告可作历史审计证据，但当前 `smoke-test.sh` 未覆盖全部 8 项，应在后续补齐脚本或单独记录手工验证。

## 4. 证据清单

### 4.1 代码证据

| 分类 | 路径 |
|---|---|
| Gateway 配置 | `llmhub/services/gateway/litellm_config.yaml` |
| Gateway 鉴权与限流 | `llmhub/services/gateway/callbacks/custom_auth.py` |
| Gateway 计量回调 | `llmhub/services/gateway/callbacks/metering_logger.py` |
| Control-plane API | `llmhub/services/control-plane/app/main.py` |
| Control-plane 服务逻辑 | `llmhub/services/control-plane/app/service.py` |
| Billing API | `llmhub/services/billing/app/main.py` |
| Metering | `llmhub/services/billing/app/metering.py` |
| Pricing | `llmhub/services/billing/app/pricing.py`、`llmhub/services/common/llmhub_common/pricing.py` |
| 共享模型与工具 | `llmhub/services/common/llmhub_common/models.py`、`llmhub/services/common/llmhub_common/normalize.py`、`llmhub/services/common/llmhub_common/idempotency.py`、`llmhub/services/common/llmhub_common/money.py` |
| 数据库与 seed | `llmhub/db/migrations/0001_init.sql`、`llmhub/db/seed/seed.py` |
| 部署 | `llmhub/deploy/helm/llmhub/`、`llmhub/deploy/scripts/deploy-minikube.sh`、`llmhub/deploy/scripts/smoke-test.sh` |

### 4.2 文档证据

| 文档 | 用途 |
|---|---|
| [`../../02-架构设计文档.md`](../../02-架构设计文档.md) | 当前三服务拓扑权威摘要 |
| [`../../features/README.md`](../../features/README.md) | 18 个功能域状态索引 |
| [`../../archive/06-服务合并设计与GA实现.md`](../../archive/06-服务合并设计与GA实现.md) | 服务合并与 GA-core 纵切历史说明 |
| [`../../archive/07-集成测试报告.md`](../../archive/07-集成测试报告.md) | 合并后 GA-core 集群实测报告 |

## 5. 未覆盖项与后续验收

以下项不属于 Roadmap 1 已完成验收，必须由 Roadmap 2+ 继续补齐：

| 域 | 当前状态 | 后续验收建议 |
|---|---|---|
| 路由与 Provider | 单上游透传 | 增加多 deployment、fallback、retry、cooldown、provider 偏好用例 |
| 欠费冻结 | 钱包可扣款，但 gateway 不拦截负余额 | 增加余额耗尽后返回 403 `arrears_error` 与充值恢复用例 |
| 账户级限流 | 仅 per-key RPM | 增加账户级 RPM/TPM/并发、多 key 不可绕过用例 |
| Guardrails | 未实现 | 增加 PII 脱敏、内容过滤、审计记录和默认不存 prompt/completion 用例 |
| 可观测 | 仅基础日志 | 增加 Prometheus/OTEL、TTFT/TPOT、错误率和延迟指标验收 |
| SLA | 未实现 | 增加 5 分钟桶错误率、有效请求定义和人工补偿数据用例 |
| 对账 | 手动两方对账雏形 | 增加 T+1 作业、SpendLogs 三方比对和差异告警用例 |
| 出账 | 未实现 | 增加 Bill/Invoice、账期、草单/定版和 PDF/导出用例 |
| 控制台 | 未实现 | 增加 API Key、用量、钱包、模型目录和基础监控 UI 验收 |
| 生产部署 | minikube 演示级 | 增加 HA Postgres、KMS、Ingress/TLS、HPA、PDB、备份和 DR 演练 |

## 6. 验收风险

1. Roadmap 1 的验收基于 API 与部署脚本，不包含控制台体验验收。
2. 当前定价 seed 可证明计价结构和测试口径，不代表上线价格已经商务定版。
3. Redis 只用于限流计数，计数器易失；钱包和 usage 仍在 Postgres 持久化。
4. 当前对账是 Roadmap 1 的“可调用雏形”，不是 GA 要求的 T+1 三方强对账。
5. 归档报告保留了历史集群实测结果，但后续签字应以最新脚本、最新测试输出和各功能域 `STATUS.md` 为准。

## 7. 签字口径

Roadmap 1 可以按以下口径签字：

- **工程基线通过**：三服务拓扑、数据表、seed、Helm 和 minikube 部署可用。
- **主链路通过**：推理、鉴权、计量、计价、扣款和基础查询可用。
- **正确性基线通过**：幂等、失败不计费、分项/分档计价、钱包扣款精度具备自动化测试。
- **范围边界确认**：完整 GA 能力、合规能力、控制台能力、生产韧性和高级路由明确转入后续 Roadmap。
