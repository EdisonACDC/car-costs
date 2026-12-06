"""Electric and petrol km MEASURED from the car's own readings (0.5.0rc3).

Between two readings of the car (MySkoda and the like) in which the km went up:

* only the battery went down: electric km; only the tank went down: petrol km; both: the km are
  divided by the energy, the kWh against the litres, each by its consumption per 100 km;
* the tank says whole per cents: its small drops are kept until they are more than 1 %, and a
  tank that goes back up by less than a fill (64 → 65 → 64) has not been filled;
* km in which nothing went down (a short trip, or a charge in between) wait for the next drop
  and are divided as that one;
* the battery that goes down while the km stay the same went to the climate or to standing:
  "Climate and stops", never to the km (with the climate on: the climate).

Each step is kept by day (km, kWh, L), so what was measured never changes afterwards. The km
before the first reading are an estimate, made once and kept: how much the charges before
could drive electrically, the rest on petrol.

Readings come in one by one (each sensor its own event); a step is only taken once they have
settled (``SETTLE`` seconds without news), also when rebuilt from the recorder's history.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

KEY = "km_meter"
SETTLE = 90  # seconds without news: one reading of the car
FUEL_STEP = 3.0  # % of tank: a drop counts once it is this much, and the next reading confirms it
HOLD_HOURS = 2.0  # a battery drop with the km the same is standing only if no km come within this
STANDBY_KW_DAY = 1.5  # kWh a day of standing with the car off
CLIMATE_KW = 5.0  # kW the climate takes at most, standing
RISE = 3.0  # % that has seen a fill or a charge (as consumption.RISE)
CHECK_KWH = 1.0  # a charge below this is "to be checked": a wrong reading or a top-up
PETROL_PER_100 = 6.5  # L/100 km of a plug-in hybrid on petrol, when nothing better is known
MAX_DAYS = 800
MAX_TRIPS = 60  # the last trips kept (0.5.1b2)
MIXED = 0.05  # a trip with less than this of one kind is all the other
VERSION = 2  # the rules above (0.5.0rc7): a store of another version is rebuilt from the recorder


@dataclass
class Reading:
    at: datetime
    odometer: float | None
    battery: float | None  # %
    fuel: float | None  # %
    climate: bool = False  # the climate was on (now, or since the last reading)
    moving: bool | None = None  # the car says it is driving (None: it does not say)


@dataclass
class Sizes:
    battery_kwh: float  # usable capacity
    tank_l: float
    ev_per_100: float | None  # kWh/100 km
    petrol_per_100: float | None  # L/100 km


def _day(meter: dict[str, Any], day: str) -> dict[str, float]:
    days: dict[str, dict[str, float]] = meter.setdefault("days", {})
    if day not in days:
        days[day] = {
            "ev_km": 0.0,
            "petrol_km": 0.0,
            "kwh": 0.0,
            "l": 0.0,
            "idle_kwh": 0.0,
            "climate_kwh": 0.0,
            "standby_kwh": 0.0,  # the standby of the day, against STANDBY_KW_DAY
        }
        for old in sorted(days)[:-MAX_DAYS]:
            days.pop(old)
    return days[day]


def start(meter: dict[str, Any], r: Reading) -> bool:
    """The first complete reading: the starting point. False: not complete yet."""
    if r.odometer is None or r.battery is None:
        return False
    meter.clear()
    meter.update(
        {
            "since": r.at.isoformat(),
            "since_day": r.at.date().isoformat(),
            "since_odometer": r.odometer,
            "version": VERSION,
            "last": _last(r, r.fuel),
            "pending": [],
            "days": {},
        }
    )
    return True


def _last(r: Reading, mark: float | None) -> dict[str, Any]:
    return {"at": r.at.isoformat(), "odometer": r.odometer, "battery": r.battery, "fuel": mark}


def _share(kwh: float, liters: float, sizes: Sizes) -> float:
    """Of the km of a step: the electric part, by the energy each kind used."""
    if liters <= 0:
        return 1.0
    if kwh <= 0:
        return 0.0
    electric = kwh / (sizes.ev_per_100 or 20.0)
    petrol = liters / (sizes.petrol_per_100 or PETROL_PER_100)
    return electric / (electric + petrol)


def _hours(since: str, until: datetime) -> float:
    return max(0.0, (until - datetime.fromisoformat(since)).total_seconds() / 3600)


def _tank(
    meter: dict[str, Any], mark: float | None, fuel: float | None, sizes: Sizes
) -> tuple[float | None, float]:
    """The tank: a fill resets the mark. A drop of FUEL_STEP or more counts only when the next
    reading confirms it (the sensor's 1–2 % of noise, 64 → 62 → 64, is not litres). Returns the
    new mark and the litres used."""
    if fuel is None:
        return mark, 0.0
    if mark is None or fuel - float(mark) >= RISE:
        meter.pop("fuel_low", None)
        return fuel, 0.0  # the first reading of the tank, or a fill
    if float(mark) - fuel >= FUEL_STEP:
        if meter.get("fuel_low") is None:
            meter["fuel_low"] = fuel  # to be confirmed by the next reading
            return mark, 0.0
        meter.pop("fuel_low")
        return fuel, (float(mark) - fuel) / 100 * sizes.tank_l
    meter.pop("fuel_low", None)  # back up: it was noise
    return mark, 0.0


def _standing(meter: dict[str, Any], r: Reading, last: dict[str, Any], kwh: float) -> None:
    """The battery went down and the km did not move: standing, if no km come within HOLD_HOURS
    (see step). The climate takes what it can (CLIMATE_KW while standing), the rest is standby
    (STANDBY_KW_DAY a day); more than that goes back to the driving."""
    hours = _hours(last["at"], r.at)
    climate = r.climate or bool(last.get("climate"))
    clim = min(kwh, hours * CLIMATE_KW) if climate else 0.0
    rest = min(kwh - clim, hours * STANDBY_KW_DAY / 24)
    wait = meter.setdefault(
        "wait",
        {"since": r.at.isoformat(), "day": r.at.date().isoformat(), "clim": 0.0, "rest": 0.0},
    )
    wait["clim"] += clim
    wait["rest"] += rest
    meter["carry_kwh"] = float(meter.get("carry_kwh", 0.0)) + (kwh - clim - rest)


def _settle(meter: dict[str, Any], wait: dict[str, Any]) -> None:
    """Standing for good: no km within HOLD_HOURS, so the battery went to climate and standby.

    The standby counts against the day as a whole (STANDBY_KW_DAY, however many readings the
    day has): what is over that cap was driving, so it goes to the day's kWh of driving."""
    today = _day(meter, wait["day"])
    done = float(today.get("standby_kwh", 0.0))
    standby = min(wait["rest"], max(0.0, STANDBY_KW_DAY - done))
    today["standby_kwh"] = done + standby
    today["kwh"] += wait["rest"] - standby
    today["idle_kwh"] += wait["clim"] + standby
    today["climate_kwh"] += wait["clim"]


def step(meter: dict[str, Any], r: Reading, sizes: Sizes) -> None:
    """One settled reading of the car.

    A battery drop with the km the same is held, not booked: if the km come within HOLD_HOURS
    (MySkoda reports them late, in gaps) the drop was driving and goes to the km of that reading;
    otherwise it is standing (climate, standby)."""
    if "last" not in meter:
        start(meter, r)
        return
    last = meter["last"]
    if r.odometer is None or r.battery is None or last.get("odometer") is None:
        return
    moved = r.odometer - float(last["odometer"])
    if moved < 0 or moved > 2000:  # a wrong reading: nothing to learn from it
        return
    day = r.at.date().isoformat()
    went = float(last["battery"]) - r.battery if last.get("battery") is not None else 0.0
    kwh = max(0.0, went) / 100 * sizes.battery_kwh
    wait = meter.get("wait")
    if wait is not None and moved > 0 and _hours(wait["since"], r.at) <= HOLD_HOURS:
        kwh += wait["clim"] + wait["rest"]  # the km came: what went down before them was driving
        meter.pop("wait")
    elif wait is not None and _hours(wait["since"], r.at) > HOLD_HOURS:
        _settle(meter, wait)  # no km came in time: standing
        meter.pop("wait")
    mark, liters = _tank(meter, last.get("fuel"), r.fuel, sizes)
    if moved > 0:
        kwh += float(meter.pop("carry_kwh", 0.0))  # the standby over its cap: it was driving
        waiting: list[list[Any]] = meter.setdefault("pending", [])
        if kwh <= 0 and liters <= 0:
            _trip(meter, last, r, moved, 0.0, 0.0, None)
            if waiting and waiting[-1][0] == day:
                waiting[-1][1] += moved
            else:
                waiting.append([day, moved])
        else:
            share = _share(kwh, liters, sizes)
            _trip(meter, last, r, moved, kwh, liters, share)
            for when, km in [*waiting, [day, moved]]:
                into = _day(meter, when)
                into["ev_km"] += km * share
                into["petrol_km"] += km * (1 - share)
            meter["pending"] = []
            today = _day(meter, day)
            today["kwh"] += kwh
            today["l"] += liters
    elif kwh > 0:
        _standing(meter, r, last, kwh)
    meter["last"] = _last(r, mark)
    meter["last"]["climate"] = r.climate  # what the battery loses next went to the climate
    meter["last"]["moving"] = r.moving


def _trip(
    meter: dict[str, Any],
    last: dict[str, Any],
    r: Reading,
    km: float,
    kwh: float,
    liters: float,
    share: float | None,
) -> None:
    """The km between two readings, as a trip (0.5.1b2). A reading taken while the car said it
    was driving does not end a trip: the next km are the same trip. Km in which nothing went down
    (share None) wait, like the days, for the next drop, which is shared out by their km."""
    trips: list[dict[str, Any]] = meter.setdefault("trips", [])
    end = r.at.isoformat()
    if trips and last.get("moving") and trips[-1]["end"] == last["at"]:
        trip = trips[-1]
        trip["end"] = end
        trip["km"] += km
    else:
        trip = {"start": last["at"], "end": end, "km": km, "wait": 0.0}
        trip.update({"ev_km": 0.0, "petrol_km": 0.0, "kwh": 0.0, "l": 0.0})
        trips.append(trip)
    trip["wait"] += km
    if share is None:
        return
    waiting = [t for t in trips if t.get("wait")]
    total = sum(t["wait"] for t in waiting) or 1.0
    for t in waiting:  # the drop is shared out by the km that were waiting for it
        part = t["wait"] / total
        t["ev_km"] += t["wait"] * share
        t["petrol_km"] += t["wait"] * (1 - share)
        t["kwh"] += kwh * part
        t["l"] += liters * part
        t["wait"] = 0.0
    del trips[:-MAX_TRIPS]


def trip_kind(trip: dict[str, Any]) -> str:
    """ "ev", "petrol", "mixed", or "unknown" while its km wait for a drop."""
    done = trip["ev_km"] + trip["petrol_km"]
    if trip.get("wait") or done <= 0:
        return "unknown"
    part = trip["ev_km"] / done
    return "ev" if part >= 1 - MIXED else "petrol" if part <= MIXED else "mixed"


def trips(meter: dict[str, Any], limit: int = 20) -> list[dict[str, Any]]:
    """The last trips, newest first, rounded."""
    out = []
    for t in reversed(meter.get("trips", [])[-limit:]):
        out.append(
            {
                "start": t["start"],
                "end": t["end"],
                "km": round(t["km"], 1),
                "ev_km": round(t["ev_km"], 1),
                "petrol_km": round(t["petrol_km"], 1),
                "kwh": round(t["kwh"], 2),
                "l": round(t["l"], 2),
                "kind": trip_kind(t),
            }
        )
    return out


def saw_climate(meter: dict[str, Any]) -> None:
    """The climate went on: what the battery loses until the next reading went to it."""
    if "last" in meter:
        meter["last"]["climate"] = True


def totals(meter: dict[str, Any]) -> dict[str, Any] | None:
    """What was measured, in all and this month; None before the first reading."""
    if "since" not in meter:
        return None
    days: dict[str, dict[str, float]] = meter.get("days", {})
    ev = sum(d["ev_km"] for d in days.values())
    petrol = sum(d["petrol_km"] for d in days.values())
    waiting = sum(float(km) for _d, km in meter.get("pending", []))
    share = ev / (ev + petrol) if ev + petrol > 0 else 1.0
    return {
        "since": meter["since"],
        "since_day": meter["since_day"],
        "since_odometer": meter["since_odometer"],
        "ev_km": ev + waiting * share,  # the km still waiting go as the others
        "petrol_km": petrol + waiting * (1 - share),
        "kwh": sum(d["kwh"] for d in days.values()),
        "l": sum(d["l"] for d in days.values()),
        "idle_kwh": sum(d["idle_kwh"] for d in days.values()),
        "climate_kwh": sum(d["climate_kwh"] for d in days.values()),
    }


def in_days(meter: dict[str, Any], first: str, last: str) -> dict[str, float]:
    """The days from `first` to `last` (ISO dates), added up."""
    out = {
        "ev_km": 0.0,
        "petrol_km": 0.0,
        "kwh": 0.0,
        "l": 0.0,
        "idle_kwh": 0.0,
        "climate_kwh": 0.0,
    }
    for day, values in meter.get("days", {}).items():
        if first <= day <= last:
            for key in out:
                out[key] += values.get(key, 0.0)
    return out


def by_day(meter: dict[str, Any]) -> list[dict[str, Any]]:
    """For the charts: one point a day, rounded."""
    return [
        {"date": day, **{k: round(v, 2) for k, v in values.items()}}
        for day, values in sorted(meter.get("days", {}).items())
    ]


def replay(samples: list[tuple[datetime, str, Any]], sizes: Sizes) -> dict[str, Any]:
    """The meter rebuilt from the recorder: samples (when, "odometer"|"battery"|"fuel"|"climate",
    value), any order. Readings that came within ``SETTLE`` seconds are one reading."""
    meter: dict[str, Any] = {}
    now: dict[str, Any] = {"odometer": None, "battery": None, "fuel": None}
    climate = False
    group_at: datetime | None = None

    def flush(at: datetime) -> None:
        nonlocal climate
        r = Reading(at, now["odometer"], now["battery"], now["fuel"], climate)
        if "last" not in meter:
            start(meter, r)
        else:
            step(meter, r, sizes)
        climate = False

    for when, kind, value in sorted(samples, key=lambda s: s[0]):
        if group_at is not None and when - group_at > timedelta(seconds=SETTLE):
            flush(group_at)
            group_at = None
        if kind == "climate":
            climate = climate or bool(value)
        else:
            now[kind] = value
        if group_at is None:
            group_at = when
    if group_at is not None:
        flush(group_at)
    return meter
