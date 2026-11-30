from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy import select

from app.config import get_settings
from app.db import SessionLocal
from app.models import BotConfig, Order, Product
from app.services.orders import OrderError, submit_receipt
from app.tenancy import get_scoped, scoped

router = Router()
DEFAULT_WELCOME = "به فروشگاه خوش آمدید. یکی از محصولات را انتخاب کنید."
DEFAULT_PAYMENT = "پس از پرداخت، تصویر رسید را برای ما ارسال کنید."


def _tenant_id() -> str:
    """در هر Deploy یک Tenant وجود دارد؛ شناسه‌اش از دیتابیس خوانده می‌شود."""
    from app.models import Tenant
    with SessionLocal() as db:
        t = db.scalar(select(Tenant).limit(1))
        if not t:
            raise RuntimeError("tenant not initialized")
        return t.id


@router.message(CommandStart())
async def on_start(message: Message):
    tid = _tenant_id()
    with SessionLocal() as db:
        cfg = db.scalar(scoped(db, BotConfig, tid))
        welcome = (cfg.welcome_message if cfg and cfg.welcome_message else DEFAULT_WELCOME)
        products = db.scalars(scoped(db, Product, tid, Product.is_active.is_(True))).all()
    if not products:
        await message.answer(welcome + "\n\nفعلاً محصولی برای فروش فعال نیست.")
        return
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"{p.title} | {p.price}", callback_data=f"buy:{p.id}")]
        for p in products
    ])
    await message.answer(welcome, reply_markup=kb)


@router.callback_query(F.data.startswith("buy:"))
async def on_buy(cb: CallbackQuery):
    tid = _tenant_id()
    product_id = cb.data.split(":", 1)[1]
    with SessionLocal() as db:
        product = get_scoped(db, Product, tid, product_id)
        if not product or not product.is_active:
            await cb.answer("این محصول در دسترس نیست", show_alert=True)
            return
        order = Order(
            tenant_id=tid, customer_telegram_id=str(cb.from_user.id),
            product_id=product.id, amount=product.price,
        )
        db.add(order)
        db.commit()
        cfg = db.scalar(scoped(db, BotConfig, tid))
        payment_text = cfg.payment_message if cfg and cfg.payment_message else DEFAULT_PAYMENT
        order_id = order.id
        price = product.price
    await cb.message.answer(
        f"سفارش شما ثبت شد.\nمبلغ: {price}\nشناسه سفارش: {order_id}\n\n{payment_text}\n"
        "پس از پرداخت، عکس رسید را همین‌جا بفرستید و شناسه سفارش را در کپشن بنویسید."
    )
    await cb.answer()


@router.message(F.photo)
async def on_receipt(message: Message):
    tid = _tenant_id()
    caption = (message.caption or "").strip()
    if not caption:
        await message.answer("لطفاً شناسه سفارش را در کپشن عکس رسید بنویسید.")
        return
    with SessionLocal() as db:
        order = get_scoped(db, Order, tid, caption)
        if not order or order.customer_telegram_id != str(message.from_user.id):
            await message.answer("سفارشی با این شناسه برای شما پیدا نشد.")
            return
        try:
            submit_receipt(db, tid, order, message.photo[-1].file_id)
            db.commit()
        except OrderError as exc:
            db.rollback()
            await message.answer(str(exc))
            return
    await message.answer("رسید شما دریافت شد و در انتظار بررسی است.")


def build_webhook_url() -> str:
    s = get_settings()
    return f"{s.public_base_url.rstrip('/')}/telegram/webhook/{s.telegram_webhook_secret}"
