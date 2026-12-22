import secrets
import time

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_session
from app.models.auth import LoginSession, User
from app.services.auth import current_user, digest, verify_password, hash_password

router = APIRouter(prefix="/auth")
DUMMY_HASH = hash_password(secrets.token_hex(32))


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=1, max_length=128)


@router.post("/login")
def login(body: Credentials, request: Request, session: Session = Depends(get_session)):
    user = session.scalar(select(User).where(User.username == body.username))
    valid = verify_password(body.password, user.password_hash if user else DUMMY_HASH)
    if not user or not valid:
        raise HTTPException(401, "Invalid credentials")
    token = secrets.token_urlsafe(32)
    session.add(LoginSession(token_hash=digest(token), user_id=user.id,
                             expires=int(time.time()) + request.app.state.settings.session_seconds))
    session.commit()
    return {"token": token, "username": user.username}


@router.get("/me")
def me(user_id: int = Depends(current_user), session: Session = Depends(get_session)):
    return {"username": session.get(User, user_id).username}


@router.post("/logout")
def logout(request: Request, user_id: int = Depends(current_user), session: Session = Depends(get_session)):
    session.delete(session.get(LoginSession, digest(request.headers["Authorization"].removeprefix("Bearer "))))
    session.commit()
    return {"ok": True}
