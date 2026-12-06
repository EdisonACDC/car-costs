"""The charge points of a charging station, and which of them suit the car.

A station has pillars ("CS0001", "CS0002"), and each pillar has points: a CCS cable, a Type 2
socket. Every point has its own ID (EVSE ID, "DE*XYZ*E0009999CS0002*01"), printed on its sticker
and in its QR code; one car charges at one point. The sources say what each point is (plug, power,
state, price: MobiData BW / AFIR, the Bundesnetzagentur's register), the receipts which point was
used; the same ID is the same point.

For the car: a point suits it if it has a plug the car takes (Type 2 for AC, CCS for DC) and the
power it gets there is the lower of the point's and the car's own (for example 11 kW AC and
50 kW DC). A plug-in hybrid does not only charge with AC.

The plug of a point is only taken from what is certain (0.5.0rc4): a source with the point's ID,
the user's answer, or a charge there that can only have been DC (more kW than the car takes with
AC). Operators number their points as they like: a QR's "*1" does not say CCS. A point whose ID
was only given in order to a source's point without ID is "to be confirmed" (plug_sure False),
unless all those points have the same kind of plug.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta
from typing import Any

from homeassistant.util import dt as dt_util

from . import charge_qr, operator_data, places, vehicle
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
    site_of,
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
    "site_of",
    "written",
]

AC_PLUGS = frozenset({"Type 2"})
DC_PLUGS = frozenset({"CCS"})
_RANK = {"free": 0, None: 1, "busy": 2, "down": 3}
TARGET = 80  # "≈ 25 min to 80 %"
USED_KEY = "point_used"
USED_FOR = timedelta(hours=12)  # a point chosen is that of the charges in this time
USED_KM = 0.3
NEAR_KM = 0.03  # a receipt this near a station without IDs was charged there;
NAMED_KM = 0.05  # this near, when the receipt names the station's operator
PLUGS_KEY = "point_plugs"  # 0.5.0rc4: the plug of each point, as the user said
PLUG_CHOICES = ("CCS", "Type 2", "CHAdeMO")
DC_KINDS = frozenset({"CCS", "CHAdeMO"})
MAX_PLUGS = 500
AC_MARGIN = 0.5  # kW above the car's AC most: that charge was DC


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
def charge_kw(entry: dict[str, Any]) -> float | None:
    """The average kW of a charge: its kWh over its time (the minutes, the receipt's start and
    end, or the car's); None when its time is not known."""
    kwh = entry.get("kwh") or 0
    minutes = places._float(entry.get("duration_min"))
    if not minutes and entry.get("time_start") and entry.get("time_end"):
        try:
            start = datetime.strptime(str(entry["time_start"])[:5], "%H:%M")
            end = datetime.strptime(str(entry["time_end"])[:5], "%H:%M")
            minutes = ((end - start).total_seconds() / 60) % (24 * 60)
        except ValueError:
            minutes = None
    if not minutes and entry.get("started_at") and entry.get("ended_at"):
        begun = dt_util.parse_datetime(str(entry["started_at"]))
        ended = dt_util.parse_datetime(str(entry["ended_at"]))
        if begun and ended:
            minutes = (ended - begun).total_seconds() / 60
    if not kwh or not minutes or minutes < 5:
        return None
    return round(float(kwh) / (minutes / 60), 1)


def was_dc(entry: dict[str, Any], ac_most: float) -> bool | None:
    """True: the charge was DC for certain (said so, or faster than the car charges with AC);
    None: not known. AC is never certain: the cards say AC when nothing was said."""
    if entry.get("current") == "dc":
        return True
    kw = charge_kw(entry)
    if kw is not None and ac_most > 0 and kw > ac_most + AC_MARGIN:
        return True
    return None


def paid_points(tracker: CarCostTracker, ac_most: float | None = None) -> list[dict[str, Any]]:
    """My charges whose point is known (from the receipt, or chosen), the newest first.
    `ac_most`: the kW the car takes with AC, above which a charge was DC."""
    result = []
    ac_most = ac_most or float(str(DEFAULTS[CONF_CAR_AC_KW]))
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
                "dc": was_dc(entry, ac_most),
                "kw": charge_kw(entry),
                "entry": entry.get("id"),
                "lat": entry.get("latitude"),
                "lon": entry.get("longitude"),
                "name": entry.get("station"),
            }
        )
    return sorted(result, key=lambda p: (p["date"] or "", p["created"]), reverse=True)


def _ids(station: dict[str, Any]) -> list[str]:
    """The IDs known there: of its points, the station's own, and those of its saved QR codes."""
    ids = [p["evse"] for p in station.get("points") or [] if p.get("evse")]
    ids += [e for e in station.get("evse") or [] if e]
    return ids + [q["evse"] for q in station.get("qr_codes") or [] if q.get("evse")]


def _at_station(evse: str, station: dict[str, Any]) -> bool:
    """Whether a point is one of the station's: the same point, pillar or station ("CS0001 · 1"
    and "CS0002 · 1" of "DE*XYZ*E0009999" are both there)."""
    ids = _ids(station)
    site = site_of(evse)
    return any(
        same_point(evse, i)
        or on_pillar(evse, i)
        or on_pillar(i, evse)
        or bool(site and site == site_of(i))
        for i in ids
    )


def _mine_here(paid: dict[str, Any], station: dict[str, Any]) -> bool:
    """A receipt of this station: by its point's ID; where the station has no ID at all, by the
    place it was recorded at."""
    if _at_station(paid["evse"], station):
        return True
    if _ids(station) or None in (paid.get("lat"), paid.get("lon"), station.get("lat")):
        return False
    away = _km((paid["lat"], paid["lon"]), station["lat"], station["lon"])
    named = charge_qr.same_operator(paid.get("name"), station)
    return bool(away <= NEAR_KM or (named and away <= NAMED_KM))


def _is_dc(point: dict[str, Any]) -> bool | None:
    plugs = point.get("plugs") or []
    if not plugs:
        return None
    return any(p.get("dc") or p.get("type") in DC_PLUGS for p in plugs)


def _by_number(number: str) -> tuple[bool, int, str]:
    return (not number.isdigit(), int(number) if number.isdigit() else 0, number)


def _number(evse: str) -> tuple[str, tuple[bool, int, str]]:
    return (pillar_of(evse) or "", _by_number(number_of(evse) or ""))


def name_points(
    known: list[dict[str, Any]],
    codes: list[dict[str, Any]],
    mine: list[dict[str, Any]],
    said: dict[str, str] | None = None,
    told_by_operator: list[tuple[str, bool]] | None = None,
) -> list[dict[str, Any]]:
    """The points with the codes my QR codes and receipts give, where the source has none.

    A source may know a station's points (plug, power) but not their IDs: "Punto", "Punto". The
    IDs of the QR codes saved there and of my receipts ("CS0001 · 2", "CS0002 · 1") are given to
    those points in order (DC to DC where a receipt says so); with as many points as pillars ×
    numbers, the one still missing is filled in too ("CS0001 · 1"). IDs no point takes become
    points of their own.

    The order says which ID a point has, not its plug: where those points have different plugs, a
    point given its ID so is "to be confirmed" (plug_sure False), unless the user said its plug
    (`said`: point ID → plug) or a charge there was DC."""
    said = said or {}
    points = [dict(p) for p in known]
    found: list[dict[str, Any]] = []

    def add(evse: str | None, how: str, dc: bool | None = None) -> None:
        evse = written(evse)
        if not evse or not number_of(evse):
            return
        if any(same_point(evse, p["evse"]) for p in points if p.get("evse")):
            return
        if any(same_point(evse, f["evse"]) for f in found):
            return
        found.append({"evse": evse, "how": how, "dc": dc})

    def told(evse: str | None) -> bool | None:
        plug = said.get(point_id(evse) or "")
        return None if plug is None else plug in DC_KINDS

    for evse, dc in told_by_operator or []:  # 0.5.0rc5: the QR's own page named them
        add(evse, "operator", dc)
    for receipt in mine:
        add(receipt["evse"], "receipt", told(receipt["evse"]) if receipt["dc"] is None else True)
    for q in codes:
        if q.get("point"):
            add(q.get("evse"), "qr", told(q.get("evse")))
    for f in found:  # the receipts' DC first, then the user's word
        if f["dc"] is None:
            f["dc"] = told(f["evse"])
    found.sort(key=lambda f: _number(f["evse"]))
    anonymous = [p for p in points if not p.get("evse")]
    mixed = len({_is_dc(p) for p in anonymous}) > 1
    if anonymous and len(anonymous) > len(found) and found:
        pillars = list(dict.fromkeys(pillar_of(f["evse"]) for f in found))
        numbers = sorted({number_of(f["evse"]) or "" for f in found}, key=_by_number)
        named = [p["evse"] for p in points if p.get("evse")] + [f["evse"] for f in found]
        if len(pillars) * len(numbers) <= len(points):
            for pillar in pillars:
                for number in numbers:
                    evse = f"{pillar}*{number}"
                    if len(found) < len(anonymous) and not any(same_point(evse, n) for n in named):
                        found.append({"evse": evse, "how": "guess", "dc": None})
            found.sort(key=lambda f: _number(f["evse"]))
    for f in found:
        fits = [p for p in anonymous if f["dc"] is None or _is_dc(p) in (None, f["dc"])]
        take = fits[0] if fits else (anonymous[0] if anonymous else None)
        if take is not None:
            anonymous.remove(take)
            take.update({"evse": f["evse"], "short": short_code(f["evse"]), "code_from": f["how"]})
            if mixed and f["dc"] is None:
                take["plug_sure"] = False
        elif f["how"] != "guess":
            plug: list[tuple[str, float | None, bool]] = (
                [] if f["dc"] is None else [("?", None, bool(f["dc"]))]
            )
            points.append({**make(f["evse"], plug), "from_" + f["how"]: True})
    return points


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
    paid = paid if paid is not None else paid_points(tracker, car["ac"])
    codes = charge_qr.for_station(tracker.data, station)
    here = {**station, "qr_codes": codes}
    mine = [p for p in paid if _mine_here(p, here)]
    said = {k: v["plug"] for k, v in (tracker.data.get(PLUGS_KEY) or {}).items()}
    by_operator = operator_data.station_points(tracker.data, codes)
    known = [
        sure_plug(p, tracker.data, mine)
        for p in name_points(list(station.get("points") or []), codes, mine, said, by_operator)
    ]
    points = []
    for point in known:
        item = live(for_car(point, car, power), tracker.data)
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
        "compare": compare(points, car),
        "fit": fit,
        "kw_car": kw_car,
        "usual": usual,
        "last": {k: last[k] for k in ("evse", "short", "date", "price")} if last else None,
    }


# ------------------------------------------------- the plug of a point (0.5.0rc4)
def set_plug(
    data: dict[str, Any], evse: str, plug: str, seen: str | None = None
) -> dict[str, Any] | None:
    """The user says which plug a point has ("Change plug type", the question after a scan, or
    after a charge that did not fit it). `seen`: the charge that was asked about."""
    key = point_id(written(evse))
    if not key or plug not in PLUG_CHOICES:
        return None
    kept: dict[str, Any] = data.setdefault(PLUGS_KEY, {})
    old = kept.get(key) or {}
    seen_list = list(old.get("seen") or [])
    if seen and seen not in seen_list:
        seen_list = [*seen_list, seen][-20:]
    kept[key] = {"plug": plug, "at": dt_util.now().isoformat(), "seen": seen_list}
    for extra in list(kept)[:-MAX_PLUGS]:
        kept.pop(extra)
    return {"evse": key, **kept[key]}


def sure_plug(
    point: dict[str, Any], data: dict[str, Any], mine: list[dict[str, Any]]
) -> dict[str, Any]:
    """The point with the plug as far as it is certain: what the user said wins; a charge there
    that was DC makes a point not known for certain DC; a point marked AC (by a source or by the
    user) where a charge was DC is asked about (plug_check)."""
    evse = point.get("evse")
    if not evse:
        return point
    out = dict(point)
    kept = (data.get(PLUGS_KEY) or {}).get(point_id(evse) or "") or {}
    here = [p for p in mine if same_point(p["evse"], evse)]
    dc_charge = next(
        (p for p in here if p["dc"] and p.get("entry") not in kept.get("seen", [])), None
    )
    plugs = list(out.get("plugs") or [])
    # 0.5.0rc5: the QR's own page says the plug; the user's word counts only if said after that
    op = operator_data.point(data, evse)
    if op and op.get("plug") and not _later(kept.get("at"), op.get("first")):
        dc = bool(op["dc"]) if op.get("dc") is not None else op["plug"] in DC_KINDS
        same = [p for p in plugs if p.get("type") == op["plug"]]
        kw = op.get("kw") or (same[0].get("kw") if same else None)
        out["plugs"] = [{"type": op["plug"], "kw": round(kw) if kw else None, "dc": dc}]
        out.update(plug_sure=True, plug_by="operator")
        if not dc and dc_charge:
            out["plug_check"] = _check(dc_charge)
        return out
    if kept.get("plug") in PLUG_CHOICES:
        plug = kept["plug"]
        dc = plug in DC_KINDS
        same = [p for p in plugs if p.get("type") == plug] or [
            p for p in plugs if bool(p.get("dc") or p.get("type") in DC_PLUGS) == dc
        ]
        out["plugs"] = [{"type": plug, "kw": same[0].get("kw") if same else None, "dc": dc}]
        out.update(plug_sure=True, plug_by="user")
        if not dc and dc_charge:
            out["plug_check"] = _check(dc_charge)
        return out
    known_dc = _is_dc(out)
    if out.get("plug_sure") is False or known_dc is None:
        if dc_charge:  # a charge there was DC: the plug is CCS
            dc_plugs = [p for p in plugs if p.get("dc") or p.get("type") in DC_PLUGS]
            out["plugs"] = dc_plugs or [{"type": "CCS", "kw": None, "dc": True}]
            out.update(plug_sure=True, plug_by="charge")
        else:
            out.update(plug_sure=False, plug_guess=_guess(out))
        return out
    out.update(plug_sure=True, plug_by=out.get("plug_by") or "source")
    if not known_dc and dc_charge:
        out["plug_check"] = _check(dc_charge)
    return out


def _later(said_at: Any, first: Any) -> bool:
    """Whether the user said the plug after the operator's page first said it."""
    said = dt_util.parse_datetime(str(said_at or ""))
    seen = dt_util.parse_datetime(str(first or ""))
    return bool(said and seen and said > seen)


def live(item: dict[str, Any], data: dict[str, Any]) -> dict[str, Any]:
    """The point with what the QR's own page said last: its state since when, its price."""
    op = operator_data.point(data, item.get("evse")) if item.get("evse") else None
    if not op:
        return item
    out = dict(item)
    if op.get("state"):
        out["status"] = operator_data.AS_POINT[op["state"]]
    out["live"] = {"state": op.get("state"), "since": op.get("since"), "checked": op.get("checked")}
    if op.get("price") is not None:
        out["price"] = op["price"]
        out["price_by"] = "operator"
    return out


def compare(points: list[dict[str, Any]], car: dict[str, float]) -> dict[str, Any] | None:
    """AC against DC at this station, for this car: the lowest price of each among the points
    that suit it, the kW it gets and the time to 80 %; how much less the cheaper one costs."""
    best: dict[str, dict[str, Any]] = {}
    for p in points:
        if not p.get("fit") or p.get("price") is None:
            continue
        kind = "dc" if p["dc"] else "ac"
        if kind not in best or p["price"] < best[kind]["price"]:
            best[kind] = {
                "price": p["price"],
                "kw_car": p.get("kw_car"),
                "minutes": p.get("minutes"),
            }
    if len(best) < 2:
        return None
    cheap, dear = sorted(best, key=lambda k: best[k]["price"])
    save = round((best[dear]["price"] - best[cheap]["price"]) / best[dear]["price"] * 100)
    return {**best, "cheaper": cheap if save > 0 else None, "save": save, "car_ac": car["ac"]}


def _check(charge: dict[str, Any]) -> dict[str, Any]:
    return {"kw": charge.get("kw"), "date": charge.get("date"), "entry": charge.get("entry")}


def _guess(point: dict[str, Any]) -> str | None:
    """What is proposed when asking: the plug the point was given in order, if any."""
    for plug in point.get("plugs") or []:
        if plug.get("type") in PLUG_CHOICES:
            return str(plug["type"])
        if plug.get("dc"):
            return "CCS"
    return None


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
