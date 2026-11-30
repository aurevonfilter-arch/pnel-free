# راه‌اندازی روی Railway (مدل Fork)

## ۱. Fork کردن ریپو
ریپوی گیت‌هاب را Fork کنید تا نسخه مستقل خودتان را داشته باشید.

## ۲. ساخت پروژه در Railway
1. در Railway یک Project جدید بسازید و Repository فورک‌شده را متصل کنید.
2. یک سرویس **PostgreSQL** به همان Project اضافه کنید.
3. در تنظیمات سرویس Web، متغیر `DATABASE_URL` را از PostgreSQL ارجاع دهید (Reference Variable).

## ۳. تنظیم متغیرهای محیطی
مقادیر زیر را در تب Variables تنظیم کنید. نمونه کامل در `.env.example` است.

| متغیر | توضیح |
|---|---|
| `SECRET_KEY` | کلید JWT طولانی و تصادفی (`python -m app.cli gen-secret`) |
| `ENCRYPTION_KEY` | کلید AES-256 (`python -m app.cli gen-key`) |
| `PUBLIC_BASE_URL` | آدرس عمومی سرویس Railway |
| `SESSION_COOKIE_SECURE` | `true` در تولید |
| `OWNER_EMAIL` | ایمیل مالک |
| `OWNER_INITIAL_PASSWORD` | رمز اولیه مالک. بعد از اولین ورود حذف کنید |
| `TELEGRAM_BOT_TOKEN` | توکن ربات فروش از BotFather |
| `TELEGRAM_WEBHOOK_SECRET` | یک رشته تصادفی برای مسیر وب‌هوک |

**مهم:** `ENCRYPTION_KEY` را جایی امن نگه دارید. با از دست رفتن آن، توکن‌های رمزنگاری‌شده قابل بازیابی نیستند.

## ۴. ثبت وب‌هوک تلگرام
پس از دیپلوی، این آدرس را با `setWebhook` در API تلگرام ثبت کنید:

`PUBLIC_BASE_URL/telegram/webhook/TELEGRAM_WEBHOOK_SECRET`

## ۵. بررسی سلامت
آدرس `/health` باید `{"status":"ok","database":true}` برگرداند.

## ۶. نودها
قبل از فروش، حداقل یک نود واقعی اضافه کنید. فروش محصولی که نود آن Adapter واقعی ندارد با خطای صریح متوقف می‌شود. Adapter نوع پنل نود را باید مطابق مستندات رسمی همان پنل پیاده‌سازی و در `app/services/nodes.py` ثبت کنید.
