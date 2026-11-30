from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import require_roles
from app.models import AuditLog, Node, Order, Payment, Product, User
from app.services.nodes import NodeNotConfigured
from app.services.orders import OrderError, approve_and_deliver
from app.services.pricing import panel_plan_price
from app.tenancy import get_scoped, scoped

router = APIRouter(prefix="/api", tags=["commerce"])
MANAGERS = require_roles("owner", "admin")


class ProductIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    traffic_gb: int = Field(ge=1)
    duration_days: int = Field(ge=1)
    device_limit: int = Field(default=1, ge=1)
    node_ids: list[str] = Field(min_length=1)
    base_price: Decimal = Decimal("0")
    price_per_gb: Decimal = Decimal("0")
    price_per_day: Decimal = Decimal("0")


@router.post("/products", status_code=201)
def create_product(body: ProductIn, user: User = Depends(MANAGERS), db: Session = Depends(get_db)):
    # همه نودها باید متعلق به همین tenant و فعال باشند
    for nid in body.node_ids:
        node = get_scoped(db, Node, user.tenant_id, nid)
        if not node or not node.is_active:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"نود {nid} معتبر نیست")
    price = panel_plan_price(
        body.base_price, body.price_per_gb, body.price_per_day, body.traffic_gb, body.duration_days,
    )
    product = Product(
        tenant_id=user.tenant_id, title=body.title, traffic_gb=body.traffic_gb,
        duration_days=body.duration_days, device_limit=body.device_limit,
        node_ids=",".join(body.node_ids), price=price,
    )
    db.add(product)
    db.add(AuditLog(tenant_id=user.tenant_id, actor_id=user.id, action="product.create", target=product.id))
    db.commit()
    return {"id": product.id, "title": product.title, "price": str(product.price)}


@router.get("/products")
def list_products(user: User = Depends(MANAGERS), db: Session = Depends(get_db)):
    rows = db.scalars(scoped(db, Product, user.tenant_id)).all()
    return [{"id": p.id, "title": p.title, "price": str(p.price), "is_active": p.is_active} for p in rows]


@router.get("/orders")
def list_orders(status_filter: str | None = None, user: User = Depends(MANAGERS), db: Session = Depends(get_db)):
    criteria = [Order.status == status_filter] if status_filter else []
    rows = db.scalars(scoped(db, Order, user.tenant_id, *criteria)).all()
    return [{"id": o.id, "amount": str(o.amount), "status": o.status} for o in rows]


@router.post("/orders/{order_id}/approve")
def approve_order(order_id: str, user: User = Depends(MANAGERS), db: Session = Depends(get_db)):
    order = get_scoped(db, Order, user.tenant_id, order_id)
    if not order:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "سفارش یافت نشد")
    product = get_scoped(db, Product, user.tenant_id, order.product_id)
    if not product:
        raise HTTPException(status.HTTP_409_CONFLICT, "محصول این سفارش دیگر وجود ندارد")
    node_id = product.node_ids.split(",")[0]
    node = get_scoped(db, Node, user.tenant_id, node_id)
    if not node or not node.is_active:
        raise HTTPException(status.HTTP_409_CONFLICT, "نود این محصول در دسترس نیست")
    try:
        config = approve_and_deliver(db, user.tenant_id, order, user.id, node, product)
        db.commit()
    except NodeNotConfigured as exc:
        db.rollback()
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc))
    except OrderError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc))
    return {"ok": True, "config_id": config.id}


@router.post("/orders/{order_id}/reject")
def reject_order(order_id: str, user: User = Depends(MANAGERS), db: Session = Depends(get_db)):
    order = get_scoped(db, Order, user.tenant_id, order_id)
    if not order:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "سفارش یافت نشد")
    if order.status != "awaiting_review":
        raise HTTPException(status.HTTP_409_CONFLICT, "سفارش در وضعیت قابل رد نیست")
    order.status = "rejected"
    db.add(AuditLog(tenant_id=user.tenant_id, actor_id=user.id, action="order.reject", target=order.id))
    db.commit()
    return {"ok": True}
