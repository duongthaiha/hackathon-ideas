# Architecture

## System Overview

```mermaid
graph TD
    User([User]) -->|HTTPS| FE[React Frontend]
    FE -->|REST API| BE[FastAPI Backend]
    BE -->|Read/Write| DB[(Cosmos DB)]
    BE -->|Runs| Agent[EstimationAgent]
    Agent -->|Queries| DB

    subgraph Azure Container Apps
        FE
        BE
    end
```

## Components

### Backend – FastAPI

The backend follows a **routers → services → models** layered pattern:

| Layer | Responsibility |
|-------|----------------|
| **Routers** | Define HTTP endpoints, validate requests, return responses. |
| **Services** | Contain business logic – orchestrate the EstimationAgent, persist assessments. |
| **Models** | Pydantic schemas for request/response validation and Cosmos DB documents. |

```
backend/
  app/
    main.py          # FastAPI app entry-point
    routers/         # Endpoint definitions
    services/        # Business logic & agent orchestration
    models/          # Pydantic schemas
    tests/           # pytest test suite
```

### EstimationAgent

The EstimationAgent is the core intelligence of the application. It estimates the cost of an impact assessment using historical data.

**How it works:**

```mermaid
flowchart LR
    A[Receive Request] --> B[Filter Historical Data by Category]
    B --> C[Average Historical Costs]
    C --> D[Apply Complexity Adjustment]
    D --> E[Return Estimate]
```

1. **Filter by category** – The agent retrieves past assessments that share the same category as the incoming request.
2. **Average historical costs** – It computes the mean cost across the matching historical records.
3. **Apply complexity adjustment** – A multiplier is applied based on the complexity level of the new request (e.g., `low = 0.75`, `medium = 1.0`, `high = 1.5`).

The result is a cost estimate with a confidence score derived from the number of matching historical records.

### Frontend – React SPA

The frontend is a React single-page application built with Vite.

```mermaid
graph TD
    App[App] --> Dashboard[Dashboard]
    App --> Form[AssessmentForm]
    App --> Detail[AssessmentDetail]
    Dashboard --> List[AssessmentList]
    Detail --> Estimate[EstimateView]
```

Key views:

- **Dashboard** – Lists existing assessments with status and estimated cost.
- **AssessmentForm** – Collects project details (title, category, complexity) and submits a new assessment.
- **AssessmentDetail** – Shows full assessment details and the cost estimate breakdown.

## Data Flow

```mermaid
sequenceDiagram
    participant U as User
    participant FE as Frontend
    participant API as FastAPI
    participant Agent as EstimationAgent
    participant DB as Cosmos DB

    U->>FE: Submit assessment request
    FE->>API: POST /api/assessments
    API->>DB: Store assessment
    API->>Agent: Run estimation
    Agent->>DB: Query historical assessments
    DB-->>Agent: Historical records
    Agent-->>API: Cost estimate
    API->>DB: Update assessment with estimate
    API-->>FE: Assessment + estimate response
    FE-->>U: Display results
```

## Azure Infrastructure

All infrastructure is defined in Bicep templates under `infra/` and deployed via `azd up`.

```mermaid
graph TD
    subgraph Azure
        ACR[Azure Container Registry]
        subgraph Container Apps Environment
            BE[Backend Container App]
            FE[Frontend Container App]
        end
        DB[(Cosmos DB Account)]
    end

    ACR -->|Image pull| BE
    ACR -->|Image pull| FE
    BE -->|Connection string| DB
```

| Resource | Purpose |
|----------|---------|
| **Azure Container Apps** | Hosts the backend and frontend as containerised services with auto-scaling. |
| **Azure Cosmos DB** | Stores assessments and historical cost data. |
| **Azure Container Registry** | Stores Docker images built during deployment. |

## Current Limitations

- The EstimationAgent uses simple averaging and a fixed complexity multiplier. Estimates may be inaccurate for categories with few historical records.
- No authentication or authorization is implemented.
- The agent does not use natural language understanding; it relies on structured input fields.

## Future Enhancements

- **LLM-powered agent** – Replace or augment the rule-based EstimationAgent with a large language model for richer analysis and natural-language explanations of estimates.
- **Azure OpenAI integration** – Use Azure OpenAI Service to enable conversational assessment intake and smarter cost modelling.
- **Confidence intervals** – Provide a range (low/high) instead of a single point estimate.
- **User authentication** – Add Entra ID (Azure AD) authentication to protect endpoints and track assessments per user.
