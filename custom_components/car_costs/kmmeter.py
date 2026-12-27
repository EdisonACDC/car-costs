"""Electric and petrol km MEASURED from the car's own readings (0.5.0rc3).

Between two readings of the car (MySkoda and the like) in which the km went up:

* only the battery went down: electric km; only the tank went down: petrol km; both: the km are
  divided by the energy, the kWh against the litres, each by its consumption per 100 km;
* the tank says whole per cents: a drop of 3 % or more waits for the next reading to confirm it
  (a big one the km explain counts at once), and a tank that goes back up by less than a fill
  (64 → 65 → 64) has not been filled. While it waits, the km and kWh wait with it;
* km in which nothing went down, or more km than the battery can have driven, wait for the tank
  and are divided with it; litres are never thrown away;
* a sudden 0 % of the battery that no km explain is not believed until it lasts;
* one journey is one trip: by the km the car's own trip counter started from, else by its
  movement sensor (short stops with no charge stay in it), else by the readings, with the times
  marked as approximate;
* the battery that goes down while the km stay the same went to the climate or to standing:
  "Climate and stops", never to the km (with the climate on: the climate). The climate on
  before the car left stays there too, also when the km come soon: by the times it was on, and
  never taking what the km need.

Each step is kept by day (km, kWh, L), so what was measured never changes afterwards. The km
before the first reading are an estimate, made once and kept: how much the charges before
could drive electrically, the rest on petrol.

Readings come in one by one (each sensor its own event); a step is only taken once they have
settled (``SETTLE`` seconds without news), also when rebuilt from the recorder's history.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

KEY = "km_meter"
BACKUP = "km_meter_backup"  # the store as it was before the last rebuild
SETTLE = 90  # seconds without news: one reading of the car
FUEL_STEP = 3.0  # % of tank: a drop counts once it is this much, and the next reading confirms it
HOLD_HOURS = 2.0  # a battery drop with the km the same is standing only if no km come within this
STANDBY_KW_DAY = 1.5  # kWh a day of standing with the car off
CLIMATE_KW = 5.0  # kW the climate takes at most, standing
RISE = 3.0  # % that has seen a fill or a charge (as consumption.RISE)
CHECK_KWH = 1.0  # a charge below this is "to be checked": a wrong reading or a top-up
PETROL_PER_100 = 6.5  # L/100 km of a plug-in hybrid on petrol, when nothing better is known
MAX_DAYS = 800
MAX_TRIPS = 3000  # the trips kept: the account is made from their legs
MIXED = 0.05  # a trip with less than this of one kind is all the other
MAX_L_PER_100 = 25.0  # a drop of the tank these km explain counts at once ...
AT_ONCE = 2 * FUEL_STEP  # ... when it is this big: a smaller one may still be noise
MIN_EV_PER_100 = 12.0  # kWh/100 km: no car goes further on the battery than this
MAX_EV_PER_100 = 40.0  # kWh/100 km: what km can at most explain of a sudden 0 %
ZERO_DROP = 20.0  # % of battery: a fall to 0 this big, unexplained, is doubted ...
ZERO_MINUTES = 60  # ... until it has lasted this long
STOP_HOURS = 0.75  # by the readings alone, a stop shorter than this does not end a trip
DRIVE_STOP_HOURS = 1.0  # the same when the movement sensor says when the car stopped
MAX_DRIVES = 100  # times of driving kept, from the movement sensor
CHECK_L = 0.15  # litres further than this from the car's own average are pointed out
USUAL_KMH = 80.0  # to guess how long a leg took
MAX_KMH = 130.0  # never show a trip faster than this: its start is then a guess
MAX_FILLS = 12  # fills remembered, to measure the tank
CHECK_TANK = 0.03  # ... and further than this part of the tank: less is the sensor's precision
SAME_ORIGIN = 1.0  # km: the trip counter started from the same km
ROUNDING = 2.0  # km: a start this far behind the end of the trip before is only rounding
VERSION = 6  # the rules above (0.5.6b3): a store of another version is rebuilt from the recorder


@dataclass
class Reading:
    at: datetime
    odometer: float | None
    battery: float | None  # %
    fuel: float | None  # %
    climate: bool = False  # the climate was on (now, or since the last reading)
    moving: bool | None = None  # the car says it is driving (None: it does not say)
    trip_km: float | None = None  # the car's own counter of the current (or last) trip
    trip_min: float | None = None  # ... its driving time
    trip_l100: float | None = None  # ... and its average L/100 km
    pos: tuple[float, float] | None = None  # where the car is (stays in Home Assistant)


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
            "pre_kwh": 0.0,  # ... of idle_kwh, the climate before a drive
        }
        for old in sorted(days)[:-MAX_DAYS]:
            days.pop(old)
    return days[day]


def start(meter: dict[str, Any], r: Reading) -> bool:
    """The first complete reading: the starting point. False: not complete yet."""
    if r.odometer is None or r.battery is None:
        return False
    drive = meter.get("drive", [])
    climate_on = meter.get("climate_on")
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
            "km_at": r.at.isoformat(),
            "soc_at": r.at.isoformat(),
            "drive": drive,
            "pos": list(r.pos) if r.pos else None,
        }
    )
    if climate_on:
        meter["climate_on"] = climate_on
    if r.trip_km is not None:
        origin = r.odometer - r.trip_km
        meter["car_trip"] = {"origin": origin, "value": r.trip_km, "end": r.odometer}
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


def saw_motion(meter: dict[str, Any], at: datetime, moving: bool) -> None:
    """The car started or stopped moving: the times of driving."""
    drives: list[list[Any]] = meter.setdefault("drive", [])
    is_open = bool(drives) and drives[-1][1] is None
    if moving == is_open:
        return
    if moving:
        drives.append([at.isoformat(), None])
        del drives[:-MAX_DRIVES]
        return
    drives[-1][1] = at.isoformat()
    for trip in meter.get("trips", [])[-3:]:  # the stop that came after the last km
        for part in (trip, *trip.get("legs", [])):
            for used in part.get("drive", []):
                if used[0] == drives[-1][0]:
                    used[1] = drives[-1][1]


def _drives(meter: dict[str, Any], since: str, until: datetime) -> list[list[Any]]:
    """The times of driving that fall between the km before (`since`) and these. One that ends
    within SETTLE of `since` belongs to the trip before."""
    began = datetime.fromisoformat(since) + timedelta(seconds=SETTLE)
    return [
        list(d)
        for d in meter.get("drive", [])
        if datetime.fromisoformat(d[0]) <= until
        and (d[1] is None or datetime.fromisoformat(d[1]) > began)
    ]


def _tank(
    meter: dict[str, Any], mark: float | None, fuel: float | None, km: float, sizes: Sizes
) -> tuple[float | None, float]:
    """The tank: a fill resets the mark. A drop of FUEL_STEP or more counts when the next
    reading confirms it (the sensor's 1-2 % of noise, 64 → 62 → 64, is not litres), or at once
    when it is big (AT_ONCE) and the km driven since (`km`) explain it. Returns the new mark and
    the litres used."""
    if fuel is None:
        return mark, 0.0
    if mark is None or fuel - float(mark) >= RISE:
        meter.pop("fuel_low", None)
        return fuel, 0.0  # the first reading of the tank, or a fill
    drop = float(mark) - fuel
    if drop >= FUEL_STEP:
        liters = drop / 100 * sizes.tank_l
        explained = drop >= AT_ONCE and liters <= km * MAX_L_PER_100 / 100
        if meter.get("fuel_low") is None and not explained:
            meter["fuel_low"] = fuel  # to be confirmed by the next reading
            return mark, 0.0
        meter.pop("fuel_low", None)
        return fuel, liters
    meter.pop("fuel_low", None)  # back up: it was noise
    return mark, 0.0


def _seen_fill(meter: dict[str, Any], at: datetime, before: float | None, now: float) -> None:
    """A fill the tank saw: when, its jump and the level after it (a full tank closes a stretch
    whose litres the receipts know)."""
    if before is None or now - before < RISE:
        return
    fills: list[list[Any]] = meter.setdefault("fills", [])
    if fills and _hours(fills[-1][0], at) <= 0.5:  # the same fill, seen in two readings
        fills[-1] = [at.isoformat(), fills[-1][1] + now - before, now]
    else:
        fills.append([at.isoformat(), now - before, now])
    del fills[:-MAX_FILLS]


def _believed(meter: dict[str, Any], r: Reading, moved: float, sizes: Sizes) -> float:
    """The battery of this reading; a sudden 0 % nothing explains is not believed at once."""
    before = meter["last"].get("battery")
    now = float(r.battery or 0.0)
    if before is None or now >= 1 or float(before) - now < ZERO_DROP:
        meter.pop("zero_since", None)
        return now
    km = moved + sum(float(p[1]) for p in meter.get("pending", []))
    if km * MAX_EV_PER_100 / 100 < (float(before) - now) / 100 * sizes.battery_kwh:
        since = meter.setdefault("zero_since", r.at.isoformat())
        if _hours(since, r.at) * 60 < ZERO_MINUTES:
            return float(before)
    meter.pop("zero_since", None)
    return now


def _standing(meter: dict[str, Any], r: Reading, last: dict[str, Any], kwh: float) -> None:
    """The battery went down and the km did not move: standing, if no km come within HOLD_HOURS
    (see step). The climate takes what it can (CLIMATE_KW while standing), the rest is standby
    (STANDBY_KW_DAY a day); more than that goes back to the driving."""
    hours = _hours(last["at"], r.at)
    if "climate_on" in meter:
        on = _climate_hours(meter, _soc_since(meter, last, r.at), r.at)
    else:  # no times: on now or since the last reading
        on = hours if r.climate or last.get("climate") else 0.0
    clim = min(kwh, on * CLIMATE_KW)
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
    otherwise it is standing (climate, standby).

    The km and their kWh wait in "pending" until it is known what drove them (see _divide)."""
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
    battery = _believed(meter, r, moved, sizes)
    went = float(last["battery"]) - battery if last.get("battery") is not None else 0.0
    if went <= -RISE:
        meter["charged"] = True  # the next km are another trip
    kwh = max(0.0, went) / 100 * sizes.battery_kwh
    drop_kwh = kwh
    pre = 0.0  # what the climate took before the car left
    wait = meter.get("wait")
    if wait is not None and moved > 0 and _hours(wait["since"], r.at) <= HOLD_HOURS:
        pre = wait["clim"]
        kwh += pre + wait["rest"]  # the km came: the rest of what went down was driving
        meter.pop("wait")
    elif wait is not None and _hours(wait["since"], r.at) > HOLD_HOURS:
        _settle(meter, wait)  # no km came in time: standing
        meter.pop("wait")
    waiting: list[list[Any]] = meter.setdefault("pending", [])
    km_waiting = moved + sum(float(p[1]) for p in waiting)
    _seen_fill(meter, r.at, meter.get("fuel_raw", last.get("fuel")), r.fuel or 0.0)
    if r.fuel is not None:
        meter["fuel_raw"] = r.fuel
    mark, liters = _tank(meter, last.get("fuel"), r.fuel, km_waiting, sizes)
    if moved > 0:
        since = meter.get("km_at") or last["at"]
        # the same reading: only the movement sensor says when the car left
        began = datetime.fromisoformat(last["at"])
        left = [d[0] for d in _drives(meter, since, r.at) if datetime.fromisoformat(d[0]) > began]
        if left:
            until = datetime.fromisoformat(left[0])
            on = _climate_hours(meter, _soc_since(meter, last, until), until)
            pre += min(drop_kwh, on * CLIMATE_KW)
        # the km need their energy, unless the tank says it was petrol
        need = moved * MIN_EV_PER_100 / 100 if liters <= 0 and "fuel_low" not in meter else 0.0
        pre = max(0.0, min(pre, kwh - need))
        kwh -= pre
        if pre:
            today = _day(meter, day)
            for key in ("idle_kwh", "climate_kwh", "pre_kwh"):
                today[key] = today.get(key, 0.0) + pre
        kwh += float(meter.pop("carry_kwh", 0.0))  # the standby over its cap: it was driving
        meter["km_at"] = r.at.isoformat()
        _trip(meter, since, r, moved, bool(meter.pop("charged", False)), pre)
        meter["km_moving"] = r.moving
        if waiting and waiting[-1][0] == day:
            waiting[-1] = [day, waiting[-1][1] + moved, _held(waiting[-1]) + kwh]
        else:
            waiting.append([day, moved, kwh])
    elif kwh > 0:
        _standing(meter, r, last, kwh)
    _by_counter(meter, r)
    meter["tank_l"] = sizes.tank_l
    _divide(meter, day, liters, mark is not None, sizes)
    meter["last"] = _last(r, mark)
    meter["last"]["battery"] = battery
    if went:
        meter["soc_at"] = r.at.isoformat()
    meter["last"]["climate"] = r.climate  # what the battery loses next went to the climate
    meter["last"]["moving"] = r.moving
    if r.pos is not None and not r.moving:
        meter["pos"] = list(r.pos)  # where the car stands: the next trip starts there


def _soc_since(meter: dict[str, Any], last: dict[str, Any], until: datetime) -> str:
    """Since when a drop seen now can have built up: the battery is often told late (the climate
    already off), so from when it was last seen changing, HOLD_HOURS back at most."""
    seen = datetime.fromisoformat(meter.get("soc_at") or last["at"])
    return max(seen, until - timedelta(hours=HOLD_HOURS)).isoformat()


def _held(entry: list[Any]) -> float:
    """The kWh waiting with a pending entry (stores before 0.5.6 have none)."""
    return float(entry[2]) if len(entry) > 2 else 0.0


def _divide(meter: dict[str, Any], day: str, liters: float, tank: bool, sizes: Sizes) -> None:
    """Share the waiting km between electric and petrol, when it can be told: the tank has
    said litres, or it is not about to and the kWh can have driven all of them."""
    waiting: list[list[Any]] = meter.get("pending", [])
    km = sum(float(p[1]) for p in waiting)
    kwh = sum(_held(p) for p in waiting)
    if km <= 0:
        if liters > 0:
            _late(meter, day, liters, sizes)
        return
    if liters <= 0:
        if meter.get("fuel_low") is not None or kwh <= 0:
            return  # the tank is about to say, or nothing went down yet
        # one per cent of the battery: what its whole numbers round away
        if tank and km > (kwh + sizes.battery_kwh / 100) / MIN_EV_PER_100 * 100:
            return
    share = _share(kwh, liters, sizes)
    for entry in waiting:
        when, part = str(entry[0]), float(entry[1])
        into = _day(meter, when)
        into["ev_km"] += part * share
        into["petrol_km"] += part * (1 - share)
    meter["pending"] = []
    today = _day(meter, day)
    today["kwh"] += kwh
    today["l"] += liters
    _share_trips(meter, kwh, liters, share)


def _late(meter: dict[str, Any], day: str, liters: float, sizes: Sizes) -> None:
    """Litres the tank confirms with no km waiting: they were the last trip's."""
    trips_ = meter.get("trips", [])
    if not trips_:
        _day(meter, day)["l"] += liters
        return
    trip = trips_[-1]
    into = _day(meter, trip["end"][:10])
    into["l"] += liters
    trip["l"] += liters
    km = trip["ev_km"] + trip["petrol_km"]
    moved = max(-into["ev_km"], km * _share(trip["kwh"], trip["l"], sizes) - trip["ev_km"])
    trip["ev_km"] += moved
    trip["petrol_km"] -= moved
    for leg in trip.get("legs", [])[-1:]:
        leg["l"] += liters
        leg["ev_km"] += moved
        leg["petrol_km"] -= moved
    into["ev_km"] += moved
    into["petrol_km"] -= moved


def _trip(
    meter: dict[str, Any], since: str, r: Reading, km: float, charged: bool, pre: float
) -> None:
    """The km between two readings, as a leg of a trip. `since`: when the car was last seen at
    the km before. Readings of the battery alone neither end nor start a trip. A leg starts where
    the one before ends, or when the car left again after a stop. Until the car's trip counter
    says which trip it is (_by_counter), by the movement sensor (a stop under DRIVE_STOP_HOURS
    with no charge does not end it), else by the readings, guessing the stop from the usual
    speed. Without the movement sensor the times are "approx" and never faster than MAX_KMH."""
    trips_: list[dict[str, Any]] = meter.setdefault("trips", [])
    used = _drives(meter, since, r.at)
    driving = km / USUAL_KMH
    trip = trips_[-1] if trips_ else None
    same = False
    # a trip of the counter, or one kept by an earlier version, is not extended by guessing
    if trip is not None and "origin" not in trip and trip.get("v") == VERSION:
        if used and trip.get("drive"):
            stopped = trip["drive"][-1][1]
            gap = 0.0
            if used[0][0] != trip["drive"][-1][0] and stopped:
                gap = _hours(stopped, datetime.fromisoformat(used[0][0]))
            same = not charged and gap < DRIVE_STOP_HOURS
        else:
            same = not charged and bool(
                meter.get("km_moving") or _hours(trip["end"], r.at) - driving < STOP_HOURS
            )
    start = since
    if used and datetime.fromisoformat(used[0][0]) > datetime.fromisoformat(since):
        start = used[0][0]
    leg: dict[str, Any] = {"start": start, "end": r.at.isoformat(), "km": km, "wait": km}
    leg.update({"ev_km": 0.0, "petrol_km": 0.0, "kwh": 0.0, "l": 0.0, "drive": used})
    leg["clim_kwh"] = pre
    leg["to_km"] = float(r.odometer or 0.0)
    leg["from_km"] = leg["to_km"] - km
    if meter.get("pos"):
        leg["from_pos"] = meter["pos"]
    if r.pos is not None:
        leg["to_pos"] = list(r.pos)
    if not used:
        leg["approx"] = True  # the car may have left any time in between
        if _hours(start, r.at) * MAX_KMH < km:
            leg["start"] = (r.at - timedelta(hours=driving)).isoformat()
    if trip is None or not same:
        trip = {"v": VERSION, "legs": []}
        trips_.append(trip)
        del trips_[:-MAX_TRIPS]
    trip["legs"].append(leg)
    _gather(trip)


def _gather(trip: dict[str, Any]) -> None:
    """A trip's figures from its legs."""
    legs = trip["legs"]
    for key in ("km", "wait", "ev_km", "petrol_km", "kwh", "l"):
        trip[key] = sum(leg[key] for leg in legs)
    trip["clim_kwh"] = sum(leg.get("clim_kwh", 0.0) for leg in legs)
    trip["start"], trip["end"] = legs[0]["start"], legs[-1]["end"]
    drive = {d[0]: list(d) for leg in legs for d in leg.get("drive", [])}
    trip["drive"] = [drive[began] for began in sorted(drive)]
    if from_pos := legs[0].get("from_pos"):
        trip["from_pos"] = from_pos
    if to := [leg["to_pos"] for leg in legs if "to_pos" in leg]:
        trip["to_pos"] = to[-1]
    trip.pop("approx", None)
    if any(leg.get("approx") for leg in legs):
        trip["approx"] = True
        end = datetime.fromisoformat(trip["end"])
        if _hours(trip["start"], end) * MAX_KMH < trip["km"]:
            trip["start"] = (end - timedelta(hours=trip["km"] / USUAL_KMH)).isoformat()


def _by_counter(meter: dict[str, Any], r: Reading) -> None:
    """Which km are one trip, by the car's trip counter: the km it started from (odometer minus
    counter), looked at only when the counter changes. A start well behind the end of the trip
    before, and not that trip's, means the counter came before the km: wait for the next one."""
    if r.trip_km is None or r.odometer is None:
        return
    known = meter.get("car_trip")
    if known is None or r.trip_km != known["value"]:
        origin = r.odometer - r.trip_km
        if known is not None:
            same = abs(origin - known["origin"]) <= SAME_ORIGIN and r.trip_km >= known["value"]
            if same:
                origin = known["origin"]
            elif origin < known["end"] - ROUNDING:
                return
        meter["car_trip"] = known = {"origin": origin, "value": r.trip_km, "end": r.odometer}
        _cover(meter, origin)
    for trip in reversed(meter.get("trips", [])):
        if trip.get("origin") == known["origin"]:
            # the counter is this trip's: its driving time and average are too
            if abs(r.trip_km - trip["km"]) <= max(3.0, trip["km"] * 0.1):
                if r.trip_min:
                    trip["car_min"] = r.trip_min
                if r.trip_l100:
                    trip["car_l100"] = r.trip_l100
            break


def _cover(meter: dict[str, Any], origin: float) -> None:
    """The legs still waiting for a counter that lie after `origin` go to the trip from there."""
    trips_: list[dict[str, Any]] = meter.get("trips", [])
    target = next((t for t in reversed(trips_) if t.get("origin") == origin), None)
    found: list[dict[str, Any]] = []
    for trip in [t for t in trips_ if "origin" not in t and t.get("v") == VERSION]:
        mine = [leg for leg in trip["legs"] if (leg["from_km"] + leg["to_km"]) / 2 > origin]
        if not mine:
            continue
        found += mine
        trip["legs"] = [leg for leg in trip["legs"] if leg not in mine]
        if trip["legs"]:
            _gather(trip)
        else:
            trips_.remove(trip)
    if not found:
        return
    if target is None:
        target = {"v": VERSION, "origin": origin, "legs": []}
        trips_.append(target)
    target["legs"] = sorted(
        target["legs"] + found, key=lambda leg: datetime.fromisoformat(leg["end"])
    )
    _gather(target)
    trips_.sort(key=lambda t: datetime.fromisoformat(t["end"]))


def _share_trips(meter: dict[str, Any], kwh: float, liters: float, share: float) -> None:
    """The drop is shared out to the legs of the trips by the km that were waiting for it."""
    waiting = [
        (trip, leg)
        for trip in meter.get("trips", [])
        if trip.get("wait")
        for leg in (trip.get("legs") or [trip])
        if leg.get("wait")
    ]
    total = sum(leg["wait"] for _trip_, leg in waiting) or 1.0
    for trip, leg in waiting:
        part = leg["wait"] / total
        add = {
            "ev_km": leg["wait"] * share,
            "petrol_km": leg["wait"] * (1 - share),
            "kwh": kwh * part,
            "l": liters * part,
        }
        for key, value in add.items():
            leg[key] += value
            if leg is not trip:
                trip[key] += value
        if leg is not trip:
            trip["wait"] = max(0.0, trip["wait"] - leg["wait"])
        leg["wait"] = 0.0


def trip_kind(trip: dict[str, Any]) -> str:
    """ "ev", "petrol", "mixed", or "unknown" while its km wait for a drop."""
    done = trip["ev_km"] + trip["petrol_km"]
    if trip.get("wait") or done <= 0:
        return "unknown"
    part = trip["ev_km"] / done
    return "ev" if part >= 1 - MIXED else "petrol" if part <= MIXED else "mixed"


def _figures(t: dict[str, Any]) -> dict[str, Any]:
    return {
        "start": t["start"],
        "end": t["end"],
        "km": round(t["km"], 1),
        "ev_km": round(t["ev_km"], 1),
        "petrol_km": round(t["petrol_km"], 1),
        "kwh": round(t["kwh"], 2),
        "l": round(t["l"], 2),
        "clim_kwh": round(t.get("clim_kwh", 0.0), 2),
        "kind": trip_kind(t),
        **({"cost": round(t["cost"], 2)} if "cost" in t else {}),
    }


def _spans(kept: list[dict[str, Any]]) -> list[tuple[datetime, datetime]]:
    """When each trip began and ended (by the movement sensor when it says so). No two trips
    overlap: one begins no earlier than the one before ends."""
    out: list[tuple[datetime, datetime]] = []
    for i, t in enumerate(kept):
        start = datetime.fromisoformat(t["start"])
        end = datetime.fromisoformat(t["end"])
        if t.get("drive") and not t.get("approx"):
            end = datetime.fromisoformat(t["drive"][-1][1] or t["end"])
        if out:
            start = max(start, out[-1][1])
        if i + 1 < len(kept):
            end = min(end, datetime.fromisoformat(kept[i + 1]["start"]))
        out.append((start, max(start, end)))
    return out


def _legs(t: dict[str, Any], start: datetime) -> list[dict[str, Any]]:
    """The legs, each beginning no earlier than the one before ends."""
    out = []
    before = start
    for leg in t.get("legs", []):
        began = max(datetime.fromisoformat(leg["start"]), before)
        before = max(datetime.fromisoformat(leg["end"]), began)
        out.append({**_figures(leg), "start": began.isoformat(), "end": before.isoformat()})
    return out


def trips(
    meter: dict[str, Any], limit: int = 20, place: Callable[[list[float]], Any] | None = None
) -> list[dict[str, Any]]:
    """The last trips, newest first, rounded. `place` turns a position into what the app may
    show of it (a town's name): the positions themselves are never given out."""
    out = []
    kept = meter.get("trips", [])
    enough = CHECK_TANK * float(meter.get("tank_l", 0.0))
    for t, (start, end) in reversed(list(zip(kept, _spans(kept), strict=True))[-limit:]):
        trip = _figures(t)
        trip["start"], trip["end"] = start.isoformat(), end.isoformat()
        drive = t.get("drive") or []
        approx = bool(t.get("approx")) or not drive
        stops = drive_min = None
        if drive and not t.get("approx"):
            stops = len(drive) - 1
            seconds = 0.0
            for began, stopped in drive:
                first = max(datetime.fromisoformat(began), start)
                last = min(datetime.fromisoformat(stopped), end) if stopped else end
                seconds += max(0.0, (last - first).total_seconds())
            drive_min = round(seconds / 60)
        if t.get("car_min"):
            drive_min = round(t["car_min"])
        car_l = t["car_l100"] * t["km"] / 100 if t.get("car_l100") else None
        trip.update(
            {
                "approx": approx,
                "stops": stops,
                "drive_min": drive_min,
                "from": place(t["from_pos"]) if place and t.get("from_pos") else None,
                "to": place(t["to_pos"]) if place and t.get("to_pos") else None,
                "car_l": None if car_l is None else round(car_l, 1),
                "check": bool(
                    car_l
                    and not t.get("wait")
                    and abs(t["l"] - car_l) > max(CHECK_L * car_l, enough)
                ),
                "legs": _legs(t, start),
            }
        )
        out.append(trip)
    return out


def saw_climate(meter: dict[str, Any], at: datetime, on: bool) -> None:
    """The climate went on or off: the times it was on."""
    if on and "last" in meter:
        meter["last"]["climate"] = True
    times: list[list[Any]] = meter.get("climate_on", [])
    if on == (bool(times) and times[-1][1] is None):
        return
    if on:
        times.append([at.isoformat(), None])
        del times[:-MAX_DRIVES]
        meter["climate_on"] = times
    else:
        times[-1][1] = at.isoformat()


def _climate_hours(meter: dict[str, Any], since: str, until: datetime) -> float:
    """Hours between `since` and `until` with the climate on and the car not driving."""

    def over(a: datetime, b: datetime, began: str, ended: str | None) -> tuple[datetime, datetime]:
        first = max(a, datetime.fromisoformat(began))
        return first, max(first, min(b, datetime.fromisoformat(ended)) if ended else b)

    seconds = 0.0
    for began, ended in meter.get("climate_on", []):
        a, b = over(datetime.fromisoformat(since), until, began, ended)
        part = (b - a).total_seconds()
        for drive_began, drive_ended in meter.get("drive", []):
            c, d = over(a, b, drive_began, drive_ended)
            part -= (d - c).total_seconds()
        seconds += max(0.0, part)
    return seconds / 3600


def totals(meter: dict[str, Any]) -> dict[str, Any] | None:
    """What was measured, in all and this month; None before the first reading."""
    if "since" not in meter:
        return None
    days: dict[str, dict[str, float]] = meter.get("days", {})
    ev = sum(d["ev_km"] for d in days.values())
    petrol = sum(d["petrol_km"] for d in days.values())
    waiting = sum(float(p[1]) for p in meter.get("pending", []))
    share = ev / (ev + petrol) if ev + petrol > 0 else 1.0
    return {
        "since": meter["since"],
        "since_day": meter["since_day"],
        "since_odometer": meter["since_odometer"],
        "ev_km": ev + waiting * share,  # the km still waiting go as the others
        "petrol_km": petrol + waiting * (1 - share),
        "kwh": sum(d["kwh"] for d in days.values())
        + sum(_held(p) for p in meter.get("pending", [])),
        "l": sum(d["l"] for d in days.values()),
        "idle_kwh": sum(d["idle_kwh"] for d in days.values()),
        "climate_kwh": sum(d["climate_kwh"] for d in days.values()),
        "pre_kwh": sum(d.get("pre_kwh", 0.0) for d in days.values()),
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
        "pre_kwh": 0.0,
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


def keep_older(old: dict[str, Any], new: dict[str, Any]) -> dict[str, Any]:
    """`new` was rebuilt from the recorder, which keeps some days only: what `old` measured
    before those days (and on the first of them, which the recorder may have in part) stays."""
    if "since" not in old:
        return new
    began = datetime.fromisoformat(new["since"])
    if datetime.fromisoformat(old["since"]) >= began - timedelta(minutes=5):
        return new  # the recorder has it all
    cut = str(new["since_day"])
    days = {d: v for d, v in old.get("days", {}).items() if d <= cut}
    days.update({d: v for d, v in new.get("days", {}).items() if d > cut})
    for key in ("since", "since_day", "since_odometer", "before"):
        if key in old:
            new[key] = old[key]
    new["days"] = dict(sorted(days.items())[-MAX_DAYS:])
    new["trips"] = [
        *(t for t in old.get("trips", []) if t["end"][:10] <= cut),
        *(t for t in new.get("trips", []) if t["end"][:10] > cut),
    ][-MAX_TRIPS:]
    new["pending"] = [
        *(p for p in old.get("pending", []) if p[0] <= cut),
        *new.get("pending", []),
    ]
    new["fills"] = [
        *(f for f in old.get("fills", []) if f[0][:10] <= cut),
        *(f for f in new.get("fills", []) if f[0][:10] > cut),
    ][-MAX_FILLS:]
    return new


def replay(samples: list[tuple[datetime, str, Any]], sizes: Sizes) -> dict[str, Any]:
    """The meter rebuilt from the recorder: samples (when, kind, value), any order; the kinds are
    "odometer", "battery", "fuel", "climate", "motion", "trip_km", "trip_min", "trip_l100" and
    "pos". Readings that came within ``SETTLE`` seconds are one reading."""
    meter: dict[str, Any] = {}
    now: dict[str, Any] = dict.fromkeys(
        ("odometer", "battery", "fuel", "trip_km", "trip_min", "trip_l100", "pos")
    )
    climate = moving = False
    seen_motion = False
    group_at: datetime | None = None

    def flush(at: datetime) -> None:
        nonlocal climate
        r = Reading(at, now["odometer"], now["battery"], now["fuel"], climate)
        r.moving = moving if seen_motion else None
        r.trip_km, r.trip_min = now["trip_km"], now["trip_min"]
        r.trip_l100, r.pos = now["trip_l100"], now["pos"]
        if "last" not in meter:
            start(meter, r)
        else:
            step(meter, r, sizes)
        climate = False

    for when, kind, value in sorted(samples, key=lambda s: s[0]):
        if group_at is not None and when - group_at > timedelta(seconds=SETTLE):
            flush(group_at)
            group_at = None
        if kind == "motion":
            seen_motion, moving = True, bool(value)
            saw_motion(meter, when, moving)
            continue
        if kind == "climate":
            climate = climate or bool(value)
            saw_climate(meter, when, bool(value))
        else:
            now[kind] = value
        if group_at is None:
            group_at = when
    if group_at is not None:
        flush(group_at)
    return meter
