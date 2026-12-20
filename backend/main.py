import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.routes import router as api_router
from database.db import init_db
from configs.config import settings

# Configure logging
logging.basicConfig(level=settings.LOG_LEVEL.upper())
logger = logging.getLogger("AgriSahayak.Main")


def _parse_cors_origins() -> list[str]:
    """Read comma-separated CORS_ORIGINS from settings if configured, else allow all."""
    raw = getattr(settings, "CORS_ORIGINS", "*")
    if isinstance(raw, list):
        return [o.strip() for o in raw if o.strip()] or ["*"]
    origins = [o.strip() for o in str(raw).split(",") if o.strip()]
    return origins or ["*"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan handler replacing deprecated @app.on_event('startup')."""
    logger.info("Initializing relational database schema...")
    try:
        init_db()
        logger.info("Database initialized successfully.")
    except Exception as e:
        logger.critical(f"Database initialization failed: {e}")
    yield


app = FastAPI(
    title="AgriSahayak API Backend",
    description="Multilingual Agentic AI Farmer Assistant for Smart Agriculture",
    version="1.0.0",
    lifespan=lifespan,
)

# Set up CORS (allow_credentials must be False when allow_origins contains "*")
cors_origins = _parse_cors_origins()
allow_credentials = "*" not in cors_origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(api_router, tags=["AgriSahayak Services"])


@app.get("/")
def read_root():
    return {
        "status": "online",
        "app": "AgriSahayak",
        "tagline": "An Agentic AI Farmer Assistant for Smart Agriculture",
        "version": "1.0.0",
    }


if __name__ == "__main__":
    import uvicorn

    logger.info(f"Starting uvicorn server on {settings.HOST}:{settings.PORT}")
    uvicorn.run("backend.main:app", host=settings.HOST, port=settings.PORT, reload=True)