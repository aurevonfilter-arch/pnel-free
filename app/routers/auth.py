import time

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.deps import SESSION_COOKIE, current_user
from app.models import User
from app.security import create_session_token, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])

_attempts: dict[str, list[float]] = {}
MAX_ATTEMPTS = 5
WINDOW_SECONDS = 900


def _rate_limited(key: str) -> bool:
    now = time.monotonic()
    recent = [t for t in _attempts.get(key, []) if now - t < WINDOW_SECONDS]
    _attempts[key] = recent
    return len(recent) >= MAX_ATTEMPTS


def _record_failure(key: str) -> None:
    _attempts.setdefault(key, []).append(time.monotonic())


class LoginIn(BaseModel):
    email: EmailStr
    password: str


@router.post("/login")
def login(body: LoginIn, response: Response, db: Session = Depends(get_db)):
    key = body.email.lower()
    if _rate_limited(key):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "تلاش‌های زیاد؛ بعداً دوباره امتحان کنید")
    user = db.scalar(select(User).where(User.email == key))
    # پاسخ یکسان برای نبودن کاربر و رمز اشتباه (جلوگیری از enumeration)
    if not user or not user.is_active or not verify_password(user.password_hash, body.password):
        _record_failure(key)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "ایمیل یا رمز عبور اشتباه است")
    _attempts.pop(key, None)
    token = create_session_token(user.id, user.tenant_id, user.role)
    response.set_cookie(
        SESSION_COOKIE, token, httponly=True, samesite="lax",
        secure=get_settings().session_cookie_secure, max_age=12 * 3600,
    )
    return {"ok": True, "role": user.role}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(SESSION_COOKIE)
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(current_user)):
    return {"id": user.id, "email": user.email, "role": user.role, "tenant_id": user.tenant_id}
