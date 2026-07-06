# Deployment Guidelines

This document outlines instructions for deploying the AgriSahayak repository locally, inside containers, or to cloud platforms.

---

## 1. Local Deployment

To run AgriSahayak locally:

```bash
# Clone and enter the directory
git clone https://github.com/Gbotsam/Agrisahayak.git
cd AgriSahayak

# Create virtual environment and activate
python -m venv venv
source venv/bin/activate  # Or .\venv\Scripts\activate on Windows

# Install packages
pip install -r requirements.txt

# Create .env from template and configure API keys
cp .env.example .env

# Run FastAPI Backend
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload

# Run Streamlit Frontend (In a separate terminal tab)
streamlit run frontend/app.py
```

---

## 2. Docker & Multi-Container Deployment

We provide multi-container Docker deployment using `docker-compose`.

```bash
# Build and run containers
docker-compose up --build

# Run in background (detached mode)
docker-compose up -d

# Stop services
docker-compose down
```

The database SQLite file is saved inside a Docker volume named `sqlite-data` to prevent data loss when restarting containers.

---

## 3. Google Cloud Run (Recommended)

Since AgriSahayak uses FastAPI and Streamlit, it is highly suited for Google Cloud Run containerized deployment:

### Deploying Backend

1. Build and push the backend image to Google Artifact Registry:
   ```bash
   gcloud builds submit --tag gcr.io/your-project-id/agrisahayak-backend -f docker/Dockerfile.backend .
   ```
2. Deploy to Cloud Run:
   ```bash
   gcloud run deploy agrisahayak-backend \
     --image gcr.io/your-project-id/agrisahayak-backend \
     --platform managed \
     --region us-central1 \
     --allow-unauthenticated \
     --set-env-vars GEMINI_API_KEY=your_key,OPENWEATHER_API_KEY=your_weather_key
   ```
3. Note the generated URL (e.g. `https://agrisahayak-backend-xyz.a.run.app`).

### Deploying Frontend

1. Build and push the frontend image:
   ```bash
   gcloud builds submit --tag gcr.io/your-project-id/agrisahayak-frontend -f docker/Dockerfile.frontend .
   ```
2. Deploy the frontend, setting the backend destination:
   ```bash
   gcloud run deploy agrisahayak-frontend \
     --image gcr.io/your-project-id/agrisahayak-frontend \
     --platform managed \
     --region us-central1 \
     --allow-unauthenticated \
     --set-env-vars BACKEND_URL=https://agrisahayak-backend-xyz.a.run.app
   ```

---

## 4. Render / Railway Deployment

- **Render:**
  - Create a Web Service for the backend, selecting Python environment. Specify start command: `uvicorn backend.main:app --host 0.0.0.0 --port 8000`. Add your environment secrets.
  - Create another Web Service for the frontend, selecting Python environment. Start command: `streamlit run frontend/app.py --server.port 8501 --server.address 0.0.0.0`. Set environment variable `BACKEND_URL` to your Render backend URL.
- **Railway:**
  - Connect your GitHub repository to Railway. Railway will auto-detect the `docker-compose.yml` file and deploy both backend and frontend microservices together, prompting you for `.env` variables.
