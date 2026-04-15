# Copilot Instructions

## Build, Test, and Lint

### Backend (Python/FastAPI)

```bash
cd backend
pip install -e ".[dev]"           # install with dev deps
uvicorn app.main:app --reload     # dev server on :8000
pytest                            # run all tests
pytest app/tests/test_assessments.py::test_health_check -v  # single test
ruff check .                      # lint
ruff check --fix .                # auto-fix lint issues
```

### Frontend (React/Vite/TypeScript)

```bash
cd frontend
npm install
npm run dev        # dev server on :5173, proxies /api to :8000
npm test           # run all tests (vitest)
npx vitest run src/__tests__/App.test.tsx  # single test
npm run lint       # eslint
npm run build      # typecheck + production build
```

### Full Stack (Docker Compose)

```bash
docker-compose up --build   # both services with hot reload
```

### Deploy to Azure

```bash
azd auth login
azd up              # provision infra + deploy both services
azd deploy backend  # deploy only backend
azd deploy frontend # deploy only frontend
```

## Architecture

This is a full-stack impact assessment agent modelled on HMRC's Tax Information and Impact Note (TIIN) process. It estimates policy implementation costs based on historical HMRC data.

**Domain model**: Assessments use HMRC TIIN categories (`EXCHEQUER`, `ECONOMIC`, `BUSINESS`, `INDIVIDUALS`, `EQUALITIES`, `OPERATIONAL`). Cost breakdowns include exchequer impact, business costs (one-off and ongoing), HMRC operational costs, and a 15% risk contingency. All monetary values are in GBP.

**Backend** (`backend/app/`): FastAPI following the **routers → services → models** pattern:
- `routers/assessments.py` — CRUD endpoints under `/api/assessments` plus `POST /api/assessments/seed` to load sample data; uses in-memory `list` storage (no database in dev)
- `routers/chat.py` — WebSocket endpoint at `/ws/assessments/{id}/chat` for real-time multi-agent group chat, plus REST endpoints for chat history
- `agents/definitions.py` — 5 SME agents (Network, Data, Security, Finance, Legal) and 1 Impact Manager orchestrator using Microsoft Agent Framework; each agent has domain-specific HMRC TIIN instructions
- `services/group_chat.py` — `GroupChatBuilder` orchestration with `orchestrator_agent` pattern; streams agent responses via WebSocket callbacks; supports user messages for clarification
- `services/estimation_agent.py` — `EstimationAgent` class with 14 `HISTORICAL_DATA` records based on real HMRC policies; provides quick rule-based estimates (used alongside the multi-agent chat)
- `models/assessment.py` — Pydantic models; `AssessmentCategory` is a `str, Enum`; `Assessment` auto-generates `id` (UUID) and timestamps via `Field(default_factory=...)`
- `data/sample_assessments.json` — 12 sample HMRC-style assessment requests with known costs for seeding

**Frontend** (`frontend/src/`): React SPA with Vite:
- `api/client.ts` — Axios client; all API calls go through here, base URL from `VITE_API_URL` env var
- `components/ChatPanel.tsx` — WebSocket-based group chat UI; displays messages from 5 SME agents + Impact Manager with author-coloured labels; supports user input for clarification
- `components/` — `AssessmentForm` (create), `AssessmentList` (card grid), `CostEstimate` (detail panel with TIIN breakdown)
- `types/assessment.ts` — TypeScript interfaces mirroring backend Pydantic models

**Infrastructure** (`infra/`): Azure Bicep, subscription-scoped:
- `main.bicep` orchestrates three modules: Container Registry (Basic), Container Apps (backend + frontend), Cosmos DB (serverless)
- Resource naming uses `abbreviations.json` + `uniqueString()` token
- Container Apps tagged with `azd-service-name` for `azd deploy` routing

## Key Conventions

- Backend uses `from __future__ import annotations` in every module
- Pytest is configured with `asyncio_mode = "auto"` — async test functions need no decorator
- Tests use `httpx.AsyncClient` with `ASGITransport` (not the deprecated TestClient); the `app_client` fixture clears in-memory storage between tests
- The `EstimationAgent` is stateless and instantiated once at module level in the router
- Ruff is configured for line-length 100, targeting Python 3.11, selecting rules E/F/I (pyflakes, pycodestyle, isort)
- Frontend uses Vite's proxy (`/api` → `localhost:8000`, `/ws` → `ws://localhost:8000`) in dev — never hardcode backend URLs in components
- Multi-agent chat uses Microsoft Agent Framework (`agent-framework` package) with `GroupChatBuilder` and `orchestrator_agent` pattern
- Agent instructions are defined as module-level string constants in `agents/definitions.py`
- WebSocket protocol: client sends `{"type": "start"}` to begin chat, `{"type": "message", "content": "..."}` for user input; server sends `{"role": "agent"|"system", "author": "...", "content": "..."}`
- Use `python -m uvicorn` (not bare `uvicorn`) to ensure correct Python environment
- Bicep modules use `@description` decorators on all parameters
