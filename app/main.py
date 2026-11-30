import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import select, text

from app.config import get_settings
from app.db import Base, SessionLocal, engine
from app.models import Tenant, User
from app.bot.webhook import router as telegram_router
from app.routers import auth, commerce, nodes
from app.security import hash_password

log = logging.getLogger("vpn-panel")


def bootstrap_owner() -> None:
    """
    اولین اجرا: یک Tenant و یک مالک می‌سازد.
    رمز اولیه از متغیر محیطی OWNER_INITIAL_PASSWORD خوانده می‌شود و هرگز هاردکد نمی‌شود.
    """
    settings = get_settings()
    with SessionLocal() as db:
        existing = db.scalar(select(User).where(User.role == "owner"))
        if existing or not settings.owner_initial_password:
            return
        tenant = Tenant(name=settings.app_name)
        db.add(tenant)
        db.flush()
        db.add(User(
            tenant_id=tenant.id,
            email=settings.owner_email.lower(),
            password_hash=hash_password(settings.owner_initial_password),
            role="owner",
        ))
        db.commit()
        log.info("owner account created for %s", settings.owner_email)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)  # در تولید با Alembic جایگزین می‌شود
    bootstrap_owner()
    yield


app = FastAPI(title=get_settings().app_name, lifespan=lifespan)
app.include_router(auth.router)
app.include_router(nodes.router)
app.include_router(commerce.router)
app.include_router(telegram_router)


@app.get("/health")
def health():
    """وضعیت سرویس و اتصال دیتابیس. برای Healthcheck در Railway استفاده می‌شود."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        log.exception("database health check failed")
        db_ok = False
    return {"status": "ok" if db_ok else "degraded", "database": db_ok}
