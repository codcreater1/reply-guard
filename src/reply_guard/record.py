"""The order as text. Models, people and prompts all see exactly this."""

from __future__ import annotations

from reply_guard.schema import Order


def money(cents: int) -> str:
    return f"{cents / 100:.2f} EUR"


def record_text(order: Order) -> str:
    voucher = f"{order.voucher_percent} %" if order.voucher_percent else "none"
    arrival = "Delivered" if order.status == "delivered" else "Expected delivery"
    return "\n".join(
        [
            f"- Order: {order.order_id}",
            f"- Item: {order.quantity} x {order.item}",
            f"- Total paid: {money(order.total)}, including shipping of {money(order.shipping)}",
            f"- Status: {order.status}",
            f"- Ordered: {order.ordered}",
            f"- Shipped: {order.shipped or 'not shipped'}",
            f"- {arrival}: {order.delivery or 'none'}",
            f"- Return window: {order.return_days} days after delivery",
            f"- Warranty: {order.warranty_months} months",
            f"- Refund issued: {money(order.refund) if order.refund else 'none'}",
            f"- Voucher issued: {voucher}",
            f"- Replacement sent: {'yes' if order.replacement else 'no'}",
        ]
    )
