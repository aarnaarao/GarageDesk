"""Money and lateness helpers. Responses call these every time, so totals can never go out of sync."""
from datetime import date

GST_RATE = 0.18


def line_total(line) -> float:
    return round(line["qty"] * line["unitPrice"], 2)


def subtotal(lines) -> float:
    return round(sum(line_total(l) for l in lines), 2)


def gst(lines) -> float:
    return round(subtotal(lines) * GST_RATE, 2)


def total(lines) -> float:
    return round(subtotal(lines) + gst(lines), 2)


def days_late(job) -> int:
    if job["status"] == "Delivered":
        return 0
    return max(0, (date.today() - date.fromisoformat(job["promisedDate"])).days)


def is_overdue(job) -> bool:
    return days_late(job) > 0


def is_unpaid(job) -> bool:
    return job["status"] in ("Ready", "Delivered") and not job.get("paidAt")
