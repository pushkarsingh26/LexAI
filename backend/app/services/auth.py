import hashlib
import secrets
import time

from fastapi import Depends, HTTPException, Request
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.database import get_session
from app.models.auth import LoginSession, User
from app.models.knowledge import ResearchThread


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    key = hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1)
    return salt.hex() + ":" + key.hex()


def verify_password(password: str, stored: str) -> bool:
    return secrets.compare_digest(hash_password(password, bytes.fromhex(stored.split(":")[0])), stored)


def create_account(session: Session, username: str, password: str) -> User:
    if not 3 <= len(username) <= 64 or not 12 <= len(password) <= 128:
        raise ValueError("Username must be 3–64 characters and password 12–128 characters")
    session.connection().exec_driver_sql("BEGIN IMMEDIATE")
    initial = session.scalar(select(User.id).limit(1)) is None
    user = User(username=username, password_hash=hash_password(password))
    session.add(user)
    session.flush()
    if initial:
        session.execute(update(ResearchThread).where(ResearchThread.user_id.is_(None)).values(user_id=user.id))
    session.commit()
    return user


def current_user(request: Request, session: Session = Depends(get_session)) -> int:
    token = request.headers.get("Authorization", "").removeprefix("Bearer ")
    if len(token) != 43:
        raise HTTPException(401, "Authentication required")
    login = session.get(LoginSession, digest(token))
    if login is None or login.expires <= int(time.time()):
        raise HTTPException(401, "Session expired or invalid")
    return login.user_id
