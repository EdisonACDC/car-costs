"""The charge points of a charging station, and which of them suit the car.

A station has pillars ("CS0001", "CS0002"), and each pillar has points: a CCS cable, a Type 2
socket. Every point has its own ID (EVSE ID, "DE*XYZ*E0009999CS0002*01"), printed on its sticker
and in its QR code; one car charges at one point. The sources say what each point is (plug, power,
state, price: MobiData BW / AFIR, the Bundesnetzagentur's register), the receipts which point was
used; the same ID is the same point.

For the car: a point suits it if it has a plug the car takes (Type 2 for AC, CCS for DC) and the
power it gets there is the lower of the point's and the car's own (for example 11 kW AC and
50 kW DC). A plug-in hybrid does not only charge with AC.
"""

from __future__ import annotations

from collections import Counter
from datetime import timedelta
from typing import Any

from homeassistant.util import dt as dt_util

from . import charge_qr, places, vehicle
from .const import (
    CONF_BATTERY_CAPACITY,
    CONF_CAR_AC_KW,
    CONF_CAR_DC_KW,
    CONF_CHARGE_EFFICIENCY,
    DEFAULTS,
    KIND_CHARGE,
    LOCATION_HOME,
    TYPE_COMBUSTION,
)
from .sources.base import km as _km
from .sources.evse import (
    make,
    merge,
    number_of,
    on_pillar,
    pillar_of,
    point_id,
    same_point,
    short_code,
    written,
)
from .tracker import CarCostTracker

__all__ = [
    "make",
    "merge",
    "number_of",
    "on_pillar",
    "pillar_of",
    "point_id",
    "same_point",
    "short_code",
    "written",
]

AC_PLUGS = frozenset({"Type 2"})
DC_PLUGS = frozenset({"CCS"})
_RANK = {"free": 0, None: 1, "busy": 2, "down": 3}
TARGET = 80  # "≈ 25 min to 80 %"
USED_KEY = "point_used"
USED_FOR = timedelta(hours=12)  # a point chosen is that of the charges in this time
USED_KM = 0.3


# ------------------------------------------------------------------ the car
def car_power(tracker: CarCostTracker) -> dict[str, float]:
    """{"ac": kW, "dc": kW} the car takes at most; 0: it does not charge that way."""
    if tracker.vehicle_type == TYPE_COMBUSTION:
        return {"ac": 0.0, "dc": 0.0}

    def read(key: str) -> float:
        usual = float(str(DEFAULTS[key]))
        value = places._float(tracker.opt(key))
        return max(0.0, usual if value is None else value)

    return {"ac": read(CONF_CAR_AC_KW), "dc": read(CONF_CAR_DC_KW)}


def battery(tracker: CarCostTracker) -> dict[str, float | None]:
    """What the time to 80 % is worked out from: the level now, the usable kWh, the losses."""
    try:
        level = vehicle.battery_level(tracker.hass, vehicle.roles_of(tracker))
    except Exception:  # noqa: BLE001 - no car: no estimate
        level = None
    capacity = places._float(tracker.opt(CONF_BATTERY_CAPACITY))
    efficiency = places._float(tracker.opt(CONF_CHARGE_EFFICIENCY)) or 90.0
    return {"level": level, "capacity": capacity, "efficiency": min(100.0, max(50.0, efficiency))}


def usable(plug: dict[str, Any], car: dict[str, float]) -> float | None:
    """The kW the car gets from this plug; 0: not for this car; None: the plug is not known."""
    kind = plug.get("type")
    if kind in DC_PLUGS:
        own = car["dc"]
    elif kind in AC_PLUGS and not plug.get("dc"):
        own = car["ac"]
    elif kind in (None, "", "?"):
        return None
    else:
        return 0.0
    if not own:
        return 0.0
    return float(min(plug["kw"], own) if plug.get("kw") else own)


def minutes_to(target: int, power: dict[str, float | None], kw: float | None) -> int | None:
    """≈ minutes from the level now to the target at this power (5 at least, by 5)."""
    level, capacity = power.get("level"), power.get("capacity")
    if not kw or level is None or not capacity or level >= target:
        return None
    socket_kwh = (target - level) / 100 * capacity / ((power.get("efficiency") or 90.0) / 100)
    return max(5, int(round(socket_kwh / kw * 60 / 5)) * 5)


def for_car(
    point: dict[str, Any], car: dict[str, float], power: dict[str, float | None]
) -> dict[str, Any]:
    """The point with what it means for this car: fit (True, False, None: not known), the kW it
    gets (kw_car), the plug it would use, and the time to 80 %."""
    best: tuple[float, dict[str, Any]] | None = None
    unknown = not point.get("plugs")
    for plug in point.get("plugs") or []:
        kw = usable(plug, car)
        if kw is None:
            unknown = True
        elif kw > 0 and (best is None or kw > best[0]):
            best = (kw, plug)
    plug = best[1] if best else ((point.get("plugs") or [None])[0])
    return {
        **point,
        "fit": True if best else (None if unknown else False),
        "plug": plug["type"] if plug else None,
        "kw": plug.get("kw") if plug else None,
        "dc": bool(plug and (plug.get("dc") or plug.get("type") in DC_PLUGS)),
        "kw_car": round(best[0]) if best else None,
        "minutes": minutes_to(TARGET, power, best[0]) if best else None,
    }


def ordered(points: list[dict[str, Any]], car: dict[str, float]) -> list[dict[str, Any]]:
    """DC first where the car takes it; in each group the points that suit it and are free."""
    dc_first = car["dc"] > 0

    def key(p: dict[str, Any]) -> tuple[Any, ...]:
        return (
            p["dc"] != dc_first,
            {True: 0, None: 1, False: 2}[p["fit"]],
            _RANK.get(p.get("status"), 1),
            -(p.get("kw_car") or p.get("kw") or 0),
            p.get("short") or "~",
        )

    return sorted(points, key=key)


def station_fit(station: dict[str, Any], car: dict[str, float]) -> tuple[bool | None, float | None]:
    """Whether the car can charge there at all, and the most it gets: from the points, else from
    the plugs the station has."""
    plugs = [pl for p in station.get("points") or [] for pl in p.get("plugs") or []]
    plugs = plugs or list(station.get("plugs") or [])
    found = [usable(p, car) for p in plugs]
    best = max((kw for kw in found if kw), default=None)
    if best:
        return True, round(best)
    return (None if not plugs or None in found else False), None


# ------------------------------------------------------------------ my charges
def paid_points(tracker: CarCostTracker) -> list[dict[str, Any]]:
    """My charges whose point is known (from the receipt, or chosen), the newest first."""
    result = []
    for entry in tracker.data.get("log", []):
        evse = written(entry.get("evse_id"))
        if entry.get("kind") != KIND_CHARGE or not evse:
            continue
        kwh = entry.get("kwh") or 0
        paid = places._is_paid(entry) and kwh > 0
        result.append(
            {
                "evse": evse,
                "short": short_code(evse),
                "date": entry.get("date"),
                "created": entry.get("created") or "",
                "price": round(entry["total_cost"] / kwh, 3) if paid else None,
                "dc": entry.get("current") == "dc" if entry.get("current") else None,
            }
        )
    return sorted(result, key=lambda p: (p["date"] or "", p["created"]), reverse=True)


def _at_station(evse: str, station: dict[str, Any]) -> bool:
    ids = [p["evse"] for p in station.get("points") or [] if p.get("evse")]
    ids += [e for e in station.get("evse") or [] if e]
    return any(same_point(evse, i) or on_pillar(evse, i) or on_pillar(i, evse) for i in ids)


def usual_point(tracker: CarCostTracker, station: dict[str, Any]) -> str | None:
    """The point I charge at most there (the latest of the most used); else the one chosen last."""
    mine = [p["evse"] for p in paid_points(tracker) if _at_station(p["evse"], station)]
    if mine:
        counted = Counter(point_id(e) for e in mine)
        top = max(counted.values())
        return str(next(e for e in mine if counted[point_id(e)] == top))
    used = tracker.data.get(USED_KEY) or {}
    if used.get("evse") and _at_station(str(used["evse"]), station):
        return str(used["evse"])
    return None


# ------------------------------------------------------------------ one station
def describe(
    tracker: CarCostTracker,
    station: dict[str, Any],
    car: dict[str, float] | None = None,
    power: dict[str, float | None] | None = None,
    paid: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """The station with its points for this car: grouped and in order, each with its QR, what I
    paid there last, and the time to 80 %; "fit" and "kw_car" for the whole station, "last" the
    point I charged at last."""
    car = car if car is not None else car_power(tracker)
    power = power if power is not None else battery(tracker)
    paid = paid if paid is not None else paid_points(tracker)
    known = [dict(p) for p in station.get("points") or []]
    mine = [p for p in paid if _at_station(p["evse"], station)]
    for receipt in mine:  # a point only my receipt knows of
        if known and not any(
            p.get("evse") and same_point(p["evse"], receipt["evse"]) for p in known
        ):
            plug: list[tuple[str, float | None, bool]] = (
                [] if receipt["dc"] is None else [("?", None, bool(receipt["dc"]))]
            )
            known.append({**make(receipt["evse"], plug), "from_receipt": True})
    codes = charge_qr.for_station(tracker.data, station)
    points = []
    for point in known:
        item = for_car(point, car, power)
        if point.get("evse"):
            last = next((p for p in mine if same_point(p["evse"], point["evse"])), None)
            item["mine"] = {"price": last["price"], "date": last["date"]} if last else None
        item["qr"] = charge_qr.qr_for_point(codes, item)
        points.append(item)
    fit, kw_car = station_fit({**station, "points": known}, car)
    usual = usual_point(tracker, {**station, "points": known}) if known else None
    last = next((p for p in mine if p["price"] is not None), None) or (mine[0] if mine else None)

    def as_shown(evse: str | None) -> dict[str, Any] | None:
        """The station's own point for an ID a receipt may write otherwise ("*1", "*01")."""
        return next((p for p in points if evse and same_point(p.get("evse"), evse)), None)

    if usual and (own := as_shown(usual)):
        usual = own["evse"]
    if last:
        own = as_shown(last["evse"])
        last = {**last, **({"evse": own["evse"], "short": own["short"]} if own else {})}
    return {
        **station,
        "points": ordered(points, car),
        "fit": fit,
        "kw_car": kw_car,
        "usual": usual,
        "last": {k: last[k] for k in ("evse", "short", "date", "price")} if last else None,
    }


def offer(found: dict[str, Any]) -> list[dict[str, Any]]:
    """The points to start at, for the arrival notice: the usual one, then the others that suit the
    car and are free; only those with a QR."""
    points = [p for p in found.get("points") or [] if p.get("qr")]
    usual = next(
        (p for p in points if found.get("usual") and same_point(p.get("evse"), found["usual"])),
        None,
    )
    others = [p for p in points if p is not usual and p["fit"] and p.get("status") == "free"]
    return ([usual] if usual else []) + others


# ------------------------------------------------------------------ the point used
def record_used(
    tracker: CarCostTracker,
    evse: str,
    station: str | None = None,
    lat: float | None = None,
    lon: float | None = None,
) -> dict[str, Any] | None:
    """ "I am at CS0002 · 01": kept for the charge that follows (and the one just recorded)."""
    found = written(evse)
    if not found:
        return None
    now = dt_util.utcnow()
    used = {
        "evse": found,
        "short": short_code(found),
        "station": station,
        "lat": lat,
        "lon": lon,
        "at": now.isoformat(),
    }
    tracker.data[USED_KEY] = used
    for entry in reversed(tracker.data.get("log", [])):
        if _takes(entry, used, now):
            entry["evse_id"] = found
            break
    tracker.save()
    return used


def _near(entry_lat: Any, entry_lon: Any, used: dict[str, Any]) -> bool:
    if None in (entry_lat, entry_lon, used.get("lat"), used.get("lon")):
        return True
    return bool(_km((entry_lat, entry_lon), used["lat"], used["lon"]) <= USED_KM)


def _takes(entry: dict[str, Any], used: dict[str, Any], now: Any) -> bool:
    if entry.get("kind") != KIND_CHARGE or entry.get("evse_id"):
        return False
    if entry.get("location") == LOCATION_HOME:
        return False
    made = dt_util.parse_datetime(str(entry.get("created") or ""))
    if made is None or now - made > USED_FOR:
        return False
    return _near(entry.get("latitude"), entry.get("longitude"), used)


def used_now(tracker: CarCostTracker, lat: float | None, lon: float | None) -> str | None:
    """The point chosen for a charge recorded now there, if one was chosen lately."""
    used = tracker.data.get(USED_KEY) or {}
    at = dt_util.parse_datetime(str(used.get("at") or ""))
    if not used.get("evse") or at is None or dt_util.utcnow() - at > USED_FOR:
        return None
    return str(used["evse"]) if _near(lat, lon, used) else None
