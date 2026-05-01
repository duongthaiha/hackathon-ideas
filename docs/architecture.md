# Architecture

## System Overview

```mermaid
graph TD
    User([User]) -->|Chat in Teams| Teams[Microsoft Teams Client]
    Teams -->|Bot Framework / Teams AI| IA[Impact Assessment Agent<br/>Orchestrator<br/>Azure AI Foundry / App Service]

    IA -->|1. Lookup similar| KB[(Knowledge Sources)]
    KB --> SP[SharePoint<br/>Past assessments & docs]
    KB --> SN[ServiceNow<br/>Change & incident records]
    KB --> Clarity[Clarity<br/>Portfolio & project data]
    KB --> Jira[Jira<br/>Delivery tickets & estimates]
    KB --> Files[Files<br/>Azure Blob / OneDrive]

    IA -->|2. Consult experts| Infra[Infra Agent]
    IA --> Sec[Security Agent]
    IA --> Data[Data Agent]
    IA --> Fin[Finance Agent]
    IA --> Legal[Legal Agent]

    IA -->|3. Clarifying questions| Teams
    IA -->|4. Options + estimate| Teams

    subgraph Azure AI Foundry / App Service
        IA
        Infra
        Sec
        Data
        Fin
        Legal
    end

    subgraph Data Sources
        SP
        SN
        Clarity
        Jira
        Files
    end
```

## Components

### Client – Microsoft Teams

The user interacts with the system entirely through the **Microsoft Teams** client. A Teams app (built with the Bot Framework / Teams AI Library) acts as the front-door:

- **Conversational intake** – User describes a proposed change in a Teams chat.
- **Adaptive Cards** – Used to render clarifying questions, option summaries, and confirmation prompts.
- **Single sign-on** – Entra ID identity is passed through to the agent for authorisation against SharePoint, ServiceNow, Clarity, and Jira.

No custom web frontend is required; Teams is the only end-user UI.

### Impact Assessment Agent (Orchestrator)

The orchestrator is hosted in **Azure AI Foundry** (preferred) or **Azure App Service** as a fallback. It owns the end-to-end flow: intake → knowledge-base lookup → sub-agent consultation → clarification loop → option summary.

```
agent/
  orchestrator/      # Impact Assessment Agent (Foundry / App Service)
  sub_agents/        # Infra, Security, Data, Finance, Legal
  connectors/        # SharePoint, ServiceNow, Clarity, Jira, Files
  prompts/           # Agent instructions
```

**How it works:**

```mermaid
flowchart TD
    A[Receive change description<br/>via Teams] --> B{Search past<br/>assessments<br/>SharePoint · ServiceNow ·<br/>Clarity · Jira · Files}
    B -->|Similar match found| C[Return past assessment<br/>as quick guide]
    C --> D{User wants<br/>full assessment?}
    D -->|No| Z[Done – return quick estimate]
    D -->|Yes| E

    B -->|No similar match| E[Dispatch to sub-agents<br/>Infra, Security, Data, Finance, Legal]
    E --> F[Collect sub-agent feedback]
    F --> G{Any clarifying<br/>questions?}
    G -->|Yes| H[Prompt user in Teams<br/>for answers]
    H --> E
    G -->|No| I[Aggregate estimates &<br/>generate 1+ options]
    I --> J[Summarise cost & duration<br/>per option]
    J --> Z2[Return options to user in Teams]
```

1. **Search past assessments** – The orchestrator queries the connected knowledge sources (SharePoint, ServiceNow, Clarity, Jira, Files) for similar requests. If a close match is found, the past result is returned as a quick guide; the user can still opt in to a full assessment.
2. **Dispatch to sub-agents** – For a full assessment, the orchestrator consults specialist agents (Infra, Security, Data, Finance, Legal) in parallel.
3. **Clarification loop** – Each sub-agent may respond with either an estimate or a clarifying question. Questions are surfaced back to the user in Teams, and the loop repeats until all sub-agents have produced estimates.
4. **Summarise options** – The orchestrator aggregates feedback into one or more proposed options, each with cost and duration, and returns them to the user as an Adaptive Card in Teams.

### Sub-Agents

Each sub-agent is a domain expert deployed alongside the orchestrator in Foundry / App Service:

| Sub-Agent | Responsibility |
|-----------|----------------|
| **Infra** | Network, compute, hosting impact and capacity. |
| **Security** | Threat model, controls, compliance posture. |
| **Data** | Data classification, storage, retention, lineage. |
| **Finance** | Cost modelling, budgets, contingency. |
| **Legal** | Regulatory, contractual, privacy implications. |

Each sub-agent may either return an estimate **or** request clarification from the user via the orchestrator.

### Agent Workflow in Azure AI Foundry

The orchestrator and sub-agents are deployed as **Azure AI Foundry Agents**. The orchestrator is wired up using the **Connected Agents** pattern: each sub-agent is registered as a tool the orchestrator can call. Foundry handles model hosting, threading, tool invocation, and tracing.

```mermaid
flowchart TB
    subgraph Foundry[Azure AI Foundry Project]
        direction TB

        subgraph Orchestrator[Impact Assessment Orchestrator Agent]
            direction TB
            O1[Intake & intent<br/>extract change description]
            O2[Retrieve KB context<br/>via AI Search tool]
            O3{Strong<br/>match?}
            O4[Quick-guide response<br/>+ offer full assessment]
            O5[Plan sub-agent fan-out]
            O6[Invoke connected agents<br/>in parallel]
            O7[Reduce responses<br/>questions vs estimates]
            O8{Outstanding<br/>questions?}
            O9[Render Adaptive Card<br/>question to Teams]
            O10[Aggregate estimates<br/>generate 1+ options]
            O11[Persist + reply to Teams]

            O1 --> O2 --> O3
            O3 -->|Yes| O4 --> O5
            O3 -->|No| O5
            O5 --> O6 --> O7 --> O8
            O8 -->|Yes| O9 --> O6
            O8 -->|No| O10 --> O11
        end

        subgraph SubAgents[Connected Sub-Agents]
            direction TB
            SA1[Infra Agent]
            SA2[Security Agent]
            SA3[Data Agent]
            SA4[Finance Agent]
            SA5[Legal Agent]
        end

        Tools[Foundry Tools<br/>AI Search · SharePoint ·<br/>ServiceNow · Clarity ·<br/>Jira · File Search]
        Trace[Tracing & Evals<br/>Foundry Observability]
    end

    O2 -.uses.-> Tools
    O6 -.connected agent calls.-> SA1
    O6 -.connected agent calls.-> SA2
    O6 -.connected agent calls.-> SA3
    O6 -.connected agent calls.-> SA4
    O6 -.connected agent calls.-> SA5
    SA1 -.uses.-> Tools
    SA2 -.uses.-> Tools
    SA3 -.uses.-> Tools
    SA4 -.uses.-> Tools
    SA5 -.uses.-> Tools
    Orchestrator -.spans.-> Trace
    SubAgents -.spans.-> Trace
```

#### Orchestrator workflow steps

1. **Intake & intent** — Parse the Teams message into a structured change request (title, scope, drivers, constraints).
2. **Retrieve KB context** — Call the AI Search tool to pull the top-N similar past assessments across SharePoint, ServiceNow, Clarity, Jira, and Files. Score similarity.
3. **Quick-guide branch** — If similarity is above the confidence threshold, reply with the past result as an Adaptive Card and offer the user a *Run full assessment* action. Continue only if requested.
4. **Plan & fan out** — Build a per-sub-agent brief (the change description, KB citations, and any user clarifications collected so far) and invoke the five connected agents **in parallel**.
5. **Reduce** — Collect responses. Each is tagged either `estimate` or `question`.
6. **Clarification loop** — If any sub-agent returned `question`, render a single consolidated Adaptive Card to Teams asking the user for answers, then re-fan-out only to the agents that still need input. Repeat until all sub-agents return `estimate`.
7. **Aggregate options** — Combine sub-agent estimates into one or more delivery options (e.g., *Minimal*, *Recommended*, *Strategic*) with rolled-up cost and duration plus a 15% risk contingency.
8. **Persist & reply** — Write the final assessment back to SharePoint and respond in Teams with an Adaptive Card summarising the options.

#### Sub-agent workflow

Every sub-agent follows the same internal pattern, with domain-specific prompts and tools:

```mermaid
flowchart LR
    SI[Receive brief<br/>from orchestrator] --> SR[Retrieve domain context<br/>AI Search · SharePoint ·<br/>ServiceNow · Clarity ·<br/>Jira · Files]
    SR --> SE[Reason over change<br/>+ retrieved evidence]
    SE --> SD{Enough<br/>information?}
    SD -->|No| SQ[Return clarifying question<br/>type=question]
    SD -->|Yes| SS[Return estimate<br/>cost · duration · risks · citations<br/>type=estimate]
```

| Step | Detail |
|------|--------|
| **Receive brief** | Orchestrator passes the change description, prior clarifications, and KB citations as a structured input. |
| **Retrieve domain context** | Sub-agent uses Foundry tools scoped to its domain (e.g., Security agent searches policy documents in SharePoint and prior security review tickets in ServiceNow; Finance agent pulls portfolio and forecast data from Clarity; Infra agent inspects delivery tickets and prior estimates in Jira). |
| **Reason** | Produces structured output following a JSON schema enforced by the agent definition. |
| **Decide** | If any required input is missing, return `type=question`; otherwise return `type=estimate` with cost (GBP), duration, risks, assumptions, and citations to the source documents. |

#### Foundry-specific conventions

- **Connected Agents pattern** — Sub-agents are registered as tools on the orchestrator agent; the orchestrator's planner decides when to call each.
- **Threads** — One Foundry thread per Teams conversation. Clarification answers append messages to the same thread so context is preserved across loop iterations.
- **Tools per agent** — All agents share the AI Search tool; SharePoint, ServiceNow, Clarity, Jira, and File Search tools are attached based on relevance to the agent's domain.
- **Structured output** — Sub-agents emit JSON conforming to a shared `SubAgentResponse` schema (`type`, `question?`, `estimate?`) so the orchestrator can deterministically reduce responses.
- **Observability** — Foundry Tracing captures every tool call, sub-agent invocation, and token usage; evaluations run nightly against a golden set of past assessments.

### Knowledge Sources

The orchestrator pulls historical context from five primary sources via dedicated connectors:

| Source | Content |
|--------|---------|
| **SharePoint** | Past Impact Assessment documents, TIIN write-ups, policy guidance. |
| **ServiceNow** | Change requests, incidents, problem records, prior estimation tickets. |
| **Clarity** | Portfolio, programme, and project data — investments, forecasts, resource plans, prior project actuals. |
| **Jira** | Delivery tickets, epics, story-point estimates, sprint history, prior team velocity for similar work. |
| **Files** | Free-form supporting documents in Azure Blob Storage / OneDrive (spreadsheets, PDFs, design docs). |

Connectors authenticate via Entra ID (delegated for SharePoint/OneDrive), OAuth/API key for ServiceNow, Jira, and Clarity, and surface results through a unified retrieval layer (e.g., Azure AI Search index built over all five sources).

## Data Flow

```mermaid
sequenceDiagram
    participant U as User
    participant T as Microsoft Teams
    participant IA as Impact Assessment Agent<br/>(Foundry / App Service)
    participant SP as SharePoint
    participant SN as ServiceNow
    participant C as Clarity
    participant J as Jira
    participant F as Files
    participant Subs as Sub-Agents<br/>(Infra, Security, Data, Finance, Legal)

    U->>T: Describe proposed change
    T->>IA: Forward message (Bot Framework)
    IA->>SP: Search past assessments
    IA->>SN: Search related change records
    IA->>C: Search portfolio / project history
    IA->>J: Search delivery tickets & estimates
    IA->>F: Search supporting documents
    SP-->>IA: Matching assessments
    SN-->>IA: Matching change records
    C-->>IA: Matching projects / forecasts
    J-->>IA: Matching tickets / velocity
    F-->>IA: Matching files

    alt Similar past assessment found
        IA-->>T: Quick estimate + offer full assessment (Adaptive Card)
        T-->>U: Show quick result
        U->>T: (Optional) request full assessment
        T->>IA: Continue with full flow
    end

    IA->>Subs: Dispatch change description to each sub-agent
    Subs-->>IA: Estimates and/or clarifying questions

    loop While clarifying questions remain
        IA->>T: Forward questions (Adaptive Card)
        T->>U: Prompt for clarification
        U->>T: Provide answers
        T->>IA: Send answers
        IA->>Subs: Re-dispatch with clarifications
        Subs-->>IA: Updated responses
    end

    IA->>IA: Aggregate into 1+ options (cost, duration)
    IA->>SP: Persist final assessment record
    IA-->>T: Summary with options (Adaptive Card)
    T-->>U: Display options and recommendation
```

## Azure Infrastructure

All infrastructure is defined in Bicep templates under `infra/` and deployed via `azd up`.

```mermaid
graph TD
    subgraph Azure
        Foundry[Azure AI Foundry<br/>Orchestrator + Sub-Agents]
        AppSvc[Azure App Service<br/>Optional host / Bot endpoint]
        Search[Azure AI Search<br/>Unified retrieval index]
        KV[Key Vault<br/>Secrets & connector creds]
        AI[Application Insights]
    end

    subgraph Data Sources
        SP[SharePoint Online]
        SN[ServiceNow]
        Clarity[Clarity]
        Jira[Jira]
        Files[Azure Blob / OneDrive Files]
    end

    Teams[Microsoft Teams Client] -->|Bot Framework| AppSvc
    AppSvc --> Foundry
    Foundry --> Search
    Search --> SP
    Search --> SN
    Search --> Clarity
    Search --> Jira
    Search --> Files
    Foundry --> KV
    AppSvc --> AI
    Foundry --> AI
```

| Resource | Purpose |
|----------|---------|
| **Microsoft Teams** | End-user client; the only UI for the system. |
| **Azure AI Foundry** | Hosts the Impact Assessment orchestrator and sub-agents as managed agents. |
| **Azure App Service** | Hosts the Teams bot endpoint and (optionally) the agents when not using Foundry. |
| **Azure AI Search** | Unified retrieval index over SharePoint, ServiceNow, Clarity, Jira, and Files for similarity lookup. |
| **SharePoint Online** | Source of past assessment documents and policy guidance. |
| **ServiceNow** | Source of change requests, incidents, and prior estimation tickets. |
| **Clarity** | Source of portfolio, programme, and project data — investments, forecasts, resource plans, prior actuals. |
| **Jira** | Source of delivery tickets, epics, story-point estimates, sprint history, and team velocity. |
| **Azure Blob / OneDrive** | Free-form supporting files referenced by assessments. |
| **Azure Key Vault** | Stores connector credentials (ServiceNow OAuth, Jira API tokens, Clarity API keys). |
| **Application Insights** | Telemetry for Teams bot and agent runs. |

## Current Limitations

- Quick-match scoring across SharePoint / ServiceNow / Clarity / Jira / Files is heuristic and may miss semantically similar requests.
- Cross-source authorisation: a user may be authorised to chat with the agent but not to read every retrieved document; the agent must respect source-level ACLs.
- Sub-agent estimates rely on prompt-engineered domain knowledge augmented with retrieved evidence — they are not a substitute for human expert review on novel changes.

## Future Enhancements

- **Tighter Foundry integration** – Move all sub-agents to Azure AI Foundry agents with managed tools and evaluations.
- **Live data tools** – Give Finance and Infra sub-agents real-time access to billing and capacity APIs.
- **Confidence intervals** – Provide a range (low/high) for cost and duration on each option.
- **Proactive Teams notifications** – Notify users in Teams when long-running sub-agent work completes.
- **Entra ID delegated auth end-to-end** – Use on-behalf-of flow so every SharePoint, ServiceNow, Clarity, and Jira query runs as the requesting user.
