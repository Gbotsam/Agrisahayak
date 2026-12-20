# Deployment Guidelines

This document outlines instructions for deploying the AgriSahayak FastAPI backend and MCP server locally, inside Docker containers, or on open-source/cloud hosting platforms.

---

## 1. Local Deployment

```bash
# Clone and enter the directory
git clone https://github.com/Gbotsam/Agrisahayak.git
cd Agrisahayak

# Create virtual environment and activate
python -m venv venv
source venv/bin/activate  # Or .\venv\Scripts\activate on Windows

# Install packages
pip install -r requirements.txt

# Create .env from template and configure settings
cp .env.example .env

# Run FastAPI Backend (Swagger UI at http://localhost:8000/docs)
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload

# Run Static Web GUI locally (in a second terminal, or use VS Code Live Server on frontend/index.html)
python -m http.server 3000 -d frontend
```

---

## 1b. Vercel Deployment (Frontend GUI)

The `frontend/` folder is a zero-build static web app (`index.html`, `styles.css`, `app.js`, `vercel.json`) using Leaflet.js and Chart.js:
1. Import the GitHub repository into **Vercel**.
2. Set **Root Directory** to `frontend` and **Framework Preset** to `Other` (leave Build Command empty).
3. Deploy your FastAPI backend on Render, Railway, or Google Cloud Run with `CORS_ORIGINS=https://<your-vercel-domain>.vercel.app`.
4. Open your Vercel site and set the **Backend API URL** in the sidebar (saved in `localStorage`).

---

## 2. Optional Open-Source Sidecar Services

### OpenStreetMap + Leaflet
No extra server is required. Geocoding uses OpenStreetMap Nominatim (`MAP_PROVIDER=openstreetmap`), and `GET /map-config` (or `/weather`) provides Leaflet tile configuration (`MAP_TILE_URL`, `MAP_ATTRIBUTION`, `MAP_MAX_ZOOM`) for any frontend client.

### IndicTrans2 Translation Server (Port 8001)
To use self-hosted IndicTrans2 (`TRANSLATION_PROVIDER=indictrans2`):
1. Run an IndicTrans2 inference server exposing `POST /translate` on `http://localhost:8001/translate`.
2. Note: For English (`eng_Latn`) to Indic (`asm_Beng`, `hin_Deva`, etc.), use `ai4bharat/indictrans2-en-indic-dist-200M` (or `indictrans2-en-indic-1B`). Use `ai4bharat/indictrans2-indic-indic-dist-320M` only when both source and target are Indic languages.

### Rasa Chat / NLU Server (Port 5005)
To enable Rasa NLU intent routing (`CHAT_PROVIDER=rasa`):
```bash
pip install rasa
cd rasa
rasa train
rasa run --enable-api --cors "*" --port 5005
```
Optionally run the custom action server on port `5055` (`rasa run actions`) so Rasa stories can call AgriSahayak's FastAPI backend directly.

---

## 3. Docker Deployment

```bash
# Build and run backend container
docker-compose up --build

# Run in background
docker-compose up -d

# Stop services
docker-compose down
```

The SQLite database is persisted in the `sqlite-data` Docker volume.

---

## 4. Cloud Run / Render / Railway

- **Google Cloud Run:**
  ```bash
  gcloud builds submit --tag gcr.io/your-project-id/agrisahayak-backend -f docker/Dockerfile.backend .
  gcloud run deploy agrisahayak-backend \
    --image gcr.io/your-project-id/agrisahayak-backend \
    --platform managed \
    --region us-central1 \
    --allow-unauthenticated \
    --set-env-vars GEMINI_API_KEY=your_key,OPENWEATHER_API_KEY=your_weather_key
  ```
- **Render:** Create a Python Web Service with start command `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`.
- **Railway / Hugging Face Spaces (Docker):** Point to `docker/Dockerfile.backend` or `docker-compose.yml` and configure environment variables from `.env.example`.
