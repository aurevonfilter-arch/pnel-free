from decimal import Decimal, ROUND_HALF_UP


def panel_plan_price(
    base_price: Decimal,
    price_per_gb: Decimal,
    price_per_day: Decimal,
    traffic_gb: int,
    duration_days: int,
) -> Decimal:
    """قیمت نهایی = هزینه پایه + حجم × قیمت هر گیگ + روز × قیمت هر روز"""
    if traffic_gb < 0 or duration_days < 0:
        raise ValueError("traffic and duration must be non-negative")
    total = base_price + Decimal(traffic_gb) * price_per_gb + Decimal(duration_days) * price_per_day
    return total.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def apply_discount(amount: Decimal, percent: Decimal) -> Decimal:
    if not (Decimal("0") <= percent <= Decimal("100")):
        raise ValueError("discount percent must be between 0 and 100")
    return (amount * (Decimal("100") - percent) / Decimal("100")).quantize(
        Decimal("1"), rounding=ROUND_HALF_UP
    )
