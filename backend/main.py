import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.routes import router as api_router
from database.db import init_db
from configs.config import settings

# Configure logging
logging.basicConfig(level=settings.LOG_LEVEL.upper())
logger = logging.getLogger("AgriSahayak.Main")

# Lifespan/Startup behavior
app = FastAPI(
    title="AgriSahayak API Backend",
    description="Multilingual Agentic AI Farmer Assistant for Smart Agriculture",
    version="1.0.0"
)

# Set up CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Startup routine
@app.on_event("startup")
def on_startup():
    logger.info("Initializing relational database schema...")
    try:
        init_db()
        logger.info("Database initialized successfully.")
    except Exception as e:
        logger.critical(f"Database initialization failed: {e}")

# Include routers
app.include_router(api_router, tags=["AgriSahayak Services"])

@app.get("/")
def read_root():
    return {
        "status": "online",
        "app": "AgriSahayak",
        "tagline": "An Agentic AI Farmer Assistant for Smart Agriculture",
        "version": "1.0.0"
    }

if __name__ == "__main__":
    import uvicorn
    logger.info(f"Starting uvicorn server on {settings.HOST}:{settings.PORT}")
    uvicorn.run("main:app", host=settings.HOST, port=settings.PORT, reload=True)
