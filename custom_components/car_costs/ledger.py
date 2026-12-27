"""The one account of the energy (0.5.6b3): the cost box, the periods, the trips, the charts and
the sensors all read it, so the same figure is the same everywhere.

* What is bought goes into the tank and the battery in the order it was bought, each lot with its
  own price; what came with the car goes in first and costs nothing. What is used is taken out
  in the same order, so a day costs what it cost, whatever is bought later.
  Real cost = spent − what is left in the tank − what is left in the battery.
* Electricity is counted in kWh of the battery when the car says its battery level: a kWh of
  the socket puts in ``efficiency`` of one, so a kWh of the battery costs the socket price
  divided by it. Without the level nothing is known of the battery: the kWh of the socket.
* Litres, in this order of trust: the pump's receipts between two full tanks (the truth of that
  stretch, shared among its drives); after the last full tank the car's own average of a trip
  times its km; else the tank's per cents times the capacity.
* The units are the legs of the trips; the days the recorder no longer has are units of their own.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from typing import Any

from homeassistant.util import dt as dt_util

from . import consumption, kmmeter
from .const import KIND_CHARGE, KIND_REFUEL

FULL = 98.0  # % of tank after a fill: the tank is full
DAY_KEYS = ("km", "ev_km", "petrol_km", "l", "kwh", "clim_kwh", "idle_kwh", "cost")


@dataclass
class Lots:
    """The tank or the battery as lots [amount, price], the oldest first."""

    lots: list[list[float]] = field(default_factory=list)

    def add(self, amount: float, price: float) -> None:
        if amount > 0:
            self.lots.append([amount, price])

    def take(self, amount: float) -> float:
        """Take out `amount`, the oldest first; what it cost. More than there is costs nothing."""
        cost = 0.0
        for lot in self.lots:
            if amount <= 0:
                break
            part = min(lot[0], amount)
            lot[0] -= part
            amount -= part
            cost += part * lot[1]
        return cost

    @property
    def amount(self) -> float:
        return sum(lot[0] for lot in self.lots)

    @property
    def value(self) -> float:
        return sum(lot[0] * lot[1] for lot in self.lots)


@dataclass
class Account:
    """One kind of energy: used (litres, or kWh of the battery) and what is left."""

    used: float = 0.0
    cost: float = 0.0  # of the used
    stored: float | None = None
    stored_value: float | None = None
    estimated: bool = False  # what is left was worked out, not read on the tank


@dataclass
class Book:
    fuel: Account
    electricity: Account
    real_cost: float
    days: dict[str, dict[str, float]]
    meter: dict[str, Any]  # a copy, with the litres corrected and a cost on each leg and trip

    def between(self, first: str, last: str) -> dict[str, float]:
        """The days from `first` to `last` (ISO dates), added up."""
        out = dict.fromkeys(DAY_KEYS, 0.0)
        for day, values in self.days.items():
            if first <= day <= last:
                for key in DAY_KEYS:
                    out[key] += values[key]
        return out


def _noon(day: str) -> datetime:
    parsed = dt_util.parse_date(day) or dt_util.now().date()
    return datetime.combine(parsed, time(12), tzinfo=dt_util.get_default_time_zone())


def _units(meter: dict[str, Any]) -> list[dict[str, Any]]:
    """What used energy, oldest first: the legs, and the days from before the legs."""
    legs = []
    for trip in meter.get("trips", []):
        for leg in trip.get("legs") or [trip]:
            legs.append(
                {
                    "leg": leg,
                    "trip": trip,
                    "at": datetime.fromisoformat(leg["end"]),
                    "day": leg["end"][:10],
                }
            )
    cut = min((u["day"] for u in legs), default="9999")
    days = [
        {"leg": dict(values), "trip": None, "at": _noon(day), "day": day}
        for day, values in meter.get("days", {}).items()
        if day < cut
    ]
    for unit in days:
        unit["leg"]["km"] = unit["leg"]["ev_km"] + unit["leg"]["petrol_km"]
        unit["leg"]["kwh"] = unit["leg"].get("kwh", 0.0)
    return sorted(days + legs, key=lambda u: u["at"])


def full_fills(log: list[dict[str, Any]], meter: dict[str, Any]) -> list[tuple[datetime, int]]:
    """(when, place in the refuels) of each fill that left the tank full: written by hand, or
    read on the tank that day."""
    refuels = [e for e in log if e["kind"] == KIND_REFUEL]
    seen = [
        (datetime.fromisoformat(f[0]), float(f[2]))
        for f in meter.get("fills", [])
        if len(f) > 2 and f[2] is not None
    ]
    found = []
    for i, entry in enumerate(refuels):
        day = str(entry.get("date") or "")
        read = next(
            ((at, level) for at, level in seen if abs((at.date() - _noon(day).date()).days) <= 1),
            None,
        )
        level = entry.get("level_after")
        if level is None and read:
            level = read[1]
        if level is not None and float(level) >= FULL:
            found.append((read[0] if read else _noon(day), i))
    return found


def _correct_litres(
    units: list[dict[str, Any]], log: list[dict[str, Any]], meter: dict[str, Any]
) -> bool:
    """Put the true litres on the units. True: something better than the tank's per cents."""
    refuels = [e for e in log if e["kind"] == KIND_REFUEL]
    full = full_fills(log, meter)
    measured: set[int] = set()
    for (since, first), (until, last) in zip(full, full[1:], strict=False):
        true = sum(float(e["liters"]) for e in refuels[first + 1 : last + 1])
        inside = [u for u in units if since < u["at"] <= until]
        for key in ("l", "petrol_km", "km"):
            total = sum(float(u["leg"].get(key, 0.0)) for u in inside)
            if total > 0:
                for unit in inside:
                    unit["leg"]["l"] = true * float(unit["leg"].get(key, 0.0)) / total
                measured.update(map(id, inside))
                break
    after = full[-1][0] if full else None
    better = bool(measured)
    for unit in units:
        trip = unit["trip"]
        if id(unit) in measured or trip is None or not trip.get("car_l100"):
            continue
        if after is None or unit["at"] > after:
            unit["leg"]["l"] = float(trip["car_l100"]) * float(unit["leg"]["km"]) / 100
            better = True
    return better


def build(
    log: list[dict[str, Any]],
    meter: dict[str, Any],
    fuel: consumption.Energy,
    electricity: consumption.Energy,
    *,
    efficiency: float,
    home_daily: dict[str, dict[str, float]],
    home: tuple[float, float],
    today: str,
    rises: dict[str, list[str]],
    begun: str = "",
) -> Book:
    """The account. `fuel` and `electricity`: what the levels say (consumption.py)."""
    meter = deepcopy(meter)
    units = _units(meter)
    better = _correct_litres(units, log, meter)

    if electricity.stored is None:
        efficiency = 1.0

    def seen(entry: dict[str, Any], key: str) -> bool:
        """A fill of today is not in the level until the sensor has seen it."""
        return consumption._in_reading(entry, rises.get(key, []), today)  # noqa: SLF001

    unseen_l = sum(
        float(e["liters"]) for e in log if e["kind"] == KIND_REFUEL and not seen(e, "fuel")
    )
    unseen_kwh = sum(
        float(e["kwh"]) for e in log if e["kind"] == KIND_CHARGE and not seen(e, "battery")
    )
    tank, battery = Lots(), Lots()
    tank.add(float(fuel.delivered or 0.0), 0.0)
    battery.add(float(electricity.delivered or 0.0), 0.0)
    bought_l = spent_l = 0.0
    for e in log:
        if e["kind"] == KIND_REFUEL:
            tank.add(float(e["liters"]), e["total_cost"] / e["liters"] if e["liters"] else 0.0)
            bought_l += float(e["liters"])
            spent_l += float(e["total_cost"])
    lots: list[tuple[str, float, float]] = [
        (str(e.get("date") or ""), float(e["kwh"]), float(e["total_cost"]))
        for e in log
        if e["kind"] == KIND_CHARGE
    ]
    counted = 0.0
    for day, value in home_daily.items():
        lots.append((day, float(value["kwh"]), float(value["cost"])))
        counted += float(value["kwh"])
    if (rest := home[0] - counted) > 0.001:  # counted by the meter, the day not kept
        lots.append(("", rest, home[1] - sum(float(v["cost"]) for v in home_daily.values())))
    spent_kwh = 0.0
    for _day, kwh, cost in sorted(lots, key=lambda lot: lot[0]):
        battery.add(kwh * efficiency, cost / (kwh * efficiency) if kwh else 0.0)
        spent_kwh += cost

    days: dict[str, dict[str, float]] = {}

    def day_of(day: str) -> dict[str, float]:
        return days.setdefault(day, dict.fromkeys(DAY_KEYS, 0.0))

    used_l = used_kwh = 0.0

    def draw_l(day: str, liters: float) -> float:
        nonlocal used_l
        cost = tank.take(liters)
        used_l += liters
        day_of(day)["l"] += liters
        day_of(day)["cost"] += cost
        return cost

    def draw_kwh(day: str, kwh: float, key: str = "kwh") -> float:
        nonlocal used_kwh
        cost = battery.take(kwh)
        used_kwh += kwh
        day_of(day)[key] += kwh
        day_of(day)["cost"] += cost
        return cost

    # the km before the first reading of the levels
    start = str(fuel.since or electricity.since or today)

    def spread(until: str, amount: float, draw: Any) -> None:
        """Evenly over the days from the car's first one, so no day carries them all."""
        first, last = dt_util.parse_date(begun), dt_util.parse_date(until)
        days_ = (last - first).days if first and last else 0
        if first is None or days_ < 1:
            draw(until, amount)
            return
        for i in range(days_):
            draw((first + timedelta(days=i)).isoformat(), amount / days_)

    if fuel.before:
        spread(start, float(fuel.before), draw_l)
    if electricity.before:
        until = str(electricity.since or today)
        spread(until, float(electricity.before) * efficiency, draw_kwh)

    standing = {
        day: float(v.get("idle_kwh", 0.0)) - float(v.get("pre_kwh", 0.0))
        for day, v in meter.get("days", {}).items()
    }
    for unit in units:
        leg, day = unit["leg"], unit["day"]
        clim = float(leg.get("clim_kwh", leg.get("pre_kwh", 0.0)))
        cost = draw_l(day, float(leg.get("l", 0.0)))
        cost += draw_kwh(day, float(leg.get("kwh", 0.0)))
        cost += draw_kwh(day, clim, "clim_kwh")
        leg["cost"] = cost
        into = day_of(day)
        for key in ("km", "ev_km", "petrol_km"):
            into[key] += float(leg.get(key, 0.0))
    for day, kwh in standing.items():
        if kwh > 0:
            draw_kwh(day, kwh, "idle_kwh")
    for trip in meter.get("trips", []):
        if legs := trip.get("legs"):
            trip["l"] = sum(leg.get("l", 0.0) for leg in legs)
            trip["cost"] = sum(leg.get("cost", 0.0) for leg in legs)

    def account(
        lots_: Lots,
        source: consumption.Energy,
        used: float,
        bought: float,
        unit: float,
        spent: float,
        truth: bool,
    ) -> tuple[Account, float]:
        """What the levels say was used and the drives do not show is taken out too (not when
        the litres are the true ones: then what is left is what was not used). `unit`: of
        what consumption.py calls used, the part that is one of the account."""
        level = source.stored
        rest = 0.0
        if not truth:
            if level is None:
                rest = float(source.used or 0.0) * unit - used
            else:
                rest = float(source.delivered or 0.0) + bought - float(level) - used
        if rest > 0.001:
            draw = draw_l if lots_ is tank else draw_kwh
            draw(today, rest)
            used += rest
        stored = lots_.amount if truth or level is None else float(level)
        if level is None and stored <= 0.001:
            held = Account(used, spent)
        else:
            value = round(lots_.value, 2)
            held = Account(used, spent - value, stored, value, truth)
        return held, max(0.0, rest)

    fuel_account, _rest = account(tank, fuel, used_l, bought_l - unseen_l, 1.0, spent_l, better)
    bought_batt = (sum(kwh for _d, kwh, _c in lots) - unseen_kwh) * efficiency
    el_account, _rest = account(
        battery, electricity, used_kwh, bought_batt, efficiency, spent_kwh, False
    )
    real = round(
        round(spent_l + spent_kwh, 2)
        - (fuel_account.stored_value or 0.0)
        - (el_account.stored_value or 0.0),
        2,
    )
    return Book(fuel_account, el_account, real, days, meter)


def trips(book: Book, place: Any = None) -> list[dict[str, Any]]:
    """The last trips with their cost; None while their km wait to be told apart."""
    out = kmmeter.trips(book.meter, place=place)
    for trip in out:
        cost = trip.get("cost")
        unknown = trip["kind"] == "unknown" or cost is None
        trip["cost"] = None if unknown else round(float(cost or 0.0), 2)
    return out


def by_day(book: Book) -> list[dict[str, Any]]:
    """For the charts of the km and the consumption: the account's days, rounded."""
    raw = book.meter.get("days", {})
    out = []
    for day, v in sorted(book.days.items()):
        values = {
            "km": v["km"],
            "ev_km": v["ev_km"],
            "petrol_km": v["petrol_km"],
            "kwh": v["kwh"],
            "l": v["l"],
            "idle_kwh": v["idle_kwh"] + v["clim_kwh"],  # standing, the climate too
            "climate_kwh": float(raw.get(day, {}).get("climate_kwh", 0.0)),
        }
        if any(values.values()):
            out.append({"date": day, **{k: round(x, 2) for k, x in values.items()}})
    return out
