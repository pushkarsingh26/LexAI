from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.database import get_session
from app.schemas.research import Question, ResearchResponse
from app.services.auth import current_user
from app.services.llm import ProviderUnavailable
from app.services.research import UnverifiedAnswer, run_research

router = APIRouter()


@router.post("/research", response_model=ResearchResponse)
def research(body: Question, request: Request, session: Annotated[Session, Depends(get_session)], user_id: int = Depends(current_user)):
    try:
        return run_research(session, request.app.state.settings, request.app.state.text_model, body.question, body.thread_id, user_id=user_id)
    except ProviderUnavailable as error:
        raise HTTPException(503, "The legal answer provider is temporarily unavailable") from error
    except UnverifiedAnswer as error:
        raise HTTPException(502, "The provider response could not be verified against the corpus") from error
