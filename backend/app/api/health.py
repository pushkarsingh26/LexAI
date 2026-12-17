import logging

from fastapi import APIRouter, HTTPException, Request
from sqlalchemy.exc import SQLAlchemyError

from app.schemas.health import HealthResponse

router = APIRouter()
logger = logging.getLogger("lexai.health")


@router.get("/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    try:
        request.app.state.database.check_connection()
    except SQLAlchemyError as error:
        logger.exception("SQLite health check failed")
        raise HTTPException(503, "Database unavailable") from error
    return HealthResponse()
