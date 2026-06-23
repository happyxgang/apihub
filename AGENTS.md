# AGENTS.md

See `agent.md` for project context. This repo is **LLM Hub** — an OpenAI-compatible
LLM gateway (LiteLLM) + control-plane + billing, implemented in Python under `llmhub/`.

## Cursor Cloud specific instructions

### Services overview
- **control-plane** (`llmhub/services/control-plane`, FastAPI): accounts/teams, virtual API key issue/verify/revoke, pricing admin, audit. All `/v1` routes require header `X-Admin-Key` == `ADMIN_KEY`.
- **billing-svc** (`llmhub/services/billing`, FastAPI): usage ingest → in-process pricing → wallet debit, usage stats, reconcile.
- **gateway** (`llmhub/services/gateway`): LiteLLM proxy that calls control-plane (verify) + billing (metering). Runs only as a container.
- Shared library `llmhub_common` (`llmhub/services/common`) holds ORM, pricing, normalization. Installed editable by `make venv`.

### Setup / test / build / run
- Standard commands live in `llmhub/Makefile` (`make venv`, `make test`, `make ddl`, `make seed-json`, `make deploy`, `make smoke`). Run them from `llmhub/`.
- The update script already runs `make venv` (creates `llmhub/.venv` and installs `llmhub_common` + FastAPI/uvicorn/httpx/pytest).
- Tests: `cd llmhub && make test` (pytest, SQLite via `tests/conftest.py`; no services needed).
- **No linter/formatter is configured** anywhere (no ruff/black/flake8/mypy). There is no "lint" step.

### Running the two FastAPI services locally (no Kubernetes)
The documented full E2E (`make deploy` + `make smoke`) requires **minikube + helm + kubectl + docker, which are NOT installed** in this environment. For local development, run control-plane + billing directly with the venv's uvicorn against a shared SQLite DB:

1. Seed a shared DB (absolute sqlite path so both services see the same file):
   ```
   cd llmhub
   DATABASE_URL="sqlite:////workspace/llmhub/llmhub_dev.db" .venv/bin/python db/seed/seed.py --apply
   ```
2. Start control-plane (needs `ADMIN_KEY`, else every `/v1` route returns 401):
   ```
   cd llmhub/services/control-plane
   DATABASE_URL="sqlite:////workspace/llmhub/llmhub_dev.db" ADMIN_KEY="sk-hub-master-dev" \
     ../../.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8082
   ```
3. Start billing-svc:
   ```
   cd llmhub/services/billing
   DATABASE_URL="sqlite:////workspace/llmhub/llmhub_dev.db" \
     ../../.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8081
   ```

Gotchas:
- Both services MUST share the same `DATABASE_URL` (use the 4-slash absolute sqlite form) or wallets/keys won't be visible across them.
- Set `AUTO_INIT_DB=1` to auto-create schema on startup; otherwise seed/migrate first (the seed step above already calls `init_db()`).
- `llmhub_dev.db` and `.venv/` are gitignored (`*.db`, `.venv/`).

### System dependency note
- `python3.12-venv` (apt) is required for `make venv` and is baked into the VM image. If `python3 -m venv` ever fails with an `ensurepip` error, reinstall it: `sudo apt-get install -y python3.12-venv`.
