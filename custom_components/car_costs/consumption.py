"""The energy the km driven really used, not what was bought.

A tank filled yesterday is money spent, but most of it is still in the tank. So:

* the first refuel (and the first charge) from the start date only sets the reference point, as in
  the full-to-full method;
* with the car's level sensor: used = bought after the reference - (level now - level after the
  reference) x capacity;
* petrol or diesel without a sensor: full to full, the litres of the later refuels;
* when neither is possible yet, what was spent is what counts, and it is said so.

Used energy is valued at the average price paid.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .const import KIND_CHARGE, KIND_REFUEL, MIN_SPLIT_KM, TYPE_COMBUSTION, TYPE_ELECTRIC

_LOGGER = logging.getLogger(__name__)

BASIS_LEVEL = "level"  # from the car's tank or battery sensor
BASIS_FULL = "full"  # full to full
BASIS_WAITING = "waiting"  # a second full tank is needed; until then what was spent
BASIS_SPENT = "spent"  # nothing better can be known

# After a fill the highest level seen until then is the level it left behind.
WINDOW = timedelta(hours=36)


@dataclass
class Energy:
    """Petrol/diesel (litres) or electricity (kWh)."""

    used: float
    used_cost: float
    basis: str = BASIS_SPENT
    assumed_full: bool = False  # the level after the reference fill is not known: taken as 100 %
    stored: float | None = None  # in the tank / battery now
    stored_value: float | None = None


def reference(log: list[dict[str, Any]], kind: str, start: str) -> dict[str, Any] | None:
    """The first fill of this kind from the start date (the log is in the order of the days)."""
    return next((e for e in log if e["kind"] == kind and (e.get("date") or "") >= start), None)


def _scaled(used: float, covered: float | None, km: float) -> float:
    """What was used over the measured km, for all the km driven."""
    used = max(0.0, used)
    if covered is not None and MIN_SPLIT_KM <= covered < km:
        return used / covered * km
    return used


def _since(entry: dict[str, Any], odometer: float | None) -> float | None:
    at = entry.get("odometer")
    return odometer - at if at and odometer else None


def energy(
    log: list[dict[str, Any]],
    kind: str,
    *,
    start: str,
    km: float,
    odometer: float | None,
    capacity: float,
    level: float | None,
    ref_levels: dict[str, float],
    extra: float = 0.0,  # home charging counted by the meter: kWh ...
    extra_cost: float = 0.0,  # ... and what it cost
    extra_by_day: dict[str, dict[str, float]] | None = None,
    possible: bool = True,
) -> Energy:
    amount = "liters" if kind == KIND_REFUEL else "kwh"
    fills = [e for e in log if e["kind"] == kind]
    bought = sum(e[amount] for e in fills) + extra
    cost = sum(e["total_cost"] for e in fills) + extra_cost
    price = cost / bought if bought > 0 else None
    result = Energy(used=bought, used_cost=cost)
    if not possible:
        return result
    if level is not None and capacity > 0:
        result.stored = level / 100 * capacity
        result.stored_value = None if price is None else result.stored * price
    ref = reference(log, kind, start)
    if ref is None or price is None:
        return result
    later = fills[fills.index(ref) + 1 :]
    added = sum(e[amount] for e in later)
    if level is not None and capacity > 0:
        after = ref.get("level_after", ref_levels.get(ref["id"]))
        result.assumed_full = after is None
        before = sum(
            v["kwh"] for day, v in (extra_by_day or {}).items() if day < (ref.get("date") or "")
        )
        added += max(0.0, extra - before)
        used = added - (level - (100.0 if after is None else float(after))) / 100 * capacity
        result.used = _scaled(used, _since(ref, odometer), km)
        result.basis = BASIS_LEVEL
    elif kind == KIND_REFUEL:
        if not later:
            result.basis = BASIS_WAITING
            return result
        last = later[-1].get("odometer")
        result.used = _scaled(added, _since(ref, last), km)
        result.basis = BASIS_FULL
    else:
        return result  # charges seldom fill the battery: without a sensor there is no method
    result.used_cost = result.used * price
    return result


def split(
    log: list[dict[str, Any]],
    vehicle_type: str,
    *,
    start: str,
    km: float,
    odometer: float | None,
    tank: float,
    battery: float,
    levels: dict[str, float | None],
    ref_levels: dict[str, float],
    home_kwh: float,
    home_cost: float,
    home_daily: dict[str, dict[str, float]],
) -> tuple[Energy, Energy]:
    """(fuel, electricity)."""
    common: dict[str, Any] = {
        "start": start,
        "km": km,
        "odometer": odometer,
        "ref_levels": ref_levels,
    }
    fuel = energy(
        log,
        KIND_REFUEL,
        capacity=tank,
        level=levels.get("fuel"),
        possible=vehicle_type != TYPE_ELECTRIC,
        **common,
    )
    electricity = energy(
        log,
        KIND_CHARGE,
        capacity=battery,
        level=levels.get("battery"),
        extra=home_kwh,
        extra_cost=home_cost,
        extra_by_day=home_daily,
        possible=vehicle_type != TYPE_COMBUSTION,
        **common,
    )
    return fuel, electricity


def window(entry: dict[str, Any], log: list[dict[str, Any]]) -> tuple[datetime, datetime] | None:
    """When the level left by this fill can be seen: its day, and the next morning if no other
    fill came then."""
    day = dt_util.parse_date(entry.get("date") or "")
    if day is None:
        return None
    start = datetime.combine(day, time.min, tzinfo=dt_util.get_default_time_zone())
    next_day = (day + timedelta(days=1)).isoformat()
    other = any(e["kind"] == entry["kind"] and e.get("date") == next_day for e in log)
    return start, start + (timedelta(days=1) if other else WINDOW)


async def highest_recorded(
    hass: HomeAssistant, entity_id: str, start: datetime, end: datetime
) -> float | None:
    """The highest value the recorder has for a level sensor in that time."""
    if "recorder" not in hass.config.components or start >= dt_util.now():
        return None
    from homeassistant.components.recorder import history  # noqa: PLC0415
    from homeassistant.helpers.recorder import get_instance  # noqa: PLC0415

    states = await get_instance(hass).async_add_executor_job(
        history.state_changes_during_period,
        hass,
        dt_util.as_utc(start),
        dt_util.as_utc(min(end, dt_util.now())),
        entity_id,
        True,  # no attributes
        False,  # oldest first
        None,
        False,  # not the value from before: it may belong to the fill before
    )
    values = []
    for state in states.get(entity_id.lower(), []):
        try:
            value = float(state.state)
        except ValueError:
            continue
        if 0 <= value <= 100:
            values.append(value)
    return max(values, default=None)
