"""FastAPI entry point."""

from fastapi import Depends, FastAPI

from app.config import Settings, get_settings

app = FastAPI(title="daggerheart-assistant")


@app.get("/health")
def health(settings: Settings = Depends(get_settings)) -> dict[str, str]:
    """Liveness check: returns 200 when the service is up."""
    return {"status": "ok", "environment": settings.environment}
