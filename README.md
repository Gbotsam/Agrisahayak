<<<<<<< HEAD

# AgriSahayak: An Agentic AI Farmer Assistant for Smart Agriculture

AgriSahayak is a production-ready, multilingual agentic AI assistant designed to help farmers make data-driven decisions. Coordinated through Google Agent Development Kit (ADK) workflow primitives, the system connects multiple specialized, isolated AI sub-agents to provide real-time agricultural advisories.

## Key Features

- **Multilingual UI & Advice:** Seamless support for English and 12 major Indian languages (Hindi, Assamese, Bengali, Tamil, Telugu, Kannada, Malayalam, Marathi, Punjabi, Gujarati, Odia, Urdu).
- **Crop Disease Diagnosis (Crop Doctor):** Real-time leaf disease diagnosis via photo upload, identifying symptoms, causes, prevention, and pesticide/organic treatment suggestions.
- **Smart Fertilizer Advisor:** Calculates nutrient deficits (NPK) from soil tests and issues warnings to delay fertilization if rain is forecasted.
- **Yield Prediction:** Calculates estimated harvest (Metric Tons) using acreage, average seasonal temperature, rainfall inputs, and soil profiles.
- **Market & Mandi Price Index:** Tracks local mandi prices, displays historical trends, predicts next-month rates, and advises on optimal selling windows.
- **Government Benefit Locator:** Search directory explaining eligibility, benefits, documents, and application steps for national schemes (PM-KISAN, PMFBY, KCC, Soil Health Card, PM-KUSUM).
- **Advisory Report Generator:** Compiles farmer advisory histories into downloadable PDF, CSV, or JSON records.
- **Model Context Protocol (MCP) Support:** Complies with Model Context Protocol standards, allowing external LLM clients to access all custom agricultural tools over standard I/O JSON-RPC.

---

## System Architecture

```mermaid
graph TD
    Client[Streamlit / API Client] -->|HTTP Request| API[FastAPI Backend]
    API -->|Session Query| Orchestrator[WorkflowOrchestrator]
  
    subgraph Google ADK Workflow Engine
        Orchestrator -->|1. Detect Intent| Master[MasterAgent]
        Master -->|2. Generate Plan| Routing[Agent Router]
        Routing -->|3. Parallel Execution| Exec[Execution Graph]
      
        Exec --> Weather[WeatherAgent]
        Exec --> Disease[CropDiseaseAgent]
        Exec --> Yield[YieldPredictionAgent]
        Exec --> Market[MarketIntelligenceAgent]
        Exec --> Fertilizer[FertilizerRecommendationAgent]
        Exec --> Schemes[GovernmentSchemeAgent]
      
        Weather -.->|Passes rain forecast| Fertilizer
        Weather -.->|Passes temperature| Yield
      
        Exec -->|4. Collate Logs| Synthesizer[ResponseSynthesizer]
        Synthesizer -->|5. Translate Output| Translation[TranslationAgent]
    end
  
    Orchestrator <-->|Save / Retrieve| DB[(SQLite Database)]
    Translation -->|6. Return Multilingual Advisory| API
```

---

## Directory Structure

```
AgriSahayak/
├── .github/workflows/      # CI/CD pipelines (linter, pytest, docker build)
├── backend/                # FastAPI application entry points and routing
├── frontend/               # Streamlit UI dashboard and graphing tools
├── database/               # Relational SQLite models and abstract repositories
├── configs/                # Pydantic configuration loaders
├── agents/                 # Specialized AI Agent classes (Google ADK compliant)
├── workflows/              # Multi-agent orchestrators and dependency graphs
├── tools/                  # Mathematical and API connection tools (weather, mandi, NPK)
├── models/                 # OpenCV and Gemini Vision leaf classifiers
├── docs/                   # Exhaustive project documentation
├── tests/                  # Pytest unit, integration, and API tests
├── docker/                 # Container Dockerfiles
├── mcp_server.py           # Model Context Protocol JSON-RPC server
├── requirements.txt        # Python package declarations
└── docker-compose.yml      # Multi-container orchestration config
```

---

## Installation & Setup

### Prerequisites

- Python 3.12+
- Docker & Docker Compose (optional, for containerized run)

### 1. Local Setup

1. Clone the repository and navigate to the directory:
   ```bash
   cd AgriSahayak
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   # On Windows
   .\venv\Scripts\activate
   # On macOS/Linux
   source venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Configure your environments. Duplicate `.env.example` as `.env` and fill in API keys:
   ```bash
   cp .env.example .env
   ```

### 2. Environment Variables Specification

| Variable Name           | Description                                                        | Mandatory / Optional                             |
| ----------------------- | ------------------------------------------------------------------ | ------------------------------------------------ |
| `GEMINI_API_KEY`      | Google Gemini API key to power agents and translation.             | **Mandatory** (Runs in mock mode if empty) |
| `OPENWEATHER_API_KEY` | Access key for OpenWeather.                                        | Optional (Falls back to mock forecasts)          |
| `GOOGLE_MAPS_API_KEY` | Access key for location geocoding.                                 | Optional (Falls back to local district map)      |
| `DATABASE_URL`        | SQLAlchemy connection string (e.g.`sqlite:///./agrisahayak.db`). | Default is SQLite                                |

### 3. Launching the Services

#### Run Backend

```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

*Swagger docs will be available at `http://localhost:8000/docs`*

#### Run Frontend

```bash
streamlit run frontend/app.py
```

*The browser dashboard will open at `http://localhost:8501`*

---

## Docker Deployment (Multi-Container)

You can launch both the backend and frontend microservices together using Docker Compose:

1. Build and run:
   ```bash
   docker-compose up --build
   ```
2. Verify:
   - Streamlit frontend: `http://localhost:8501`
   - FastAPI backend: `http://localhost:8000`

---

## Model Context Protocol (MCP) Usage

To register the AgriSahayak toolset with Claude Desktop or Cursor, append the following block to your MCP config settings:

```json
{
  "mcpServers": {
    "agrisahayak": {
      "command": "python",
      "args": ["/absolute/path/to/AgriSahayak/mcp_server.py"],
      "env": {
        "GEMINI_API_KEY": "your_key_here"
      }
    }
  }
}
```

---

## Verification & Testing

Run our isolated test suite to verify configuration validity:

```bash
pytest
```

## Future Scope

- Integrate offline lightweight CNN models for disease detection on low-connectivity devices.
- Connect agricultural IoT sensors for real-time automated soil moisture and NPK telemetry.
- Support voice queries in Indian dialects.

## License

Distributed under the MIT License. See [LICENSE](file:///c:/Users/Grey/OneDrive/Desktop/Kaggle/LICENSE) for more details.
================================================================


...your local Agrisahayak content ...
