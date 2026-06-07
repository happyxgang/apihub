# LiteLLM 扩展点与集成清单（Integration & Extension Spec）

> 维护定位：本文是跨功能域的 LiteLLM 集成核验 reference，不作为功能主设计入口。功能方案以 `docs/features/*/DESIGN.md` 为准；本文只保留已核验事实、PoC 风险和版本兼容说明。
>
> 本文档把设计基线的复用/自研判定、`docs/features/*/DESIGN.md` 的功能域设计，以及 `docs/02-架构设计文档.md` 的当前三服务拓扑摘要落到**可实现的 LiteLLM 集成面**：逐个扩展点给出「LiteLLM 实际提供物 → 我们如何用（复用/增强/自研）→ 代码骨架 → 风险与回退」。所有 LiteLLM 行为均**对照官方文档核验（2026-06）**，并标注核验状态，避免设计建立在未验证假设上。

## 0. 核验方法与状态图例

- **核验来源**：LiteLLM 官方文档（docs.litellm.ai：`completion/prompt_caching`、`reasoning_content`、`observability/custom_callback`、`proxy/logging_spec`、`routing`、`proxy/guardrails/custom_guardrail`、`proxy/custom_pricing`、`proxy/cost_tracking`）。
- **检索约束**：本环境 WebSearch 对当前模型组不可用，核验改用对具体文档页的抓取（WebFetch）。
- **状态图例**：

| 标记 | 含义 |
|---|---|
| ✅ 已核验 | LiteLLM 官方文档明确给出类名/签名/字段，可直接据以实现 |
| ⚠️ 待 PoC | 文档未覆盖或不够明确，需在最小骨架中实测断言后定稿 |
| 🔍 待源码 | 需查 LiteLLM 源码 / `model_prices_and_context_window.json` 确认精确清单 |

> **本次核验最重要的两条修正**（已回写对应功能域设计）：
> 1. 部分上游 cache-write 字段**并非被忽略**：LiteLLM 将 cache-read 归一化进 `prompt_tokens_details.cached_tokens`、cache-write 透出为顶层 `cache_creation_input_tokens`。新增 canonical 字段 `cache_creation_tokens`（GA 采集、差异化计价 Fast-follow）。
> 2. 计量分项**无需自研采集**：LiteLLM 已在 `standard_logging_object.metadata.usage_object` 透出全部子项；自研的是「按本平台 PricingPlan 严格分项计价 + 强幂等 + 三方对账」，且 billing **不直接信任** LiteLLM `response_cost`（仅作交叉校验）。

---

## 1. 集成全景图

```mermaid
flowchart TB
  subgraph KERNEL["LiteLLM 内核（复用）"]
    PROXY["LiteLLM Proxy<br/>OpenAI 兼容入口"]
    ROUTER["Router<br/>simple-shuffle / fallback / retry / cooldown"]
    ADAPT["Provider 适配<br/>completion() · usage 归一化 · 异常映射"]
    COST["cost map<br/>completion_cost / model_info 成本键"]
    SPEND["LiteLLM_SpendLogs<br/>(内置 spend)"]
  end

  subgraph SEAMS["扩展点（接口位）"]
    CB["CustomLogger<br/>async_log_success/failure_event"]
    CRS["CustomRoutingStrategyBase<br/>set_custom_routing_strategy"]
    CG["CustomGuardrail<br/>pre/moderation/post hooks"]
    CFG["model_list / litellm_params<br/>/config/update 热加载"]
  end

  subgraph PLATFORM["平台自研模块（当前三服务拓扑）"]
    GW["gateway<br/>routing hooks · guardrails · usage callback"]
    CP["control-plane<br/>目录 · 定价配置 · 凭证下发"]
    BIL["billing<br/>metering · pricing · wallet · reconciliation"]
    REC["对账<br/>UsageEvent ↔ SpendLogs ↔ 钱包"]
  end

  PROXY --> ROUTER --> ADAPT --> COST
  CB -. standard_logging_object .-> GW --> BIL --> REC
  SPEND -. 对账副本 .-> REC
  CRS -. 注入 .-> GW
  CG -. 注入 .-> GW
  CFG -. 下发 .-> CP
```

---

## 2. 复用 / 增强 / 自研判定总表

| # | 能力 | LiteLLM 提供物（已核验） | 判定 | 当前归属 | 核验 |
|---|---|---|---|---|---|
| 1 | OpenAI 兼容入口 | Proxy `/v1/chat/completions` | 复用 | gateway | ✅ |
| 2 | 负载均衡/故障转移 | `routing_strategy`、`fallbacks`、`num_retries`、`cooldown`/`allowed_fails` | 复用 | gateway | ✅ |
| 3 | 内容感知/Auto 路由 | `CustomRoutingStrategyBase` + `set_custom_routing_strategy` | **增强**（自研策略类，骨缝 GA 落、逻辑 Fast-follow） | gateway | ✅ |
| 4 | usage 子项采集 | `standard_logging_object.metadata.usage_object`（cached/reasoning/cache_creation） | 复用（采集）| gateway callback + billing | ✅ |
| 5 | 计量事件落盘 | `CustomLogger.async_log_success/failure_event` | **增强**（幂等 event_id + 后续 Kafka 骨缝） | billing | ✅ |
| 6 | 分项成本键 | `input/output_cost_per_token`、`cache_read/creation_input_token_cost`、`output_cost_per_reasoning_token` | 复用（交叉校验） | billing | ✅ |
| 7 | 任意阈值分档定价 | 原生仅固定 `*_above_200k_tokens` | **自研**（PricingTier + computed_cost，支持 512k 等任意阈值） | billing | ✅ |
| 8 | 权威出账 | `completion_cost` / `response_cost` | **自研**（PricingPlan 自算为准，LiteLLM 作对账） | billing | ✅ |
| 9 | 内容安全强制 | `CustomGuardrail`（pre/moderation/post + streaming iterator） | 复用（引擎）+ **自研**（策略模型 GuardrailPolicy） | gateway + control-plane | ✅ |
| 10 | 虚拟密钥/Spend | virtual keys、`LiteLLM_SpendLogs`、metadata 注入 | 复用 + **增强**（钱包/配额/多租户语义） | gateway + control-plane + billing | ✅ |
| 11 | 配置热加载 | `model_list`/`litellm_params` + `/config/update` | 复用 | control-plane + gateway | 🔍 |
| 12 | 缓存 | LiteLLM caching（Redis/S3 等） | 复用 | — | 🔍 |
| 13 | 密钥加密 | `LITELLM_SALT_KEY` | 复用 + **增强**（KMS/Vault 引用 = `ProviderCredential.secret_ref`） | control-plane | 🔍 |
| 14 | 可观测导出 | Prometheus 指标、OTEL | 复用 + **增强**（TTFT/TPOT 自研埋点 + 分位） | gateway + observability stack | 🔍 |

---

## 3. 扩展点详解

### 3.1 计量：CustomLogger + standard_logging_object（计费红线）✅

**LiteLLM 提供物（已核验）**

- 基类：`from litellm.integrations.custom_logger import CustomLogger`
- 异步钩子签名（参数固定四件套）：

```python
async def async_log_success_event(self, kwargs, response_obj, start_time, end_time): ...
async def async_log_failure_event(self, kwargs, response_obj, start_time, end_time): ...
```

- 注册：`litellm.callbacks = [MeteringLogger()]`（Proxy 侧经 config `litellm_settings.callbacks`）。
- **规范化负载** `kwargs["standard_logging_object"]`（每次成功/失败都产生）关键字段（已核验）：

| 字段 | 说明 | 计量用途 |
|---|---|---|
| `prompt_tokens` / `completion_tokens` / `total_tokens` | **顶层扁平**，无分项 | 总量校验，**不足以分项计费** |
| `metadata.usage_object` | **上游原始 usage**（含 `prompt_tokens_details.cached_tokens`、`completion_tokens_details.reasoning_tokens`、`cache_creation_input_tokens`） | **分项计费唯一可靠来源** |
| `response_cost` / `cost_breakdown{input_cost,output_cost,tool_usage_cost,total_cost}` / `saved_cache_cost` | LiteLLM 自算成本 | **仅对账交叉校验**，非权威 |
| `metadata.user_api_key_hash / _team_id / _org_id / _user_id / _alias` | 密钥归属 | 多租户计费归属 |
| `model` / `model_id` / `model_group` / `api_base` | 模型与命中 deployment | 服务/部署维度 |
| `id` / `trace_id` / `call_type` / `status`（success/failure）/ `end_user` / `requester_ip_address` | 标识与状态 | 幂等键基、审计 |
| `status_fields.llm_api_status` / `guardrail_status` | 子状态 | 失败归因、SLA |
| `hidden_params.{model_id,cache_key,response_cost,litellm_model_name}` | 隐藏参数 | 缓存命中、对账 |

**我们如何用（增强）**

- gateway 实现 `MeteringLogger(CustomLogger)`，从 `standard_logging_object` 提取归属 + 从 **`metadata.usage_object`** 取分项，构造 canonical usage（§6.4），算 `event_id = sha256(request_id:attempt_no)` 强幂等，写入 billing；Kafka 作为后续扩展骨缝。
- **不只读顶层** `prompt_tokens/completion_tokens`（否则丢 cached/reasoning/cache_creation 分项，且不可回填）。

**代码骨架**

```python
class MeteringLogger(CustomLogger):
    async def async_log_success_event(self, kwargs, response_obj, start_time, end_time):
        slo = kwargs.get("standard_logging_object", {}) or {}
        meta = slo.get("metadata", {}) or {}
        raw = meta.get("usage_object", {}) or {}          # 分项唯一可靠源
        ptd = raw.get("prompt_tokens_details", {}) or {}
        ctd = raw.get("completion_tokens_details", {}) or {}

        prompt = raw.get("prompt_tokens", slo.get("prompt_tokens", 0))
        completion = raw.get("completion_tokens", slo.get("completion_tokens", 0))
        cached = ptd.get("cached_tokens", 0)                       # cache-read
        cache_write = raw.get("cache_creation_input_tokens", 0)    # 部分上游顶层 cache-write
        reasoning = ctd.get("reasoning_tokens", 0)

        evt = {
            "request_id": slo.get("id") or kwargs.get("litellm_call_id"),
            "attempt_no": meta.get("attempt", 0),
            "account_id": meta.get("user_api_key_org_id"),         # 经鉴权阶段注入(§3.6)
            "api_key_hash": meta.get("user_api_key_hash"),
            "model": slo.get("model"), "model_id": slo.get("model_id"),
            "input_tokens": max(prompt - cached, 0),               # 扣除 cached，避免双计
            "output_tokens": max(completion - reasoning, 0),
            "cached_input_tokens": cached,
            "cache_creation_tokens": cache_write,                  # GA 采集；计价 Fast-follow
            "reasoning_tokens": reasoning,
            "status": slo.get("status"),
            "litellm_response_cost": slo.get("response_cost"),     # 仅对账
        }
        evt["event_id"] = sha256(f'{evt["request_id"]}:{evt["attempt_no"]}')
        await self._emit_idempotent(evt)                           # Redis Stream → Kafka
```

**风险与回退**

- ⚠️ `usage_object` 字段缺失（某 provider/某版本）：回退读 `response_obj.usage`（同结构），再缺则 `status=partial` + 告警，不丢 event。
- ⚠️ `prompt_tokens` 是否已含 `cache_creation_input_tokens`（部分上游）：**待 PoC 实测断言**，影响 `input_tokens` 拆分公式（见 §6 PoC 清单）。
- 🔍 `attempt_no`/请求级唯一 ID 的精确取法（`litellm_call_id` vs `id` vs `trace_id`）需源码确认，以保证幂等键稳定。

---

### 3.2 成本计算与定价：completion_cost / model_info 成本键 ✅

**LiteLLM 提供物（已核验成本键，置于 config `model_info` 或 `register_model`）**

| 成本键 | 含义 | 对应我方 PricingPlan |
|---|---|---|
| `input_cost_per_token` / `output_cost_per_token` | 基础输入/输出 | `input_price` / `output_price` |
| `cache_read_input_token_cost` | 缓存读 | `cached_price` |
| `cache_creation_input_token_cost` | 缓存写 | `cache_creation_price`（计价 Fast-follow） |
| `output_cost_per_reasoning_token` | 推理 token | `reasoning_price` |
| `input_cost_per_token_above_200k_tokens` 等 `*_above_200k_tokens` | **固定 200k** 阈值分档 | 仅特例可复用 |
| `*_flex` / `*_priority` | batch/flex、priority/PayGo | 变体定价维度 |
| `input_cost_per_image/audio_token/character/second` 等 | 多模态 | 后续模态扩展 |

辅助函数：`completion_cost(completion_response=...)`、`cost_per_token(...)`、`token_counter(...)`、`get_max_tokens(...)`、`register_model(...)`、`model_cost`（map）。响应侧 `response._hidden_params["response_cost"]`、回调 `kwargs["response_cost"]`、响应头 `x-litellm-response-cost`。

**我们如何用（自研为主）**

- **权威 computed_cost 由 billing 按 PricingPlan/PricingTier 自算**（DECIMAL(18,10) 不提前舍入，§6.4），因为：
  - **核验确认**：LiteLLM 原生分档仅 `*_above_200k_tokens` 固定阈值，**无法表达任意阈值**（如 MiniMax-M3 的 512k 翻倍，AC-15-4），故任意阈值分档必须自研。
  - 区域/变体（vendor_direct vs hosted）、margin、版本化快照（价格不回溯）等商用维度需自研。
- LiteLLM `response_cost` 作 **T+1 三方对账**的一路交叉校验（UsageEvent.computed_cost ↔ SpendLogs.response_cost ↔ 钱包流水），偏差超阈值告警。
- config 仍配 LiteLLM 成本键，使内核侧 spend、预算护栏、`x-litellm-response-cost` 可用（双轨：内核估算 + 平台权威）。

**config 示例 + 自研计价伪码**

```yaml
model_list:
  - model_name: minimax-m3
    litellm_params: { model: openai/minimax-m3, api_base: ..., api_key: os.environ/MINIMAX_KEY }
    model_info:
      input_cost_per_token:  0.0000006
      output_cost_per_token: 0.0000024
      cache_read_input_token_cost:     0.00000012
      cache_creation_input_token_cost: 0.00000015
```

```python
def compute_cost(evt, plan):                 # plan = PricingPlan 版本快照
    tier = pick_tier(plan, evt.total_tokens, evt.input_tokens)   # 任意阈值分档(512k…)
    cost  = D(evt.input_tokens)         / 1_000_000 * tier.input_price
    cost += D(evt.output_tokens)        / 1_000_000 * tier.output_price
    cost += D(evt.cached_input_tokens)  / 1_000_000 * tier.cached_price
    cost += D(evt.reasoning_tokens)     / 1_000_000 * (tier.reasoning_price or tier.output_price)
    # cache_creation：GA 暂并入 input 口径；Fast-follow 启用 tier.cache_creation_price
    if plan.cache_write_billing_enabled:
        cost += D(evt.cache_creation_tokens) / 1_000_000 * tier.cache_creation_price
    else:
        cost += D(evt.cache_creation_tokens) / 1_000_000 * tier.input_price
    return cost.quantize(D("0.0000000001"))   # DECIMAL(18,10)
```

**风险与回退**

- 🔍 `register_model` 的精确 SDK 语法、per-region 成本键是否存在：需源码/`model_prices_and_context_window.json` 确认。
- 计价基准漂移：把 LiteLLM 内核成本键纳入版本锁定 + 同步流程（§7）。

---

### 3.3 智能路由与故障转移：Router + CustomRoutingStrategyBase ✅

**LiteLLM 提供物（已核验）**

- `routing_strategy`：`simple-shuffle`（默认，推荐，最低延迟）、`least-busy`、`latency-based-routing`、`usage-based-routing(-v2)`（依赖 Redis，文档警告生产慎用）、`cost-based-routing`。
- 可靠性：`num_retries`（RateLimitError 指数退避）、`cooldown_time`/`allowed_fails`（默认 3）、`RetryPolicy`/`AllowedFailsPolicy` 按错误类型、`order`（fallback 优先级）、`context_window_fallback_dict`、`enable_pre_call_checks`（按上下文窗口过滤）。
- 自定义策略基类：`from litellm.router import CustomRoutingStrategyBase`

```python
async def async_get_available_deployment(
    self, model: str, messages=None, input=None,
    specific_deployment: bool = False, request_kwargs: dict = None): ...
# 返回 litellm.router.model_list 中的一个元素
```

- 注册：`router.set_custom_routing_strategy(MyStrategy())`，注册后 `router.acompletion(...)` 即走自定义策略。

**我们如何用（GA 复用 + Auto Router 增强）**

- GA：复用 `simple-shuffle` + `fallbacks` + `cooldown` + `max_price`（§7 路由能力）；`enable_pre_call_checks` 做上下文窗口预检。
- **Auto Router（内容感知择模）= 自研 `CustomRoutingStrategyBase` 子类**，逻辑延后 Fast-follow（见 `docs/03-GA范围与优先级建议.md` 与 `docs/features/02-routing-provider/PRD.md`），但 GA 即保留 `set_custom_routing_strategy` 接口位（骨缝）；`async_get_available_deployment` 已暴露 `messages`/`input`/`request_kwargs`，足以做内容/成本/质量感知择路。

**代码骨架**

```python
class AutoRouter(CustomRoutingStrategyBase):
    async def async_get_available_deployment(self, model, messages=None, input=None,
                                             specific_deployment=False, request_kwargs=None):
        feat = self.classify(messages or input)          # 复杂度/领域/长度
        candidates = self.policy.candidates_for(model, feat)
        return self.pick(candidates, request_kwargs)      # 质量/成本/延迟加权
# router.set_custom_routing_strategy(AutoRouter())   # GA 留接口位；策略 Fast-follow
```

**风险与回退**：自定义策略异常→回退默认 `simple-shuffle`（fail-open 仅限路由层，不影响计费/鉴权 fail-closed）。

---

### 3.4 内容安全：CustomGuardrail ✅

**LiteLLM 提供物（已核验）**

- 基类：`from litellm.integrations.custom_guardrail import CustomGuardrail`
- 钩子与能力：

| 钩子 | 签名要点 | 改输入 | 改输出 | 阻断 |
|---|---|---|---|---|
| `async_pre_call_hook(user_api_key_dict, cache, data, call_type)` | 仅输入 | ✅ | ❌ | ✅（raise/返回 Exception） |
| `async_moderation_hook(data, user_api_key_dict, call_type)` | 与 LLM 调用并行 | ❌ | ❌ | ✅（仅拒/放） |
| `async_post_call_success_hook(data, user_api_key_dict, response)` | 输入+输出 | ✅（非流式） | ✅（非流式） | ✅ |
| `async_post_call_streaming_iterator_hook` | 流式逐块 | — | 过滤块 | — |

- config：`guardrails:` 段，`mode: pre_call | during_call | post_call`，按请求 `"guardrails": [...]` 选择。

**GuardrailPolicy ↔ LiteLLM 映射**（见 `docs/features/14-guardrails-privacy-byok/DESIGN.md`）

| GuardrailPolicy 字段 | 映射 |
|---|---|
| `hook = pre_call/during_call/post_call` | config `mode` / 对应钩子 |
| `on_violation = block` | `async_pre_call_hook` raise Exception |
| `on_violation = mask` | `async_pre_call_hook` 改写 `data`（如 PII 脱敏） |
| `enforcement = monitor` | 仅 `async_moderation_hook` 记录不阻断 / 命中写 AuditLog |
| `guardrail_type` | 选择 provider 实现（presidio/lakera/regex/custom） |

**我们如何用**：GA 复用 CustomGuardrail 引擎做**真实 enforce**（COMP-06，默认 PII 脱敏 + 入/出站过滤）；GuardrailPolicy 策略模型 GA 落表（见 `docs/features/14-guardrails-privacy-byok/DESIGN.md`），**租户自助可视化配置 UI 延后 Fast-follow**（见 `docs/03-GA范围与优先级建议.md`）。命中写 AuditLog。

**风险**：⚠️ 部分 provider 上 guardrail **仅非流式生效**（已核验限制）→ 流式安全策略须用 `async_post_call_streaming_iterator_hook` 或在策略中标注限制。

---

### 3.5 虚拟密钥、Spend 与多租户注入 ✅

- `LiteLLM_SpendLogs` 列（已核验）：`api_key`(hash)、`user`、`team_id`、`request_tags`、`end_user`、`model_group`、`api_base`、`spend`、`total_tokens`、`completion_tokens`、`prompt_tokens`；`/spend/logs` 加 `request_id`、`call_type`、`metadata`。
- spend 维度：per key（hash）/ team（`team_id`）/ end-user（请求 `user`）/ internal user（`/key/generate` 的 `user_id`）/ model（`model_group`）。
- **我们如何用**：SpendLogs 作**三方对账的内核侧副本**（§6.7：UsageEvent ↔ SpendLogs ↔ 钱包流水）；多租户归属（account/org/team/project/key）在鉴权阶段注入 `litellm_params.metadata`，回调经 `standard_logging_object.metadata.user_api_key_*` 透传。钱包/配额/欠费等商用语义在 billing / gateway / control-plane 中自研，LiteLLM 预算仅作护栏。

---

### 3.6 配置热加载与目录管理 🔍

- `model_list` / `litellm_params` / `routing` 经 config 定义；`/config/update` 支持热加载（🔍 精确语义/原子性待源码确认）。
- **我们如何用**：control-plane catalog 模块为事实源，渲染 LiteLLM config 并热加载；模型上下架、定价版本切换、deployment 权重调整经此下发。`Deployment.litellm_params_hash` 对齐 LiteLLM「按 litellm_params 哈希得唯一 model_id」（见 `docs/features/03-model-catalog-gallery/DESIGN.md` 与 `docs/features/02-routing-provider/DESIGN.md`）。

### 3.7 缓存与限流边界 🔍

- LiteLLM caching（Redis/S3/本地）可复用作响应缓存；命中经回调 `cache_hit` / `saved_cache_cost` 反映（计费上缓存命中不向客户计费或按缓存价，依产品策略）。
- 限流：LiteLLM router/proxy 自带 RPM/TPM 限制，但**多租户分层配额（key/team/service/model）+ 令牌桶预占回填**在 gateway + Redis 中自研限流执行，策略配置归 control-plane，LiteLLM 限流作兜底。

### 3.8 密钥加密与保险库 🔍

- `LITELLM_SALT_KEY` 加密存储凭证。**我们如何用**：`ProviderCredential.secret_ref` 只存 KMS/Vault 引用、不落明文（见 `docs/features/03-model-catalog-gallery/DESIGN.md` 与 `docs/features/02-routing-provider/DESIGN.md`）；平台凭证加密引用模型 GA 落地。

### 3.9 可观测性 🔍

- LiteLLM 导出 Prometheus 指标、支持 OTEL。**我们如何用**：复用基础指标；TTFT/TPOT 严格定义 + p50/p95/p99 分位由 gateway 自研埋点，详设见 `docs/features/13-monitoring-observability/DESIGN.md`。

---

## 4. 核验状态总表

| 扩展点 | 关键事实 | 状态 |
|---|---|---|
| usage 分项字段 | `metadata.usage_object` 含 cached/reasoning/cache_creation | ✅ |
| 上游 cache-write | cache-read→`cached_tokens`，cache-write→`cache_creation_input_tokens` | ✅ |
| reasoning | `completion_tokens_details.reasoning_tokens` + 消息 `reasoning_content`/`thinking_blocks` | ✅ |
| CustomLogger 签名 | `async_log_success/failure_event(kwargs,response_obj,start,end)` | ✅ |
| StandardLoggingPayload | 顶层扁平 token + `metadata.usage_object` + `cost_breakdown` + `user_api_key_*` | ✅ |
| 成本键 | input/output/cache_read/cache_creation/reasoning/`*_above_200k`/flex/priority | ✅ |
| 任意阈值分档 | 原生仅 200k 固定阈值 → 自研 | ✅ |
| CustomRoutingStrategyBase | `async_get_available_deployment(model,messages,input,...)` + `set_custom_routing_strategy` | ✅ |
| Router 策略/可靠性 | simple-shuffle/fallback/num_retries/cooldown/allowed_fails | ✅ |
| CustomGuardrail | pre(block+mask)/moderation/post/streaming-iterator + mode | ✅ |
| `prompt_tokens` 是否含 cache_creation（部分上游） | 文档未明确 | ⚠️ |
| /config/update 原子性/语义 | 文档未细化 | 🔍 |
| register_model SDK 语法 / per-region 成本键 | 文档未细化 | 🔍 |
| attempt_no/请求级唯一 ID 取法 | 需源码确认幂等键稳定性 | 🔍 |

---

## 5. 残留风险登记册

| ID | 风险 | 影响 | 验证/缓解 | 回退 |
|---|---|---|---|---|
| R1 | 部分上游 `prompt_tokens` 是否含 cache_creation 未知 | `input_tokens` 拆分公式错→系统性多/少计 | PoC 黄金向量断言（§6-A2） | 公式参数化，按实测定 |
| R2 | `usage_object` 某 provider 缺分项 | 该模型 cached/reasoning 计费缺失 | 上线模型逐一过 PoC 矩阵 | 回退 `response_obj.usage`；缺则告警+`partial` |
| R3 | LiteLLM 版本升级改字段/签名 | 集成面回归 | 版本锁定 + 升级回归测试（§7） | 钉版本，灰度升级 |
| R4 | `response_cost` 与自算 computed_cost 偏差 | 对账噪声 | T+1 三方对账阈值告警（§6.7） | 以 PricingPlan 自算为权威 |
| R5 | 流式 guardrail 不阻断（部分 provider 非流式 only） | 出站内容安全在流式有缺口 | streaming iterator hook | 高敏策略禁流式或后置审计 |

---

## 6. PoC 验证清单（最小骨架必须跑通的断言）

> 目的：在写 billing / 全量链路前，用一个「LiteLLM Proxy + 一个 MeteringLogger」最小骨架，实测断言所有 ⚠️ 项，把不可回填的计费红线钉死。

- **A1 分项采集**：对 OpenAI prompt-cache 模型与 reasoning 模型各发一次，断言 `standard_logging_object.metadata.usage_object` 含 `prompt_tokens_details.cached_tokens > 0` / `completion_tokens_details.reasoning_tokens > 0`。
- **A2 缓存语义**：对支持 prompt caching 的模型带 `cache_control` 断点发两次（写+读），断言出现 `cache_creation_input_tokens`（首次）与 `cached_tokens`（二次）；**断言 `prompt_tokens` 与 cache_creation 的包含关系**（定 R1/§6.4 公式）。
- **A3 黄金计价向量**：构造 10+ 组 `(input,output,cached,cache_creation,reasoning, tier)` 输入，断言 `compute_cost` 输出与手算一致（含 512k 分档翻倍、reasoning 独立价/并入两种）。
- **A4 自定义路由注入**：`set_custom_routing_strategy` 注册一个回 `messages` 长度择路的策略，断言 `acompletion` 命中预期 deployment。
- **A5 guardrail block/mask**：pre_call 钩子对含敏感词请求分别 raise（block）与改写（mask），断言生效并写 AuditLog；流式断言走 iterator hook。
- **A6 幂等**：同 `request_id:attempt_no` 重复投递，断言 UsageEvent/钱包扣减仅一次。

---

## 7. 版本兼容与维护

- **版本锁定**：钉定 LiteLLM 版本，集成面（回调签名、`standard_logging_object` 字段、成本键、`CustomRoutingStrategyBase`/`CustomGuardrail` 签名）纳入升级回归。
- **成本基准同步**：定期同步 `model_prices_and_context_window.json` 与上线模型实际报价（基线说明：`docs/features/08-pricing-cost/PRD.md` 价目为示例，上线以官方定价定版）。
- **API 变更监控**：本文 ✅ 项随版本复核；⚠️/🔍 项在 PoC 与每次大版本升级时重验。

---

_本文档为 LiteLLM 集成 reference：✅ 项可作为功能域设计和实现依据；⚠️ 项须在 §6 PoC 中实测定稿后再进入 billing/全量实现；🔍 项在实现期查源码补全。功能主方案仍以 `docs/features/*/DESIGN.md` 为准。_
