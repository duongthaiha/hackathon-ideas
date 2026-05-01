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

This is a full-stack impact assessment agent modelled on HMRC's Tax Information and Impact Note (TIIN) process. A user describes a proposed change and the system returns an estimate of **cost and duration**, optionally proposing **one or more delivery options**.

**Core use case / agent flow** (see `docs/architecture.md` for diagrams):

1. **Intake** — User submits a free-text description of the change via the frontend.
2. **Knowledge-base lookup** — The Impact Assessment Agent (orchestrator) first searches past assessments for a similar request. If a close match is found, it returns the past result as a **quick guide** and still offers the user the option to run a **full assessment**.
3. **Sub-agent consultation** — For a full assessment, the orchestrator dispatches the request to specialist sub-agents (Network/Infra, Data, Security, Finance, Legal). Each sub-agent responds with **either an estimate or a clarifying question**.
4. **Clarification loop** — If any sub-agent raises a question, the orchestrator forwards it to the user via the chat UI, collects the answer, and re-dispatches to the sub-agents. The loop continues until all sub-agents have produced estimates.
5. **Summarise & respond** — The orchestrator aggregates sub-agent feedback into **1+ proposed options**, each with cost and duration breakdown, and returns the summary to the user.

**Domain model**: Assessments use HMRC TIIN categories (`EXCHEQUER`, `ECONOMIC`, `BUSINESS`, `INDIVIDUALS`, `EQUALITIES`, `OPERATIONAL`). Cost breakdowns include exchequer impact, business costs (one-off and ongoing), HMRC operational costs, and a 15% risk contingency. All monetary values are in GBP. Estimates always include a **duration** alongside cost.

**Backend** (`backend/app/`): FastAPI following the **routers → services → models** pattern:
- `routers/assessments.py` — CRUD endpoints under `/api/assessments` plus `POST /api/assessments/seed` to load sample data; uses in-memory `list` storage (no database in dev)
- `routers/chat.py` — WebSocket endpoint at `/ws/assessments/{id}/chat` for real-time multi-agent group chat, plus REST endpoints for chat history
- `agents/definitions.py` — 5 SME sub-agents (Network, Data, Security, Finance, Legal) and 1 **Impact Manager orchestrator** using Microsoft Agent Framework; each sub-agent has domain-specific HMRC TIIN instructions and may respond with an estimate **or** a clarifying question
- `services/group_chat.py` — `GroupChatBuilder` orchestration with `orchestrator_agent` pattern; streams sub-agent responses via WebSocket callbacks; the orchestrator collects clarifying questions, surfaces them to the user, then aggregates final responses into **one or more options** (cost + duration)
- `services/estimation_agent.py` — `EstimationAgent` class with 14 `HISTORICAL_DATA` records based on real HMRC policies; acts as the **knowledge-base lookup**: produces a quick rule-based estimate from similar past assessments before (or instead of) invoking the full multi-agent flow
- `models/assessment.py` — Pydantic models; `AssessmentCategory` is a `str, Enum`; `Assessment` auto-generates `id` (UUID) and timestamps via `Field(default_factory=...)`
- `data/sample_assessments.json` — 12 sample HMRC-style assessment requests with known costs, used both for seeding and as the historical corpus for similarity lookup

**Frontend** (`frontend/src/`): React SPA with Vite:
- `api/client.ts` — Axios client; all API calls go through here, base URL from `VITE_API_URL` env var
- `components/ChatPanel.tsx` — WebSocket-based group chat UI; displays messages from 5 SME sub-agents + Impact Manager orchestrator with author-coloured labels; supports user input so the user can answer clarifying questions raised by sub-agents
- `components/` — `AssessmentForm` (create / describe change), `AssessmentList` (card grid), `CostEstimate` (detail panel with TIIN breakdown and one-or-more option summaries from the orchestrator)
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
- Multi-agent chat uses Microsoft Agent Framework (`agent-framework` package) with `GroupChatBuilder` and `orchestrator_agent` pattern; the orchestrator owns the clarification loop and final aggregation into options
- Agent instructions are defined as module-level string constants in `agents/definitions.py`; sub-agent prompts must explicitly allow the agent to **either** return an estimate **or** ask a clarifying question
- The orchestrator should consult `EstimationAgent` (KB lookup) **before** spinning up the sub-agent group chat; if a confident similar match exists, return that as a quick guide and let the user opt in to a full assessment
- WebSocket protocol: client sends `{"type": "start"}` to begin chat, `{"type": "message", "content": "..."}` for user input (including answers to clarifying questions); server sends `{"role": "agent"|"system", "author": "...", "content": "..."}`
- Use `python -m uvicorn` (not bare `uvicorn`) to ensure correct Python environment
- Bicep modules use `@description` decorators on all parameters
