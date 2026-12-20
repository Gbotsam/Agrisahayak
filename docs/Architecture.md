# System Architecture

This document describes the high-level system architecture of the AgriSahayak open-source backend and MCP server.

## Components Layout

AgriSahayak is structured into decoupled layers:
1. **Interface Layer (FastAPI REST API & MCP Server):**
   - REST endpoints (`/docs` Swagger UI) consumed by web/mobile apps, Leaflet map clients, or Rasa custom actions.
   - `mcp_server.py` exposing agricultural tools over JSON-RPC stdio for external LLM hosts.
2. **Orchestration Layer (Google ADK Pattern + Optional Rasa NLU):**
   - `MasterAgent` (or Rasa NLU `/model/parse` when `CHAT_PROVIDER=rasa`) classifies intent and extracts crop/location/soil entities.
   - `WorkflowOrchestrator` runs Stage 1 independent agents concurrently (`weather`, `market`, `crop_disease`, `government_schemes`), then Stage 2 weather-dependent tools (`fertilizer`, `yield`), and aggregates results via `ResponseSynthesizer` and `TranslationAgent` (IndicTrans2 or Gemini).
3. **Domain & Data Layer:**
   - Isolated `agents/`, `tools/` (OpenWeather, OpenStreetMap Nominatim + Leaflet metadata, IndicTrans2, Mandi, Yield, NPK, Schemes), and `models/` (`DiseaseClassifier`).
   - `IRepository` + `SqliteRepository` via SQLAlchemy for pluggable SQLite/PostgreSQL persistence.

```
+--------------------------------------------------------+
|  External Clients (Web/Mobile, Leaflet, Rasa, MCP Host)|
+---------------------------+----------------------------+
                            | HTTP / JSON-RPC
                            v
+--------------------------------------------------------+
|             FastAPI Backend & MCP Server               |
|  - /chat  - /predict-disease  - /weather  - /map-config|
|  - /fertilizer  - /yield  - /market  - /schemes        |
|  - /translate  - /report  - mcp_server.py              |
+---------------------------+----------------------------+
                            | Coordinates
                            v
+--------------------------------------------------------+
|            WorkflowOrchestrator (ADK Pattern)          |
|  - Intent Detection (Gemini / Rasa NLU)                |
|  - Stage 1 Parallel Exec -> Stage 2 Dependent Exec     |
|  - Memory -> Synthesizer -> IndicTrans2 / Gemini       |
+--------------------------------------------------------+
```

---

## Clean Architecture & SOLID Principles

- **Single Responsibility Principle (SRP):** Each agent and tool handles one agricultural domain.
- **Open/Closed Principle (OCP):** New crops, schemes, or translation/map/chat providers can be plugged in via config without modifying orchestrator logic.
- **Liskov Substitution Principle (LSP):** `BaseAgent` defines a unified interface for all specialized agents.
- **Interface Segregation Principle (ISP) & Dependency Inversion (DIP):** `WorkflowOrchestrator` and routes depend on `IRepository` abstractions rather than raw SQLite queries.

---

## Security Configuration

- **Secrets via `.env`:** Loaded through `pydantic-settings` (`configs/config.py`) and excluded via `.gitignore`.
- **Upload Validation:** `/predict-disease` validates MIME types (`image/jpeg`, `image/png`, `image/webp`), enforces a 5 MB upload cap, and sanitizes filenames.
- **CORS Configuration:** Configurable via `CORS_ORIGINS` with safe `allow_credentials` handling.
- **Safe Report Generation:** XML/HTML escaping (`xml_escape`) prevents ReportLab crashes on special characters in chat histories.
