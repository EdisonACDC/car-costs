"""What owning the car costs, without comparing it with another one (0.5.0b10).

The next fixed cost (road tax, insurance, service) from the day each one is due, every year,
and the total cost of ownership: energy + fixed costs + the purchase, at most per month and per km.
The purchase counts as the instalments paid so far when there is a payment plan; otherwise it is
spread over the years the car is meant to be kept (8 unless changed), and not at all when a yearly
depreciation is already among the fixed costs.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from homeassistant.util import dt as dt_util

from .const import (
    COMPARE_OLD,
    CONF_EXTRA_INVESTMENT,
    CONF_NEW_DEPRECIATION,
    CONF_NEW_INSURANCE,
    CONF_NEW_INSURANCE_DUE,
    CONF_NEW_MAINTENANCE,
    CONF_NEW_MAINTENANCE_DUE,
    CONF_NEW_TAX,
    CONF_NEW_TAX_DUE,
    CONF_OLD_CAR_SALE_PRICE,
    CONF_OWN_YEARS,
    CONF_PURCHASE_PRICE,
    CONF_SHOW_TCO,
)
from .tracker import CarCostTracker, Summary

FIXED = (
    ("tax", CONF_NEW_TAX, CONF_NEW_TAX_DUE),
    ("insurance", CONF_NEW_INSURANCE, CONF_NEW_INSURANCE_DUE),
    ("maintenance", CONF_NEW_MAINTENANCE, CONF_NEW_MAINTENANCE_DUE),
)
DAYS_A_MONTH = 30.44


def _number(value: Any) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def _same_day(due: date, year: int) -> date:
    """29 February in a year without it: the 28th."""
    try:
        return due.replace(year=year)
    except ValueError:
        return due.replace(year=year, day=28)


def next_due(due: date, today: date) -> date:
    """The day it is due next: the same day of a later year, until it is not past."""
    if due >= today:
        return due
    when = _same_day(due, today.year)
    return when if when >= today else _same_day(due, today.year + 1)


def next_fixed(values: dict[str, Any], today: date) -> dict[str, Any] | None:
    """{"kind", "date", "amount"} of the fixed cost due first, of those with a day and an amount."""
    coming: list[dict[str, Any]] = []
    for kind, amount_key, due_key in FIXED:
        amount = _number(values.get(amount_key))
        raw = values.get(due_key)
        due = dt_util.parse_date(str(raw)) if raw else None
        if amount > 0 and due is not None:
            when = next_due(due, today).isoformat()
            coming.append({"kind": kind, "date": when, "amount": amount})
    return min(coming, key=lambda c: c["date"]) if coming else None


def tco(values: dict[str, Any], s: Summary, plan: dict[str, Any] | None) -> dict[str, Any] | None:
    """Energy + fixed costs + purchase so far, and per month and per km. None when not wanted."""
    if not values.get(CONF_SHOW_TCO):
        return None
    days = max(1, s.days)
    fixed = sum(_number(values.get(k)) for _, k, _ in FIXED) + _number(
        values.get(CONF_NEW_DEPRECIATION)
    )
    fixed_so_far = fixed * s.days / 365
    if _number(values.get(CONF_NEW_DEPRECIATION)) > 0 and plan is None:
        purchase, how = 0.0, "depreciation"
    else:
        # what the car costs, less the old one sold, over the years it is kept: never what has
        # been paid so far over the days gone (a down payment in the first month)
        years = _number(values.get(CONF_OWN_YEARS)) or 8
        price = _number(values.get(CONF_PURCHASE_PRICE))
        old = _number(values.get(CONF_OLD_CAR_SALE_PRICE))
        if plan is not None:
            price, old = float(plan["total"]) or price, max(float(plan["old_car"]), old)
        price = max(0.0, price + _number(values.get(CONF_EXTRA_INVESTMENT)) - old)
        purchase, how = price * s.days / (years * 365), "spread"
    total = s.energy_cost + fixed_so_far + purchase
    return {
        "energy": round(s.energy_cost, 2),
        "fixed": round(fixed_so_far, 2),
        "purchase": round(purchase, 2),
        "purchase_how": how,
        "years": _number(values.get(CONF_OWN_YEARS)) or 8,
        "total": round(total, 2),
        "per_month": round(total / days * DAYS_A_MONTH, 2) if s.days >= 7 else None,
        "per_km": round(total / s.km_driven, 3) if s.km_driven >= 1 else None,
    }


def of(tracker: CarCostTracker, s: Summary, plan: dict[str, Any] | None) -> dict[str, Any]:
    """What the overview shows of it."""
    keys = [k for _, a, d in FIXED for k in (a, d)] + [
        CONF_NEW_DEPRECIATION,
        CONF_OWN_YEARS,
        CONF_PURCHASE_PRICE,
        CONF_EXTRA_INVESTMENT,
        CONF_SHOW_TCO,
    ]
    values = {k: tracker.opt(k) for k in keys}
    if tracker.compare == COMPARE_OLD:
        values[CONF_OLD_CAR_SALE_PRICE] = tracker.opt(CONF_OLD_CAR_SALE_PRICE)
    return {
        "next_fixed": next_fixed(values, dt_util.now().date()),
        "tco": tco(values, s, plan),
    }
