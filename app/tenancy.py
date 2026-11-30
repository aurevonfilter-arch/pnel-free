from sqlalchemy import select
from sqlalchemy.orm import Session


def scoped(session: Session, model, tenant_id: str, *criteria):
    """همه کوئری‌های داده فروشنده باید از این تابع عبور کنند."""
    return select(model).where(model.tenant_id == tenant_id, *criteria)


def get_scoped(session: Session, model, tenant_id: str, obj_id: str):
    """فقط اگر رکورد متعلق به همین tenant باشد برمی‌گرداند؛ در غیر این صورت None."""
    return session.scalar(scoped(session, model, tenant_id, model.id == obj_id))
