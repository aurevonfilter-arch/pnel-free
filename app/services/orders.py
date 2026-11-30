from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditLog, Config, Node, Order, Payment, Product, WalletTransaction
from app.services.nodes import ClientSpec, get_adapter

# انتقال‌های مجاز. هیچ‌گاه بدون رسید تأیید نمی‌شود.
ALLOWED = {
    "pending_payment": {"awaiting_review"},
    "awaiting_review": {"approved", "rejected"},
    "approved": {"delivered"},
    "delivered": set(),
    "rejected": set(),
}

DELIVERY_MESSAGE = "پرداخت شما تأیید شد.\nاشتراک شما با موفقیت ایجاد و تحویل داده شد."


class OrderError(Exception):
    pass


def _transition(order: Order, new_status: str) -> None:
    if new_status not in ALLOWED.get(order.status, set()):
        raise OrderError(f"انتقال غیرمجاز از {order.status} به {new_status}")
    order.status = new_status


def submit_receipt(db: Session, tenant_id: str, order: Order, receipt_file_id: str) -> Payment:
    """ثبت رسید. رسید تکراری (همان file_id) رد می‌شود تا تأیید جعلی یا تکراری ممکن نباشد."""
    if order.tenant_id != tenant_id:
        raise OrderError("سفارش یافت نشد")
    dup = db.scalar(
        select(Payment).where(
            Payment.tenant_id == tenant_id, Payment.receipt_file_id == receipt_file_id
        )
    )
    if dup:
        raise OrderError("این رسید قبلاً ثبت شده است")
    _transition(order, "awaiting_review")
    payment = Payment(tenant_id=tenant_id, order_id=order.id, receipt_file_id=receipt_file_id)
    db.add(payment)
    db.flush()
    return payment


def approve_and_deliver(
    db: Session, tenant_id: str, order: Order, actor_id: str, node: Node, product: Product
) -> Config:
    """تأیید دستی مدیر و ساخت کانفیگ روی نود واقعی. فقط یک‌بار قابل اجراست."""
    if order.tenant_id != tenant_id:
        raise OrderError("سفارش یافت نشد")
    if order.status == "delivered":
        raise OrderError("این سفارش قبلاً تحویل شده است")
    if order.status != "awaiting_review":
        raise OrderError("سفارش در وضعیت قابل تأیید نیست")

    _transition(order, "approved")

    adapter = get_adapter(node.protocol)  # NodeNotConfigured اگر Adapter ثبت نشده باشد
    spec = ClientSpec(
        name=f"{node.country_code}-{order.id[:8]}",
        traffic_gb=product.traffic_gb,
        duration_days=product.duration_days,
        device_limit=product.device_limit,
    )
    created = adapter.create_client(node.host, node.port, spec)

    config = Config(
        tenant_id=tenant_id,
        product_id=product.id,
        name=spec.name,
        traffic_gb=product.traffic_gb,
        device_limit=product.device_limit,
        expires_at=datetime.now(timezone.utc) + timedelta(days=product.duration_days),
        share_link=created.share_link,
    )
    db.add(config)
    db.flush()

    order.config_id = config.id
    order.delivered_at = datetime.now(timezone.utc)
    _transition(order, "delivered")

    db.add(WalletTransaction(
        tenant_id=tenant_id, account_ref=f"order:{order.id}", amount=order.amount,
        kind="purchase", reference=order.id,
    ))
    db.add(AuditLog(
        tenant_id=tenant_id, actor_id=actor_id, action="order.delivered", target=order.id,
    ))
    return config
