# VPN Panel Platform (نسخه Railway)

پنل مدیریت اختصاصی فروش VPN با ربات تلگرام. هر فروشنده پروژه را Fork می‌کند و روی Railway خودش اجرا می‌کند.

- راهنمای نصب: `docs/fa/deploy.md`
- وضعیت دقیق پروژه (چه کامل است و چه نیست): `docs/fa/STATUS.md`

## اجرای محلی
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # مقادیر را پر کنید
python -m app.cli gen-key
uvicorn app.main:app --reload
```

## تست
```bash
pytest -q
```

## ساختار
- `app/` کد برنامه (API، مدل‌ها، سرویس‌ها، ربات)
- `migrations/` مهاجرت‌های Alembic (در نسخه بعد)
- `docs/fa/` مستندات فارسی

## امنیت
توکن‌ها هرگز در سورس قرار نمی‌گیرند. فقط از متغیر محیطی خوانده می‌شوند و در دیتابیس رمزنگاری‌شده ذخیره می‌شوند.
"# penl-free" 
"# penl-free" 
"# penl-free" 
"# pnel-free" 
"# pnel-free" 
"# aurevonpanel" 
"# aurevonpanel" 
"# aurevonpanel" 
