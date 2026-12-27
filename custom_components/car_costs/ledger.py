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
* A fill the tank saw belongs to one receipt only (0.5.6b4). Litres of a stretch with no drive
  are "unassigned", never dropped. After a full tank, what is left is the capacity less what was
  used since. An account that cannot be right is worked out from the levels instead, and said.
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
# the limits of a believable account (0.5.6b4)
OVER = 1.1  # of the capacity: more cannot be left in the tank
APART = 0.2  # of the capacity: between the litres worked out and the car's level
LOW = 0.5  # of the board computer's average: the fuel used cannot be less
MISSED = 0.1  # of the capacity: a jump of the level this big with no receipt is a lost one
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
    initial: float = 0.0  # there with no receipt: what came with the car, or a lost one
    unassigned: float = 0.0  # of the used, on no drive


@dataclass
class Book:
    fuel: Account
    electricity: Account
    real_cost: float
    days: dict[str, dict[str, float]]
    meter: dict[str, Any]  # a copy, with the litres corrected and a cost on each leg and trip
    # why the account is to be checked: "tank", "level", "consumption", "battery"; empty: fine
    check: list[str] = field(default_factory=list)
    worked_out: dict[str, float] = field(default_factory=dict)  # the values that failed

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


def _match(refuels: list[dict[str, Any]], seen: list[list[Any]], tank: float) -> dict[int, int]:
    """Receipt → fill the tank saw, one to one and both in time order: as many as possible, on
    the same day before a day apart, then the jump nearest to the litres."""
    days = [_noon(str(e.get("date") or "")).date() for e in refuels]
    read = [datetime.fromisoformat(f[0]).date() for f in seen]
    best: dict[tuple[int, int], tuple[tuple[int, int, float], tuple[int, int], bool]] = {}
    nothing = (0, 0, 0.0)
    for i in range(len(refuels) + 1):
        for j in range(len(seen) + 1):
            found = [(nothing, (0, 0), False)]
            if i:
                found.append((best[i - 1, j][0], (i - 1, j), False))
            if j:
                found.append((best[i, j - 1][0], (i, j - 1), False))
            if i and j and (apart := abs((days[i - 1] - read[j - 1]).days)) <= 1:
                n, same, off = best[i - 1, j - 1][0]
                jump = float(seen[j - 1][1]) / 100 * tank
                off -= abs(jump - float(refuels[i - 1]["liters"])) if tank else 0.0
                found.append(((n + 1, same + (apart == 0), off), (i - 1, j - 1), True))
            best[i, j] = max(found, key=lambda f: f[0])
    pairs: dict[int, int] = {}
    at = (len(refuels), len(seen))
    while at != (0, 0):
        _score, back, paired = best[at]
        if paired:
            pairs[back[0]] = back[1]
        at = back
    return pairs


def full_fills(
    log: list[dict[str, Any]], meter: dict[str, Any], tank: float = 0.0
) -> tuple[list[tuple[datetime, int]], list[datetime]]:
    """(when, place in the refuels) of each fill that left the tank full, written by hand or
    read on the tank; and when the tank saw a fill that has no receipt."""
    refuels = [e for e in log if e["kind"] == KIND_REFUEL]
    seen = meter.get("fills", [])
    pairs = _match(refuels, seen, tank)
    found: list[tuple[datetime, int]] = []
    last: datetime | None = None
    for i, entry in enumerate(refuels):
        read = seen[pairs[i]] if i in pairs else None
        when = datetime.fromisoformat(read[0]) if read else _noon(str(entry.get("date") or ""))
        last = when = max(when, last) if last else when
        level = entry.get("level_after")
        if level is None and read and len(read) > 2:
            level = read[2]
        if level is not None and float(level) >= FULL:
            found.append((when, i))
    lost = [
        datetime.fromisoformat(f[0])
        for j, f in enumerate(seen)
        if j not in pairs.values() and float(f[1]) / 100 >= MISSED
    ]
    return found, lost


@dataclass
class Litres:
    """What the receipts and the car's average say of the units."""

    better: bool = False  # than the tank's per cents
    empty: list[tuple[str, float]] = field(default_factory=list)  # (day, L) with no drive
    full: tuple[datetime, int] | None = None  # the last full tank


def _correct_litres(
    units: list[dict[str, Any]], log: list[dict[str, Any]], meter: dict[str, Any], tank: float
) -> Litres:
    """Put the true litres on the units."""
    refuels = [e for e in log if e["kind"] == KIND_REFUEL]
    full, lost = full_fills(log, meter, tank)
    out = Litres(full=full[-1] if full else None)
    measured: set[int] = set()
    for (since, first), (until, last) in zip(full, full[1:], strict=False):
        if any(since < at < until for at in lost):
            continue  # a receipt is missing: these are not all the litres of the stretch
        true = sum(float(e["liters"]) for e in refuels[first + 1 : last + 1])
        inside = [u for u in units if since < u["at"] <= until]
        out.better = True
        for key in ("l", "petrol_km", "km"):
            total = sum(float(u["leg"].get(key, 0.0)) for u in inside)
            if total > 0:
                for unit in inside:
                    unit["leg"]["l"] = true * float(unit["leg"].get(key, 0.0)) / total
                measured.update(map(id, inside))
                break
        else:
            out.empty.append((until.date().isoformat(), true))
    after = full[-1][0] if full else None
    for unit in units:
        trip = unit["trip"]
        if id(unit) in measured or trip is None or not trip.get("car_l100"):
            continue
        if after is None or unit["at"] > after:
            unit["leg"]["l"] = float(trip["car_l100"]) * float(unit["leg"]["km"]) / 100
            out.better = True
    return out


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
    tank: float = 0.0,
    battery: float = 0.0,
    board: float | None = None,
    km: float = 0.0,
) -> Book:
    """The account. `fuel` and `electricity`: what the levels say (consumption.py); `tank` and
    `battery`: the capacities; `board`: the board computer's L/100 km over the `km`. An account
    that cannot be right is made again from the levels, and says why."""

    def run(correct: bool) -> Book:
        return _account_of(
            log,
            meter,
            fuel,
            electricity,
            correct=correct,
            efficiency=efficiency,
            home_daily=home_daily,
            home=home,
            today=today,
            rises=rises,
            begun=begun,
            sizes=(tank, battery),
        )

    def thirsty(book: Book) -> bool:
        return bool(board and km >= 50 and book.fuel.used / km * 100 < board * LOW)

    book = run(True)
    failed, values = list(book.check), dict(book.worked_out)
    if thirsty(book):
        failed.append("consumption")
        values["consumption"] = round(book.fuel.used / km * 100, 2)
    if failed:
        book = run(False)
        # the levels are right by construction, but they may still use too little
        if thirsty(book) and "consumption" not in failed:
            failed.append("consumption")
        book.check, book.worked_out = failed, values
    return book


def _account_of(
    log: list[dict[str, Any]],
    meter: dict[str, Any],
    fuel: consumption.Energy,
    electricity: consumption.Energy,
    *,
    correct: bool,
    efficiency: float,
    home_daily: dict[str, dict[str, float]],
    home: tuple[float, float],
    today: str,
    rises: dict[str, list[str]],
    begun: str,
    sizes: tuple[float, float],
) -> Book:
    meter = deepcopy(meter)
    units = _units(meter)
    tank_size, battery_size = sizes
    litres = _correct_litres(units, log, meter, tank_size) if correct else Litres()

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
    refuels = [e for e in log if e["kind"] == KIND_REFUEL]
    bought_l = sum(float(e["liters"]) for e in refuels)
    spent_l = sum(float(e["total_cost"]) for e in refuels)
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
    spent_kwh = sum(cost for _day, _kwh, cost in lots)
    bought_batt = sum(kwh for _day, kwh, _cost in lots) * efficiency
    standing = {
        day: float(v.get("idle_kwh", 0.0)) - float(v.get("pre_kwh", 0.0))
        for day, v in meter.get("days", {}).items()
    }
    check: list[str] = []
    worked_out: dict[str, float] = {}

    def settle(
        kind: str,
        size: float,
        source: consumption.Energy,
        drives: float,
        bought: float,
        unit: float,
        unseen: float,
    ) -> tuple[float, float]:
        """(there with no receipt, used on no drive): so that what was bought and what was
        there make what was used and what is left now."""
        level = source.stored
        truth = kind == "fuel" and litres.better
        came = 0.0 if truth else float(source.delivered or 0.0)
        if (
            truth and litres.full and size
        ):  # the tank was full then: what is left is what was not used
            when, i = litres.full
            since = sum(float(u["leg"].get("l", 0.0)) for u in units if u["at"] > when)
            left = size - since + sum(float(e["liters"]) for e in refuels[i + 1 :])
            left = max(0.0, min(left, size) if size else left)
        elif level is not None:
            left = float(level) + unseen
        else:
            drives_and_more = drives if truth else max(drives, float(source.used or 0.0) * unit)
            left = max(0.0, came + bought - drives_and_more)
        if size and left - unseen > size * (OVER if kind == "fuel" else 1.0) + 0.001:
            check.append("tank" if kind == "fuel" else "battery")
            worked_out[check[-1]] = round(left, 2)
            left = size + unseen
        if truth and size and level is not None and abs(left - unseen - level) > size * APART:
            check.append("level")
            worked_out["level"] = round(left - unseen, 2)
        initial = max(came, drives + left - bought)
        return initial, max(0.0, initial + bought - drives - left)

    before_l = float(fuel.before or 0.0)
    before_kwh = float(electricity.before or 0.0) * efficiency
    drives_l = before_l + sum(float(u["leg"].get("l", 0.0)) for u in units)
    drives_l += sum(liters for _day, liters in litres.empty)
    drives_kwh = before_kwh + sum(max(0.0, kwh) for kwh in standing.values())
    drives_kwh += sum(
        float(u["leg"].get("kwh", 0.0))
        + float(u["leg"].get("clim_kwh", u["leg"].get("pre_kwh", 0.0)))
        for u in units
    )
    initial_l, more_l = settle("fuel", tank_size, fuel, drives_l, bought_l, 1.0, unseen_l)
    initial_kwh, more_kwh = settle(
        "battery",
        battery_size,
        electricity,
        drives_kwh,
        bought_batt,
        efficiency,
        unseen_kwh * efficiency,
    )

    # what was there with no receipt goes out first and costs nothing, then what was bought
    tank, battery = Lots(), Lots()
    tank.add(initial_l, 0.0)
    battery.add(initial_kwh, 0.0)
    for e in refuels:
        tank.add(float(e["liters"]), e["total_cost"] / e["liters"] if e["liters"] else 0.0)
    for _day, kwh, cost in sorted(lots, key=lambda lot: lot[0]):
        battery.add(kwh * efficiency, cost / (kwh * efficiency) if kwh else 0.0)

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

    if before_l:
        spread(start, before_l, draw_l)
    if before_kwh:
        spread(str(electricity.since or today), before_kwh, draw_kwh)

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

    for day, liters in litres.empty:
        draw_l(day, liters)
    unassigned_l = sum(liters for _day, liters in litres.empty) + more_l
    if more_l > 0.001:
        full = litres.full
        draw_l(full[0].date().isoformat() if full else today, more_l)
    if more_kwh > 0.001:
        draw_kwh(today, more_kwh)

    def held(
        lots_: Lots,
        source: consumption.Energy,
        used: float,
        spent: float,
        unseen: float,
        initial: float,
        unassigned: float,
        truth: bool,
    ) -> Account:
        level = source.stored
        stored = lots_.amount if truth or level is None else max(0.0, lots_.amount - unseen)
        if level is None and stored <= 0.001:
            return Account(used, spent, initial=initial, unassigned=unassigned)
        value = round(lots_.value, 2)
        return Account(used, spent - value, stored, value, truth, initial, unassigned)

    fuel_account = held(
        tank, fuel, used_l, spent_l, unseen_l, initial_l, unassigned_l, litres.better
    )
    el_account = held(
        battery,
        electricity,
        used_kwh,
        spent_kwh,
        unseen_kwh * efficiency,
        initial_kwh,
        more_kwh,
        False,
    )
    real = round(
        round(spent_l + spent_kwh, 2)
        - (fuel_account.stored_value or 0.0)
        - (el_account.stored_value or 0.0),
        2,
    )
    return Book(fuel_account, el_account, real, days, meter, check, worked_out)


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
