# AgriSahayak: An Agentic AI Farmer Assistant for Smart Agriculture

AgriSahayak is an open-source, production-ready, multilingual agentic AI platform designed to help farmers make data-driven decisions. It pairs a **FastAPI + Google ADK + MCP backend** with a zero-build **HTML/CSS/JS + Leaflet + Chart.js web GUI** (`frontend/`) ready for **Vercel** deployment. It supports optional open-source integrations for **Rasa** (NLU/chat), **OpenStreetMap + Leaflet** (geocoding & interactive maps), and **IndicTrans2** (self-hosted Indian language translation).

## Key Features

- **Vercel-Ready Web GUI (`frontend/`):** Responsive agriculture-themed dashboard (Light & Dark Mode) with interactive **OpenStreetMap + Leaflet** maps, **Chart.js** market/yield graphs, drag-and-drop leaf disease upload, NPK sliders, multilingual chat, and PDF/CSV/JSON report downloads.
- **Open-Source API + MCP Backend:** Decoupled FastAPI REST API with interactive Swagger UI (`/docs`) and a standard I/O JSON-RPC `mcp_server.py` for external LLM clients.
- **Multilingual Support (13 Languages):** Supports English, Hindi, Assamese, Bengali, Tamil, Telugu, Kannada, Malayalam, Marathi, Punjabi, Gujarati, Odia, and Urdu via **IndicTrans2** or **Gemini API**.
- **Rasa Chat & NLU Integration (Optional):** Supports Rasa Open Source (`/model/parse` NLU routing and custom action server) alongside Gemini `MasterAgent` intent detection.
- **OpenStreetMap + Leaflet Mapping:** Free Nominatim geocoding and configurable OpenStreetMap tile metadata without Google Maps billing.
- **Crop Disease Diagnosis (`/predict-disease`):** OpenCV validation + Gemini Vision leaf disease classification with symptoms, causes, prevention, and treatment suggestions.
- **Smart Fertilizer Advisor (`/fertilizer`):** Calculates soil NPK deficits and issues leaching warnings when rain is forecasted.
- **Yield Prediction (`/yield`):** Estimates crop harvest (Metric Tons) using acreage, temperature, rainfall, and soil type.
- **Market & Mandi Price Index (`/market`):** Tracks mandi rates, 6-month price trends, demand levels, and best selling windows.
- **Government Benefit Locator (`/schemes`):** Search directory for PM-KISAN, PMFBY, KCC, Soil Health Card, and PM-KUSUM.
- **Advisory Report Generator (`/report` & `GET /report/{session_id}`):** Exports session history as PDF, CSV, or JSON.

---

## System Architecture

```mermaid
graph TD
    Client[API Client / Rasa / Leaflet App / MCP Host] -->|HTTP Request| API[FastAPI Backend]
    API -->|Session Query| Orchestrator[WorkflowOrchestrator]

    subgraph Multi-Agent Workflow Engine
        Orchestrator -->|1. Detect Intent| Master[MasterAgent / Rasa NLU]
        Master -->|2. Stage 1 Parallel| Stage1[Weather / Market / Disease / Schemes]
        Stage1 -->|3. Stage 2 Dependent| Stage2[Fertilizer / Yield]
        Stage2 -->|4. Aggregate| Synthesizer[ResponseSynthesizer]
        Synthesizer -->|5. Translate| Translation[IndicTrans2 / Gemini Translator]
    end

    Orchestrator <-->|Save / Retrieve| DB[(SQLite / SQLAlchemy)]
    Translation -->|6. Return Multilingual Advisory| API
```

---

## Directory Structure

```
AgriSahayak/
├── .github/workflows/      # CI/CD pipelines (flake8, pytest, backend Docker build)
├── backend/                # FastAPI application entry points and REST routes
├── frontend/               # Vercel-ready static GUI (HTML/CSS/JS + Leaflet + Chart.js)
├── database/               # SQLite models and abstract repository layer
├── configs/                # Pydantic configuration loaders
├── agents/                 # Specialized AI Agent classes (Google ADK pattern)
├── workflows/              # Multi-agent orchestrator with parallel execution
├── tools/                  # Weather, OSM Nominatim, Market, Yield, NPK, IndicTrans2 tools
├── models/                 # OpenCV + Gemini Vision crop disease classifier
├── rasa/                   # Optional Rasa Open Source NLU & custom action starter kit
├── docs/                   # Architecture, Workflow, API, Agents, and Deployment docs
├── tests/                  # Pytest unit, database, agent, and API tests
├── docker/                 # Backend Dockerfile
├── mcp_server.py           # Model Context Protocol JSON-RPC server
├── mcp_manifest.json       # MCP tool schema manifest
├── requirements.txt        # Python package declarations
└── docker-compose.yml      # Container orchestration config
```

---

## Installation & Setup

### Prerequisites

- Python 3.12+
- Docker & Docker Compose (optional, for containerized deployment)

### 1. Local Setup

1. Clone the repository and navigate to the directory:
   ```bash
   git clone https://github.com/Gbotsam/Agrisahayak.git
   cd Agrisahayak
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
4. Copy `.env.example` to `.env` and configure your environment variables:
   ```bash
   cp .env.example .env
   ```

### 2. Environment Variables Specification

| Variable | Description | Default / Notes |
| --- | --- | --- |
| `GEMINI_API_KEY` | Google Gemini API key for agents, vision & fallback translation | Optional (runs in mock mode if empty) |
| `GEMINI_MODEL` | Gemini model ID | `gemini-2.5-flash` |
| `OPENWEATHER_API_KEY` | OpenWeatherMap forecast API key | Optional (falls back to mock forecast) |
| `MAP_PROVIDER` | Geocoding & map tile provider (`openstreetmap` or `local`) | `openstreetmap` |
| `MAP_TILE_URL` | Leaflet tile URL template | `https://tile.openstreetmap.org/{z}/{x}/{y}.png` |
| `TRANSLATION_PROVIDER` | Translation backend (`indictrans2`, `gemini`, or `local`) | `gemini` (or `indictrans2` when service is running) |
| `INDICTRANS2_API_URL` | HTTP endpoint for self-hosted IndicTrans2 microservice | `http://localhost:8001/translate` |
| `CHAT_PROVIDER` | Intent routing backend (`gemini` or `rasa`) | `gemini` |
| `RASA_API_URL` | Rasa server URL for `/model/parse` | `http://localhost:5005` |
| `CORS_ORIGINS` | Comma-separated allowed CORS origins | `*` |
| `DATABASE_URL` | SQLAlchemy connection string | `sqlite:///./agrisahayak.db` |

### 3. Launching the Services

#### Run FastAPI Backend
```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```
- Interactive Swagger API docs: `http://localhost:8000/docs`
- OpenAPI JSON schema: `http://localhost:8000/openapi.json`
- Map Leaflet config: `http://localhost:8000/map-config`

#### Run Frontend GUI Locally
Open `frontend/index.html` with **VS Code Live Server**, or serve statically with Python:
```bash
python -m http.server 3000 -d frontend
```
Then visit `http://localhost:3000`.

#### Deploy Frontend to Vercel
1. Push your repository to GitHub.
2. In Vercel, import the repository and set **Root Directory** to `frontend` (Framework Preset: `Other`, no build command required).
3. Deploy your FastAPI backend on Render, Railway, or Google Cloud Run, set `CORS_ORIGINS=https://your-app.vercel.app` on the backend, and enter your backend URL in the sidebar **Backend API URL** field.

#### Optional: Run Rasa Server (Port 5005)
```bash
cd rasa
rasa train
rasa run --enable-api --cors "*" --port 5005
# In another terminal for custom actions calling AgriSahayak API:
rasa run actions --port 5055
```

---

## Docker Deployment

Build and start the backend container:
```bash
docker-compose up --build
```
The FastAPI API and Swagger UI will be available at `http://localhost:8000/docs`.

---

## Model Context Protocol (MCP) Usage

To register the AgriSahayak toolset with Claude Desktop, Cursor, or another MCP client:

```json
{
  "mcpServers": {
    "agrisahayak": {
      "command": "python",
      "args": ["/absolute/path/to/Agrisahayak/mcp_server.py"],
      "env": {
        "GEMINI_API_KEY": "your_key_here"
      }
    }
  }
}
```

---

## Verification & Testing

Run the automated test suite:
```bash
pytest -v
```

---

## Future Scope

- Integrate lightweight on-device CNN models for offline leaf disease detection.
- Connect agricultural IoT sensors for automated soil moisture and NPK telemetry.
- Add speech-to-text voice query support for regional Indian dialects.

## License

Distributed under the MIT License. See [LICENSE](LICENSE) for more details.
