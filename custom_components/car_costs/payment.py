"""How the car is paid: down payment, monthly instalments, balloon payment.

Nothing has to be entered month by month: an instalment is paid once its day has come. Only
amounts and dates are kept, never an account or contract number.

The payback stays on the whole investment; this only says how much of it has left the owner's
pocket so far, and what the old car pays.
"""

from __future__ import annotations

import calendar
from datetime import date
from typing import Any

from homeassistant.util import dt as dt_util

from .const import (
    COMPARE_OLD,
    CONF_EXTRA_INVESTMENT,
    CONF_OLD_CAR_SALE_PRICE,
    CONF_PAY_AMOUNT,
    CONF_PAY_BALLOON,
    CONF_PAY_BALLOON_OLD,
    CONF_PAY_COUNT,
    CONF_PAY_DOWN,
    CONF_PAY_DOWN_OLD,
    CONF_PAY_FIRST,
    CONF_PURCHASE_PRICE,
)
from .tracker import CarCostTracker

TOLERANCE = 0.5


def add_months(day: date, months: int) -> date:
    """The same day of a later month, or its last one (31 January -> 28 February)."""
    year, month = divmod(day.month - 1 + months, 12)
    year, month = day.year + year, month + 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def _number(values: dict[str, Any], key: str) -> float:
    try:
        return float(values.get(key) or 0)
    except (TypeError, ValueError):
        return 0.0


OLD_CAR_KEYS = (CONF_PAY_DOWN_OLD, CONF_PAY_BALLOON_OLD, CONF_OLD_CAR_SALE_PRICE)


def for_mode(values: dict[str, Any], mode: str) -> dict[str, Any]:
    """Without an old car its share counts for nothing (it stays saved, for a change of mind)."""
    if mode == COMPARE_OLD:
        return values
    return {**values, **dict.fromkeys(OLD_CAR_KEYS, 0.0)}


def has_plan(values: dict[str, Any]) -> bool:
    count, amount = _number(values, CONF_PAY_COUNT), _number(values, CONF_PAY_AMOUNT)
    return (
        _number(values, CONF_PAY_DOWN) > 0
        or count * amount > 0
        or (_number(values, CONF_PAY_BALLOON) > 0)
    )


def mismatches(values: dict[str, Any]) -> dict[str, Any]:
    """What does not add up: {"total": ...} against price + extra costs, {"old": ...} against
    the sale of the old car."""
    if not has_plan(values):
        return {}
    found: dict[str, Any] = {}
    paid = (
        _number(values, CONF_PAY_DOWN)
        + int(_number(values, CONF_PAY_COUNT)) * _number(values, CONF_PAY_AMOUNT)
        + _number(values, CONF_PAY_BALLOON)
    )
    price = _number(values, CONF_PURCHASE_PRICE) + _number(values, CONF_EXTRA_INVESTMENT)
    if abs(paid - price) > TOLERANCE:
        found["total"] = {"paid": round(paid, 2), "price": round(price, 2)}
    covered = _number(values, CONF_PAY_DOWN_OLD) + _number(values, CONF_PAY_BALLOON_OLD)
    sale = _number(values, CONF_OLD_CAR_SALE_PRICE)
    if abs(covered - sale) > TOLERANCE:
        found["old"] = {"covered": round(covered, 2), "sale": round(sale, 2)}
    return found


def plan_of(values: dict[str, Any], start: date, today: date) -> dict[str, Any] | None:
    if not has_plan(values):
        return None
    down, down_old = _number(values, CONF_PAY_DOWN), _number(values, CONF_PAY_DOWN_OLD)
    count, amount = int(_number(values, CONF_PAY_COUNT)), _number(values, CONF_PAY_AMOUNT)
    balloon = _number(values, CONF_PAY_BALLOON)
    balloon_old = _number(values, CONF_PAY_BALLOON_OLD)
    raw = values.get(CONF_PAY_FIRST)
    first = (dt_util.parse_date(str(raw)) if raw else None) or add_months(start, 1)
    paid = sum(1 for i in range(count) if add_months(first, i) <= today)
    balloon_date = add_months(first, count)
    balloon_paid = balloon > 0 and balloon_date <= today
    own_balloon = max(0.0, balloon - balloon_old)
    own_out = max(0.0, down - down_old) + paid * amount + (own_balloon if balloon_paid else 0)
    total = down + count * amount + balloon
    done = down + paid * amount + (balloon if balloon_paid else 0)
    result = {
        "down": down,
        "down_old": down_old,
        "down_own": max(0.0, down - down_old),
        "count": count,
        "paid_count": paid,
        "amount": amount,
        "first": first.isoformat(),
        "next": add_months(first, paid).isoformat() if paid < count else None,
        "remaining_rates": (count - paid) * amount,
        "balloon": balloon,
        "balloon_old": balloon_old,
        "balloon_own": own_balloon,
        "balloon_date": balloon_date.isoformat(),
        "balloon_paid": balloon_paid,
        "old_car": down_old + balloon_old,
        "own_out": own_out,
        "total": total,
        "paid_total": done,
        "progress_pct": done / total * 100 if total > 0 else 0.0,
    }
    rounded = {k: round(v, 2) if isinstance(v, float) else v for k, v in result.items()}
    return {**rounded, "mismatch": mismatches(values)}


def plan(tracker: CarCostTracker, today: date | None = None) -> dict[str, Any] | None:
    keys = (
        CONF_PAY_DOWN,
        CONF_PAY_DOWN_OLD,
        CONF_PAY_COUNT,
        CONF_PAY_AMOUNT,
        CONF_PAY_FIRST,
        CONF_PAY_BALLOON,
        CONF_PAY_BALLOON_OLD,
        CONF_PURCHASE_PRICE,
        CONF_EXTRA_INVESTMENT,
        CONF_OLD_CAR_SALE_PRICE,
    )
    values = for_mode({k: tracker.opt(k) for k in keys}, tracker.compare)
    return plan_of(values, tracker.start_date, today or dt_util.now().date())
