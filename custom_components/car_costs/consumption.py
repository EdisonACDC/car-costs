"""The energy the km driven really used, not what was bought.

A tank filled yesterday is money spent, but most of it is still in the tank. Nothing is ever
assumed to be full: a fill whose level afterwards nobody knows is just litres put in.

* The starting point is the first real reading of the car's level sensor (or, earlier, a level
  written by hand in a refuel). From there on:
  used = bought since + (level then - level now) x capacity. No full tank is ever needed.
* The km before the starting point are an estimate: the board computer's average consumption,
  else the average measured since, else (and said so) what was bought before. Made once and
  kept (``Source.frozen``): it does not move with the board's average of today.
* A plug-in hybrid's average fuel consumption is already that of all its km, electric ones
  included: no electricity is added for the same km. An electric car never used more before
  the starting point than it charged before it.
* Without a sensor, two refuels with a level written by hand are measured the same way.
* Otherwise what was bought counts as used, and it is called "assumed".

The cost of what was used is what was spent less what is left of it in the car, at the average
price paid. What the car came with was never paid: it is used first and shown apart.
Electricity bought before the starting point is all used, but what was in the battery then.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .const import KIND_CHARGE, KIND_REFUEL, MIN_SPLIT_KM, TYPE_COMBUSTION, TYPE_ELECTRIC

BASIS_LEVEL = "level"  # measured from a starting level and the level now
BASIS_FULL = "full"  # measured between two levels written by hand (no sensor)
BASIS_SPENT = "spent"  # assumed: what was bought
MEASURED = (BASIS_LEVEL, BASIS_FULL)

BEFORE_BOARD = "board"  # the km before the starting point: the board computer's average
BEFORE_AVERAGE = "average"  # ... the average measured since
BEFORE_ASSUMED = "assumed"  # ... what was bought before

RISE = 3.0  # a level that goes up by this much (%) has seen a fill
AVERAGE_KM = 30  # km measured before their average says something about others


@dataclass
class Energy:
    """Petrol/diesel (litres) or electricity (kWh)."""

    used: float
    used_cost: float
    basis: str = BASIS_SPENT
    since: str | None = None  # the day of the starting point
    before: float | None = None  # of `used`: estimated for the km before the starting point
    before_km: float | None = None
    before_basis: str | None = None
    before_rate: float | None = None  # per 100 km, of the estimate for the km before
    stored: float | None = None  # in the tank / battery now
    stored_value: float | None = None  # of it, the part that was paid for
    delivered: float | None = None  # in the car when it came: not paid


@dataclass
class Source:
    """What is known about one kind of energy, besides the log."""

    capacity: float
    level: float | None = None  # now, %
    anchor: dict[str, Any] | None = None  # the sensor's first reading
    rises: list[str] = field(default_factory=list)  # days on which the level went up
    board: float | None = None  # the car's own average, per 100 km
    hybrid: bool = False  # electricity beside petrol: the fuel average covers all the km
    price: float = 0.0  # when nothing was ever bought
    extra: float = 0.0  # home charging counted by the meter: kWh ...
    extra_cost: float = 0.0  # ... and what it cost
    extra_by_day: dict[str, dict[str, float]] = field(default_factory=dict)
    # for the km before the starting point, the average used the first time, kept (0.5.0rc3):
    # {"board": L or kWh/100 km} or {"per_100": the average since}; the board's changes daily
    frozen: dict[str, Any] | None = None
    # %: a drop since the starting point below this, with nothing bought since, is the sensor's
    # noise and not litres (0.5.0rc9: the tank's 64 → 65 → 64 is 0 L, as in kmmeter.FUEL_STEP)
    noise: float = 0.0
    efficiency: float = 1.0  # of the kWh of the socket, the part that reaches the battery


def _paid_left(result: Energy, stored: float, bought: float, price: float, eff: float) -> None:
    """What is in the car now was paid up to what it took to put it there, and no more than
    was bought: the rest came with the car. The cost of the used is what is left of the money."""
    left = min(stored / eff, bought)
    result.stored = stored
    result.stored_value = round(left * price, 2) if price > 0 else None
    result.used_cost -= result.stored_value or 0.0


def _hand_level(fills: list[dict[str, Any]], start: str) -> int | None:
    """The first fill from the start date whose level afterwards was written by hand."""
    for i, e in enumerate(fills):
        if e.get("level_after") is not None and (e.get("date") or "") >= start:
            return i
    return None


def _in_reading(entry: dict[str, Any], rises: list[str], today: str) -> bool:
    """A fill of today counts once the sensor has seen it: until then the level is the old one."""
    day = entry.get("date") or ""
    return day != today or day in rises


def energy(
    log: list[dict[str, Any]],
    kind: str,
    source: Source,
    *,
    start: str,
    today: str,
    km: float,
    start_odometer: float,
    odometer: float | None,
    possible: bool = True,
) -> Energy:
    amount = "liters" if kind == KIND_REFUEL else "kwh"
    fills = [e for e in log if e["kind"] == kind]
    bought = sum(e[amount] for e in fills) + source.extra
    cost = sum(e["total_cost"] for e in fills) + source.extra_cost
    price = cost / bought if bought > 0 else source.price
    result = Energy(used=bought, used_cost=cost)
    if not possible:
        return result
    capacity, level = source.capacity, source.level
    if level is None or capacity <= 0:
        return _between_hand_levels(result, fills, amount, capacity, km, price, start, bought)
    stored = level / 100 * capacity
    eff = source.efficiency if kind == KIND_CHARGE else 1.0

    anchor = source.anchor
    hand = _hand_level(fills, start)
    if hand is not None and (anchor is None or (fills[hand].get("date") or "") < anchor["date"]):
        # a level written by hand before the sensor's first reading: an earlier starting point
        entry = fills[hand]
        since, from_level = entry.get("date") or start, float(entry["level_after"])
        from_odometer = entry.get("odometer") or start_odometer or None
        earlier, later = fills[: hand + 1], fills[hand + 1 :]
        home = sum(v["kwh"] for d, v in source.extra_by_day.items() if d > since)
    elif anchor is not None:
        since, from_level = anchor["date"], float(anchor["level"])
        from_odometer = anchor.get("odometer")
        later = [
            e
            for e in fills
            if (e.get("date") or "") > since
            or ((e.get("date") or "") == since and since in source.rises)
        ]
        earlier = [e for e in fills if e not in later]
        if anchor.get("home_kwh") is not None:
            home = source.extra - float(anchor["home_kwh"])
        else:
            home = sum(v["kwh"] for d, v in source.extra_by_day.items() if d > since)
    else:  # the sensor has not given a reading yet
        _paid_left(result, stored, bought, price, eff)
        return result
    home = min(max(0.0, home), source.extra)
    added = sum(e[amount] for e in later if _in_reading(e, source.rises, today)) + home
    drop = from_level - level
    if added <= 0 and drop < source.noise:
        drop = 0.0
    after = max(0.0, added + drop / 100 * capacity / eff)

    km_after = odometer - from_odometer if odometer and from_odometer else None
    km_before = max(0.0, from_odometer - start_odometer) if from_odometer else 0.0
    km_before = min(km_before, km)
    before = 0.0
    bought_before = sum(e[amount] for e in earlier) + source.extra - home
    then = from_level / 100 * capacity  # in the car at the starting point
    if kind == KIND_CHARGE:
        before = max(0.0, bought_before - then / eff)
        if before > 0:
            result.before, result.before_km = before, km_before
            result.before_basis = BEFORE_ASSUMED
    elif km_before >= 1:
        average = after / km_after * km_before if km_after and km_after >= AVERAGE_KM else 0.0
        kept = source.frozen or {}
        if kept.get("board"):  # the board's average as it was the first time: kept
            source = replace(source, board=float(kept["board"]))
        elif kept.get("per_100"):  # the average since, as it was the first time
            source = replace(source, board=None)
            average = float(kept["per_100"]) * km_before / 100
        result.before_rate = source.board or (average / km_before * 100 if average else None)
        if source.board:
            before, result.before_basis = source.board * km_before / 100, BEFORE_BOARD
        elif average > 0:
            before, result.before_basis = average, BEFORE_AVERAGE
        else:
            before, result.before_basis = bought_before, BEFORE_ASSUMED
        result.before, result.before_km = before, km_before
    result.basis, result.since = BASIS_LEVEL, since
    result.used = before + after
    _paid_left(result, stored, bought, price, eff)
    came = before * (eff if kind == KIND_CHARGE else 1.0) + then - bought_before * eff
    result.delivered = max(0.0, came)
    return result


def _between_hand_levels(
    result: Energy,
    fills: list[dict[str, Any]],
    amount: str,
    capacity: float,
    km: float,
    price: float,
    start: str,
    bought: float,
) -> Energy:
    """No sensor: between the first and the last refuel whose level was written by hand."""
    known = [
        i
        for i, e in enumerate(fills)
        if e.get("level_after") is not None and e.get("odometer") and (e.get("date") or "") >= start
    ]
    if len(known) < 2 or capacity <= 0:
        return result
    first, last = fills[known[0]], fills[known[-1]]
    covered = last["odometer"] - first["odometer"]
    if covered < MIN_SPLIT_KM:
        return result
    added = sum(e[amount] for e in fills[known[0] + 1 : known[-1] + 1])
    between = added + (first["level_after"] - last["level_after"]) / 100 * capacity
    if between <= 0:
        return result
    estimate = between / covered * max(0.0, km - covered)
    if amount == "kwh":  # never more than was charged before
        estimate = min(estimate, sum(e[amount] for e in fills[: known[0] + 1]))
    result.used = between + estimate
    _paid_left(result, max(0.0, bought - result.used), bought, price, 1.0)
    result.basis, result.since = BASIS_FULL, first.get("date")
    if km > covered:
        result.before_km = km - covered
        result.before = estimate
        result.before_basis = BEFORE_AVERAGE
    return result


def split(
    log: list[dict[str, Any]],
    vehicle_type: str,
    fuel: Source,
    electricity: Source,
    **known: Any,
) -> tuple[Energy, Energy]:
    """(fuel, electricity)."""
    electricity.hybrid = vehicle_type != TYPE_ELECTRIC
    return (
        energy(log, KIND_REFUEL, fuel, possible=vehicle_type != TYPE_ELECTRIC, **known),
        energy(log, KIND_CHARGE, electricity, possible=vehicle_type != TYPE_COMBUSTION, **known),
    )


async def recorded(
    hass: HomeAssistant, entity_id: str, start: datetime, end: datetime
) -> list[tuple[datetime, float]]:
    """The numbers the recorder has for a sensor in that time, oldest first."""
    if "recorder" not in hass.config.components or start >= end:
        return []
    from homeassistant.components.recorder import history  # noqa: PLC0415
    from homeassistant.helpers.recorder import get_instance  # noqa: PLC0415

    states = await get_instance(hass).async_add_executor_job(
        history.state_changes_during_period,
        hass,
        dt_util.as_utc(start),
        dt_util.as_utc(end),
        entity_id,
        True,  # no attributes
        False,  # oldest first
        None,
        True,  # also the value it had at the start
    )
    result = []
    for state in states.get(entity_id.lower(), []):
        try:
            value = float(state.state)
        except ValueError:
            continue
        result.append((state.last_updated, value))
    return result


async def recorded_states(
    hass: HomeAssistant, entity_id: str, start: datetime, end: datetime
) -> list[tuple[datetime, str]]:
    """The states (as text) the recorder has for an entity in that time, oldest first."""
    if "recorder" not in hass.config.components or start >= end:
        return []
    from homeassistant.components.recorder import history  # noqa: PLC0415
    from homeassistant.helpers.recorder import get_instance  # noqa: PLC0415

    states = await get_instance(hass).async_add_executor_job(
        history.state_changes_during_period,
        hass,
        dt_util.as_utc(start),
        dt_util.as_utc(end),
        entity_id,
        True,
        False,
        None,
        True,
    )
    return [(s.last_updated, s.state) for s in states.get(entity_id.lower(), [])]


async def recorded_positions(
    hass: HomeAssistant, entity_id: str, start: datetime, end: datetime
) -> list[tuple[datetime, tuple[float, float]]]:
    """Where a tracker was, as the recorder has it, oldest first."""
    if "recorder" not in hass.config.components or start >= end:
        return []
    from homeassistant.components.recorder import history  # noqa: PLC0415
    from homeassistant.helpers.recorder import get_instance  # noqa: PLC0415

    states = await get_instance(hass).async_add_executor_job(
        history.state_changes_during_period,
        hass,
        dt_util.as_utc(start),
        dt_util.as_utc(end),
        entity_id,
        False,  # with the attributes: the position is there
        False,
        None,
        True,
    )
    result = []
    for state in states.get(entity_id.lower(), []):
        lat, lon = state.attributes.get("latitude"), state.attributes.get("longitude")
        if isinstance(lat, int | float) and isinstance(lon, int | float):
            result.append((state.last_updated, (float(lat), float(lon))))
    return result
