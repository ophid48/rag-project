from fastapi import APIRouter
from pydantic import BaseModel

from app.config import get_settings

router = APIRouter()


class HealthResponse(BaseModel):
    status: str
    llm_provider: str


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Liveness check; also reports which LLM provider is configured."""
    return HealthResponse(status="ok", llm_provider=get_settings().llm_provider)
