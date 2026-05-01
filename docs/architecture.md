# Architecture

## System Overview

```mermaid
graph TD
    User([User]) -->|Describes change| FE[React Frontend]
    FE -->|REST + WebSocket| BE[FastAPI Backend]
    BE --> IA[Impact Assessment Agent<br/>Orchestrator]

    IA -->|1. Lookup similar| KB[(Past Assessments<br/>Knowledge Base)]
    IA -->|2. Consult experts| Infra[Infra Agent]
    IA --> Sec[Security Agent]
    IA --> Data[Data Agent]
    IA --> Fin[Finance Agent]
    IA --> Legal[Legal Agent]

    IA -->|3. Clarifying questions| User
    IA -->|4. Options + estimate| User

    BE -->|Persist| DB[(Cosmos DB)]

    subgraph Azure Container Apps
        FE
        BE
    end
    subgraph Sub-Agents
        Infra
        Sec
        Data
        Fin
        Legal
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
flowchart TD
    A[Receive change description] --> B{Search past<br/>assessments}
    B -->|Similar match found| C[Return past assessment<br/>as quick guide]
    C --> D{User wants<br/>full assessment?}
    D -->|No| Z[Done – return quick estimate]
    D -->|Yes| E

    B -->|No similar match| E[Dispatch to sub-agents<br/>Infra, Security, Data, Finance, Legal]
    E --> F[Collect sub-agent feedback]
    F --> G{Any clarifying<br/>questions?}
    G -->|Yes| H[Prompt user for answers]
    H --> E
    G -->|No| I[Aggregate estimates &<br/>generate 1+ options]
    I --> J[Summarise cost & duration<br/>per option]
    J --> Z2[Return options to user]
```

1. **Search past assessments** – The agent first queries the historical knowledge base for similar requests. If a close match is found, the past result is returned as a quick guide; the user can still opt in to a full assessment.
2. **Dispatch to sub-agents** – For a full assessment, the orchestrator consults specialist agents (Infra, Security, Data, Finance, Legal) in parallel.
3. **Clarification loop** – Each sub-agent may respond with either an estimate or a clarifying question. Questions are surfaced back to the user, and the loop repeats until all sub-agents have produced estimates.
4. **Summarise options** – The agent aggregates feedback into one or more proposed options, each with cost and duration, and returns them to the user.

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
    participant IA as Impact Assessment Agent
    participant KB as Past Assessments KB
    participant Subs as Sub-Agents<br/>(Infra, Security, Data, Finance, Legal)
    participant DB as Cosmos DB

    U->>FE: Describe proposed change
    FE->>API: POST /api/assessments
    API->>IA: Run assessment
    IA->>KB: Search for similar past assessments
    KB-->>IA: Matching records (if any)

    alt Similar past assessment found
        IA-->>API: Quick estimate from past data
        API-->>FE: Past assessment as guide + option for full assessment
        FE-->>U: Show quick result and offer full assessment
        U->>FE: (Optional) request full assessment
        FE->>API: Continue with full flow
        API->>IA: Run full assessment
    end

    IA->>Subs: Dispatch change description to each sub-agent
    Subs-->>IA: Estimates and/or clarifying questions

    loop While clarifying questions remain
        IA->>FE: Forward questions
        FE->>U: Prompt for clarification
        U->>FE: Provide answers
        FE->>API: Send answers
        API->>IA: Forward answers
        IA->>Subs: Re-dispatch with clarifications
        Subs-->>IA: Updated responses
    end

    IA->>IA: Aggregate into 1+ options (cost, duration)
    IA->>DB: Persist assessment + options
    IA-->>API: Summary with options
    API-->>FE: Assessment response
    FE-->>U: Display options and recommendation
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
