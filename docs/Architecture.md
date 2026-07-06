# System Architecture

This document describes the high-level system architecture of the AgriSahayak repository.

## Components Layout

AgriSahayak is split into three main architecture layers:
1. **Presentation Layer (Streamlit Frontend):** A responsive, web-based farmer dashboard supporting file uploads, charts, forms, and translations.
2. **Application Layer (FastAPI Backend):** REST endpoints that receive requests, invoke the database repository, and coordinate multi-agent workflows.
3. **Domain Layer (Google ADK Agents & Tools):** Independent, task-specific AI agents that call agricultural tools to perform calculations, forecasts, translations, and disease diagnostics.

```
+--------------------------------------------------------+
|                   Streamlit Frontend                   |
|  - Dashboard   - Crop Doctor  - Soil   - Advisor Chat  |
+---------------------------+----------------------------+
                            | HTTP / CORS
                            v
+--------------------------------------------------------+
|                    FastAPI Backend                     |
|  - Main Server   - REST API Routes  - Report Generator |
+---------------------------+----------------------------+
                            | Coordinates
                            v
+--------------------------------------------------------+
|              Google ADK Workflow Orchestrator          |
|  - Intent Detection   - Task Planner  - Agent Router   |
|  - Parallel Exec      - Memory        - Synthesizer    |
+----+----------------------+-----------------------+----+
     |                      |                       |
     v                      v                       v
+---------+            +---------+             +---------+
| Weather |            | Disease |             | Market  |
|  Agent  |            |  Agent  |             |  Agent  |
+---------+            +---------+             +---------+
```

---

## Clean Architecture & SOLID Principles

We adhere strictly to SOLID software engineering principles to make the codebase maintainable and extensible:

- **Single Responsibility Principle (SRP):** Each agent focuses on a single agricultural area (e.g. `WeatherAgent` does not evaluate market prices or recommend fertilizer, keeping prompts and tools decoupled).
- **Open/Closed Principle (OCP):** New crops can be added to the yield multipliers or disease classifiers by updating settings tables without altering agent orchestration code.
- **Liskov Substitution Principle (LSP):** Base classes like `BaseAgent` define standardized signatures, ensuring that sub-agents can be invoked interchangeably by the runner.
- **Interface Segregation Principle (ISP):** The database layers separate client queries from internal operations via the `IRepository` abstraction contract.
- **Dependency Inversion Principle (DIP):** The orchestrator depends on the abstract `IRepository` interface. The actual database implementation (SQLite or PostgreSQL) is injected dynamically on startup.

---

## Database Layer

The database uses SQLAlchemy to implement the Repository Pattern:
- **`IRepository` interface:** Outlines contract methods for chats, disease detections, market caches, and yield logs.
- **`SqliteRepository`:** Implements `IRepository` targets for SQLite querying.
- Database models (`ConversationHistory`, `DiseaseDetectionLog`, etc.) are isolated from the business logic.

---

## Security Configuration

- **API Keys Environment:** All sensitive secrets are read from the environment or `.env` templates via `Pydantic Settings`.
- **CORS Configuration:** Backend routes specify strict CORS origin restrictions to prevent unauthorized cross-site requests.
- **Data Validation:** FastAPI route request models validate field types and limits before execution.
- **Rate Limiting Configuration:** Rate-limiting parameters are defined per route to secure the API against abuse.
