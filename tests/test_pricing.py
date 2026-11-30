from decimal import Decimal

import pytest

from app.services.pricing import apply_discount, panel_plan_price


def test_formula_base_plus_gb_plus_days():
    # 100 + 30*1000 + 30*10 = 30400
    assert panel_plan_price(Decimal("100"), Decimal("1000"), Decimal("10"), 30, 30) == Decimal("30400")


def test_zero_traffic_and_duration_returns_base():
    assert panel_plan_price(Decimal("500"), Decimal("1000"), Decimal("10"), 0, 0) == Decimal("500")


def test_negative_input_rejected():
    with pytest.raises(ValueError):
        panel_plan_price(Decimal("0"), Decimal("1"), Decimal("1"), -1, 10)


def test_discount_bounds():
    assert apply_discount(Decimal("1000"), Decimal("10")) == Decimal("900")
    with pytest.raises(ValueError):
        apply_discount(Decimal("1000"), Decimal("150"))
