"""Money maths with Decimal, never float. Responses call these every time, so totals can never go out of sync."""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

GST_RATE = Decimal("0.18")
CENT = Decimal("0.01")


def q(x: Decimal) -> Decimal:
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def line_total(qty: int, unit_price: Decimal) -> Decimal:
    return q(Decimal(qty) * unit_price)


def subtotal(lines) -> Decimal:
    return q(sum((line_total(l.qty, l.unit_price) for l in lines), Decimal("0")))


def gst(lines) -> Decimal:
    return q(subtotal(lines) * GST_RATE)


def total(lines) -> Decimal:
    return q(subtotal(lines) + gst(lines))


def days_late(status: str, promised: date, today: date | None = None) -> int:
    if status == "Delivered":
        return 0
    return max(0, ((today or date.today()) - promised).days)


def is_unpaid(status: str, paid_at) -> bool:
    return status in ("Ready", "Delivered") and paid_at is None
