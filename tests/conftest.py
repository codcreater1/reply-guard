from datetime import date

import pytest

from reply_guard.schema import Order


@pytest.fixture
def order() -> Order:
    return Order(
        order_id="A-10001",
        quantity=2,
        item="desk lamps",
        total=4990,
        shipping=490,
        status="shipped",
        ordered=date(2026, 3, 2),
        shipped=date(2026, 3, 4),
        delivery=date(2026, 3, 9),
        return_days=14,
        warranty_months=24,
    )
