# Google ADK Multi-Agent Workflow Orchestration

This document describes the task planning and agent execution workflow used in AgriSahayak, inspired by Google Agent Development Kit (ADK) workflow primitives.

## Coordination Lifecycle

When a farmer submits a query (e.g. *"Will it rain tomorrow and what fertilizer should I use for my cotton field?"*), the orchestrator triggers the following pipeline steps:

```
[User Input]
     |
     v
1. [Retrieve Conversation Memory] (Query database for last N exchanges)
     |
     v
2. [Master Agent - Intent & Planner] (Determine topics: weather, fertilizer)
     |
     v
3. [Agent Router] (Sort agents. Identify dependencies: weather runs first)
     |
     v
4. [Parallel / Sequential Execution]
    ├─> A. Weather Agent (fetches forecast coordinates -> rain probability: 80%)
    │                      |
    │                      +--- (Propagates rain alert) --->
    │                                                      |
    └─> B. Fertilizer Agent (computes NPK recommendations + rain wash-off warning)
     |
     v
5. [Log Outputs] (Store metrics and predictions in SQLite logs)
     |
     v
6. [Response Synthesizer] (Combines weather report + fertilizer advisory)
     |
     v
7. [Translation Agent] (Translates consolidation to Hindi/Tamil/etc.)
     |
     v
[Unified Multilingual Response]
```

---

## Workflow Steps in Detail

### 1. Intent Detection & Task Planning
The **Master Agent** evaluates the user's natural language input. It:
- Classifies the user's primary goal (e.g. crop diagnosis, yield prediction, or weather).
- Identifies which specialized sub-agents must be invoked.
- Extracts entities (such as crop name, location, area size, soil types, NPK readings).

### 2. Execution Routing & Dependency Resolution
The orchestrator orders agent calls based on dependencies:
- **Weather Details Dependency:** The `FertilizerRecommendationAgent` needs weather outputs to issue warnings against applying nutrients before heavy rains. The `YieldPredictionAgent` needs temperature and rainfall averages to project accurate crop growth outputs.
- Thus, the orchestrator executes the `WeatherAgent` first. The results are injected as input parameters into the subsequent agents.
- **Parallel Dispatching:** Independent sub-agents (e.g., `MarketIntelligenceAgent` and `CropDiseaseAgent`) run concurrently to minimize response latency.

### 3. Response Aggregation & Final Synthesizer
The output payloads of all active agents are collected into a payload registry. The **Response Synthesizer Agent** consolidates these text strings, tables, and warnings into a single, cohesive, respectful farm advisory report.

### 4. Language Selector Translation
Finally, the **Translation Agent** receives the consolidated report and converts it into the farmer's target language (if other than English), translating all terminology accurately.
