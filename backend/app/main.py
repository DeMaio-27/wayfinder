from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings

settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0")

# Development origins only. Restrict this list before deploying.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", tags=["system"])
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "wayfinder-api"}


@app.get("/api/config", tags=["system"])
async def public_config() -> dict[str, str]:
    """Expose non-secret client configuration only."""
    return {"app_name": settings.app_name, "environment": settings.app_env}
