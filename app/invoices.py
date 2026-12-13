from app.formatting import format_money
from app.models import Order


def build_invoice(order: Order) -> dict:
    redemption = order.coupon_redemption
    lines = [
        {
            "description": item.product_name,
            "quantity": item.quantity,
            "unit_price": format_money(item.unit_price),
            "line_total": format_money(item.unit_price * item.quantity),
        }
        for item in order.items
    ]
    return {
        "order_id": order.id,
        "customer_email": order.user.email,
        "status": order.status,
        "subtotal": (
            format_money(redemption.subtotal)
            if redemption is not None
            else format_money(order.total)
        ),
        "discount_amount": (
            format_money(redemption.discount_amount)
            if redemption is not None
            else 0
        ),
        "coupon_code": redemption.code if redemption is not None else None,
        "lines": lines,
        "total": format_money(order.total),
    }
