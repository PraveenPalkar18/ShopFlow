from decimal import Decimal

from app.formatting import format_money
from app.models import CartItem


def money(value: float | Decimal) -> float:
    return format_money(value)


def calculate_total(items: list[CartItem]) -> float:
    return money(sum((Decimal(str(item.product.price)) * item.quantity for item in items), Decimal(0)))


def calculate_discount(
    subtotal: float, discount_type: str, discount_value: float
) -> tuple[float, float]:
    subtotal_amount = Decimal(str(subtotal))
    value = Decimal(str(discount_value))
    if discount_type == "percentage":
        discount = subtotal_amount * value / Decimal(100)
    else:
        discount = min(value, subtotal_amount)
    discount_amount = money(discount)
    total = money(subtotal_amount - Decimal(str(discount_amount)))
    return discount_amount, total
