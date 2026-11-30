import hmac

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import Update
from fastapi import APIRouter, HTTPException, Request, status

from app.bot.handlers import router as bot_router
from app.config import get_settings

router = APIRouter(tags=["telegram"])

_bot: Bot | None = None
_dp = Dispatcher()
_dp.include_router(bot_router)


def get_bot() -> Bot | None:
    global _bot
    token = get_settings().telegram_bot_token
    if not token:
        return None
    if _bot is None:
        _bot = Bot(token=token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    return _bot


@router.post("/telegram/webhook/{secret}")
async def telegram_webhook(secret: str, request: Request):
    expected = get_settings().telegram_webhook_secret
    # مقایسه با زمان ثابت برای جلوگیری از حمله زمان‌بندی
    if not expected or not hmac.compare_digest(secret, expected):
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    bot = get_bot()
    if bot is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "TELEGRAM_BOT_TOKEN تنظیم نشده")
    update = Update.model_validate(await request.json(), context={"bot": bot})
    await _dp.feed_update(bot, update)
    return {"ok": True}
