# Impact Assessment Agent

An agent that takes impact assessment requests and estimates costs based on historical data. It analyzes project parameters, matches them against past assessments, and produces cost estimates adjusted for complexity.

## Architecture Overview

| Component | Technology |
|-----------|------------|
| Backend | Python 3.11 / FastAPI |
| Frontend | React (Vite) |
| Hosting | Azure Container Apps |
| Database | Azure Cosmos DB |
| IaC | Bicep / azd |

## Prerequisites

- Python 3.11+
- Node.js 18+
- Docker & Docker Compose
- Azure CLI (`az`)
- Azure Developer CLI (`azd`)

## Quick Start

### Full stack (Docker Compose)

```bash
docker-compose up
```

The frontend is served at `http://localhost:5173` and the backend API at `http://localhost:8000`.

### Backend only

```bash
cd backend
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

### Frontend only

```bash
cd frontend
npm install
npm run dev
```

## Testing

### Backend

```bash
cd backend
pytest
```

Run a single test:

```bash
pytest app/tests/test_assessments.py::test_health_check -v
```

### Frontend

```bash
cd frontend
npm test
```

Run a single test:

```bash
npx vitest run src/__tests__/App.test.tsx
```

## Linting

### Backend

```bash
cd backend
ruff check .
```

Auto-fix:

```bash
ruff check --fix .
```

### Frontend

```bash
cd frontend
npm run lint
```

## Deploy to Azure

```bash
azd auth login
azd up
```

`azd up` provisions all Azure resources (Container Apps, Cosmos DB, Container Registry) and deploys both the backend and frontend.

## Project Structure

```
backend/        # FastAPI application (API, services, models)
frontend/       # React single-page application
infra/          # Bicep templates and azd infrastructure
docs/           # Architecture and API documentation
docker-compose.yaml
```

## License

This project is licensed under the [MIT License](LICENSE).
