"""The notice of a cheap refuel or charge near the car (0.5.0rc9), off unless turned on.

When the battery or the tank goes below the threshold chosen, and there is a place within the
radius from the car, ONE notice goes to the phones chosen, with the cheapest place:

* electricity: the real price for this car (AC up to its own kW, DC up to its own kW), the cards
  switched on and their blocking fees included; home, when it costs less, is said too;
* petrol / diesel: the price now of the grade chosen;
* "Battery + petrol" (plug-in hybrids): one notice with both lines.

Never while charging, at most once every 3 hours for each kind, again only once the level went
down 10 points more or the car moved more than 5 km, and not in the quiet hours (22–7 if on).
The car's position comes from its own integration (MySkoda: after it is opened or locked), so the
notice comes when the car stands, not while driving.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any

from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.event import async_call_later, async_track_state_change_event
from homeassistant.util import dt as dt_util

from . import cards, parking, places, vehicle
from .const import (
    CONF_BATTERY_CAPACITY,
    DOMAIN,
    PANEL_URL_PATH,
    TYPE_COMBUSTION,
    TYPE_ELECTRIC,
)
from .lang import text
from .sources.base import km as _km
from .tracker import CarCostTracker

_LOGGER = logging.getLogger(__name__)

KEY = "refuel_alert"
SENT_KEY = "refuel_alert_sent"
KINDS = ("battery", "petrol", "both", "diesel")
GRADES = ("e10", "e5", "diesel")
DEFAULTS: dict[str, Any] = {
    "on": False,
    "kind": None,  # None: the one that suits the car (proposed())
    "battery_pct": 20,
    "tank_pct": 25,
    "radius_km": 3.0,
    "notify": [],
    "grade": "e10",
    "quiet": True,
    "quiet_from": 22,
    "quiet_to": 7,
}
EVERY = timedelta(hours=3)  # at most one notice of a kind this often
LOWER = 10.0  # ... and again only once the level went down this much more
MOVED_KM = 5.0  # ... or the car moved this far
TARGET = 80  # % the charge is counted up to (as points.TARGET)
SETTLE_S = 120  # seconds without news from the car before looking


# ------------------------------------------------------------------ options
def proposed(tracker: CarCostTracker) -> str:
    """The kind that suits the car: battery, both (plug-in hybrid), diesel (combustion)."""
    if tracker.vehicle_type == TYPE_ELECTRIC:
        return "battery"
    if tracker.vehicle_type == TYPE_COMBUSTION:
        return "diesel"
    return "both"


def kinds(tracker: CarCostTracker) -> tuple[str, ...]:
    """The kinds that suit the car (0.5.1b2): an electric car only the battery, a plug-in hybrid
    (petrol) battery, petrol or both, a combustion car petrol or diesel (its fuel is not set)."""
    if tracker.vehicle_type == TYPE_ELECTRIC:
        return ("battery",)
    if tracker.vehicle_type == TYPE_COMBUSTION:
        return ("petrol", "diesel")
    return ("battery", "petrol", "both")


def options(tracker: CarCostTracker) -> dict[str, Any]:
    chosen = {**DEFAULTS, **(tracker.data.get(KEY) or {})}
    if chosen["kind"] not in kinds(tracker):
        chosen["kind"] = proposed(tracker)
    return chosen


def _clamp(value: Any, low: float, high: float) -> float:
    return float(min(high, max(low, float(value))))


def set_options(tracker: CarCostTracker, changes: dict[str, Any]) -> dict[str, Any]:
    chosen = options(tracker)
    if "on" in changes:
        chosen["on"] = bool(changes["on"])
    if changes.get("kind") in kinds(tracker):
        chosen["kind"] = changes["kind"]
    if changes.get("grade") in GRADES:
        chosen["grade"] = changes["grade"]
    if changes.get("battery_pct") is not None:
        chosen["battery_pct"] = round(_clamp(changes["battery_pct"], 5, 90))
    if changes.get("tank_pct") is not None:
        chosen["tank_pct"] = round(_clamp(changes["tank_pct"], 5, 90))
    if changes.get("radius_km") is not None:
        chosen["radius_km"] = round(_clamp(changes["radius_km"], 1, 10), 1)
    if isinstance(changes.get("notify"), list):
        known = set(notify_services(tracker.hass))
        chosen["notify"] = [str(s) for s in changes["notify"] if str(s) in known][:10]
    if "quiet" in changes:
        chosen["quiet"] = bool(changes["quiet"])
    for edge in ("quiet_from", "quiet_to"):
        if changes.get(edge) is not None:
            chosen[edge] = int(_clamp(changes[edge], 0, 23))
    tracker.data[KEY] = chosen
    return chosen


def notify_services(hass: HomeAssistant) -> list[str]:
    """The phones that can be notified (notify.mobile_app_…), as Home Assistant names them."""
    return sorted(
        s for s in hass.services.async_services_for_domain("notify") if s.startswith("mobile_app_")
    )


# ------------------------------------------------------------------ what the car says
def _levels(tracker: CarCostTracker) -> dict[str, float | None]:
    return tracker.levels()


def _spot(tracker: CarCostTracker) -> tuple[float, float] | None:
    where = parking.car_location(tracker, vehicle.roles_of(tracker))
    if where and where.get("lat") is not None and where.get("lon") is not None:
        return float(where["lat"]), float(where["lon"])
    return None


def _charging(tracker: CarCostTracker) -> bool:
    _raw, category = vehicle.charge_state(tracker.hass, vehicle.roles_of(tracker))
    return category == "charging"


async def _around(tracker: CarCostTracker, radius_km: float) -> dict[str, Any]:
    """Chargers and petrol stations around the car, as the map has them (with the cards)."""
    radius = next((r for r in places.RADII if r >= radius_km), places.RADII[-1])
    return await places.map_data(tracker, radius, "car")


# ------------------------------------------------------------------ the rules
def quiet_now(chosen: dict[str, Any], now: datetime) -> bool:
    if not chosen["quiet"]:
        return False
    start, end, hour = int(chosen["quiet_from"]), int(chosen["quiet_to"]), now.hour
    if start == end:
        return False
    return start <= hour < end if start < end else hour >= start or hour < end


def allowed(
    sent: dict[str, Any] | None, level: float, spot: tuple[float, float], now: datetime
) -> bool:
    """Anti-spam for one kind: at most every 3 hours, and again only 10 points lower or 5 km
    farther than the last notice."""
    if not sent:
        return True
    at = dt_util.parse_datetime(str(sent.get("at") or ""))
    if at is not None and now - at < EVERY:
        return False
    lower = level <= float(sent.get("level", 100)) - LOWER
    moved = (
        sent.get("lat") is not None and _km(spot, float(sent["lat"]), float(sent["lon"])) > MOVED_KM
    )
    return bool(lower or moved)


def _dec(hass: HomeAssistant, value: float, digits: int) -> str:
    return f"{value:.{digits}f}".replace(".", text(hass, "decimal"))


def cheapest_charger(
    chargers: list[dict[str, Any]],
    radius_km: float,
    kwh: float,
    my_cards: list[dict[str, Any]] | None = None,
) -> dict[str, Any] | None:
    """The cheapest place to charge within the radius, for this car: per kWh, with the blocking
    fee of a card spread over the kWh of the charge. {"charger", "price", "card", "compare"}."""
    by_id = {card.get("id"): card for card in my_cards or []}
    best: dict[str, Any] | None = None
    for c in chargers:
        if c.get("km") is None or c["km"] > radius_km or c.get("fit") is False:
            continue
        compare = c.get("compare") or {}
        options_: list[tuple[float, str | None]] = []
        for current in ("ac", "dc"):
            if (got := compare.get(current)) and got.get("price") is not None:
                options_.append((float(got["price"]), None))
        if c.get("best_price") is not None:
            options_.append((float(c["best_price"]), None))
        for offer in c.get("cards") or []:
            for current in ("ac", "dc"):
                value = offer.get(current)
                if value is None:
                    continue
                minutes = (compare.get(current) or {}).get("minutes")
                terms = by_id.get(offer.get("id")) or {}
                per_min, grace = cards.penalty_terms(terms, current, c.get("penalty"))
                fee = cards.penalty(per_min, grace, minutes)
                options_.append((float(value) + fee / max(1.0, kwh), offer.get("name")))
        if not options_:
            continue
        price, card = min(options_, key=lambda o: o[0])
        if best is None or (price, c["km"]) < (best["price"], best["charger"]["km"]):
            best = {"charger": c, "price": price, "card": card, "compare": compare or None}
    return best


def cheapest_fuel(
    stations: list[dict[str, Any]], radius_km: float, grade: str
) -> dict[str, Any] | None:
    best: dict[str, Any] | None = None
    for s in stations:
        price = (s.get("prices") or {}).get(grade)
        if price is None or s.get("km") is None or s["km"] > radius_km:
            continue
        if best is None or (price, s["km"]) < (best["price"], best["station"]["km"]):
            best = {"station": s, "price": float(price)}
    return best


def battery_line(
    hass: HomeAssistant, level: float, found: dict[str, Any], home: float | None
) -> str:
    c, compare = found["charger"], found["compare"] or {}
    parts: list[str] = []
    for current in ("ac", "dc"):
        if (got := compare.get(current)) and got.get("price") is not None:
            minutes = f" (≈{got['minutes']} min)" if got.get("minutes") else ""
            unit = " €/kWh" if not parts else ""
            parts.append(f"{current.upper()} {_dec(hass, got['price'], 2)}{unit}{minutes}")
    if not parts or (
        found["card"]
        and found["price"]
        < min((compare[k]["price"] for k in ("ac", "dc") if compare.get(k)), default=99)
    ):
        card = f" ({found['card']})" if found["card"] else ""
        parts.insert(0, f"{_dec(hass, found['price'], 2)} €/kWh{card}")
    line = text(
        hass,
        "alert_battery",
        level=str(round(level)),
        place=str(c.get("name") or text(hass, "a_charger")).split(" · ")[0],
        km=_dec(hass, c["km"], 1),
        prices=" · ".join(parts),
    )
    if home is not None and home < found["price"]:
        line += " · " + text(hass, "alert_home", price=_dec(hass, home, 2))
    return line


def tank_line(hass: HomeAssistant, level: float, found: dict[str, Any], grade: str) -> str:
    s = found["station"]
    return text(
        hass,
        "alert_tank",
        level=str(round(level)),
        place=str(s.get("brand") or s.get("name") or "?"),
        km=_dec(hass, s["km"], 1),
        grade=text(hass, f"grade_{grade}"),
        price=_dec(hass, found["price"], 3),
    )


def _maps(lat: float, lon: float) -> str:
    return f"https://www.google.com/maps/dir/?api=1&destination={lat:.5f},{lon:.5f}"


# ------------------------------------------------------------------ the check
async def check(tracker: CarCostTracker, now: datetime | None = None) -> dict[str, Any] | None:
    """Looks once; sends the notice if it is due. Returns what was sent (None: nothing)."""
    hass = tracker.hass
    chosen = options(tracker)
    now = now or dt_util.now()
    if not chosen["on"] or not chosen["notify"] or quiet_now(chosen, now):
        return None
    if _charging(tracker):
        return None
    spot = _spot(tracker)
    if spot is None:
        return None
    levels = _levels(tracker)
    kind = chosen["kind"]
    want = {
        "battery": kind in ("battery", "both"),
        "tank": kind in ("petrol", "both", "diesel"),
    }
    sent: dict[str, Any] = tracker.data.setdefault(SENT_KEY, {})
    due: dict[str, float] = {}
    for part, threshold, level in (
        ("battery", chosen["battery_pct"], levels.get("battery")),
        ("tank", chosen["tank_pct"], levels.get("fuel")),
    ):
        if not want[part] or level is None:
            continue
        if level > threshold:
            sent.pop(part, None)  # back above: the next time down is news again
            continue
        if allowed(sent.get(part), level, spot, now):
            due[part] = level
    if not due:
        return None

    found = await _around(tracker, chosen["radius_km"])
    lines: list[str] = []
    first: dict[str, Any] | None = None
    qr_url: str | None = None
    if "battery" in due:
        capacity = tracker._num(CONF_BATTERY_CAPACITY) or 0.0
        kwh = max(1.0, (TARGET - due["battery"]) / 100 * capacity)
        best = cheapest_charger(
            found.get("chargers") or [], chosen["radius_km"], kwh, cards.active(tracker.data)
        )
        if best:
            home = tracker.electricity_price or None
            lines.append(battery_line(hass, due["battery"], best, home))
            first = best["charger"]
            codes = best["charger"].get("qr") or []
            qr_url = codes[0].get("url") if codes and isinstance(codes[0], dict) else None
    if "tank" in due:
        grade = "diesel" if kind == "diesel" else chosen["grade"]
        best_fuel = cheapest_fuel(found.get("fuel") or [], chosen["radius_km"], grade)
        if best_fuel:
            lines.append(tank_line(hass, due["tank"], best_fuel, grade))
            first = first or best_fuel["station"]
    if not lines or first is None:
        return None

    actions = [
        {
            "action": "URI",
            "title": text(hass, "alert_go"),
            "uri": _maps(first["lat"], first["lon"]),
        },
        {"action": "URI", "title": text(hass, "alert_open"), "uri": f"/{PANEL_URL_PATH}?tab=map"},
    ]
    if qr_url:
        actions.append({"action": "URI", "title": text(hass, "start_pay"), "uri": qr_url})
    message = {
        "title": f"{text(hass, 'app_name')} · {tracker.entry.title}",
        "message": "\n".join(lines),
        "data": {"tag": f"{DOMAIN}_{tracker.entry.entry_id}_refuel", "actions": actions},
    }
    for service in chosen["notify"]:
        try:
            await hass.services.async_call("notify", service, message, blocking=False)
        except Exception:  # noqa: BLE001 - a missing phone must not stop the others
            _LOGGER.warning("Could not notify %s", service)
    for part, level in due.items():
        sent[part] = {"at": now.isoformat(), "level": level, "lat": spot[0], "lon": spot[1]}
    tracker.save()
    return message


class RefuelWatcher:
    """Looks after the car's levels and position settled (SETTLE_S), when the notice is on."""

    def __init__(self, tracker: CarCostTracker) -> None:
        self.tracker = tracker
        self.hass: HomeAssistant = tracker.hass
        self._unsub: Callable[[], None] | None = None
        self._timer: Callable[[], None] | None = None

    @callback
    def async_start(self) -> None:
        roles = vehicle.roles_of(self.tracker)
        watched = [e for e in self.tracker._level_entities().values() if e]
        watched += [roles[r] for r in ("location", "charge_state") if roles.get(r)]
        if watched:
            self._unsub = async_track_state_change_event(self.hass, watched, self._changed)

    @callback
    def async_stop(self) -> None:
        if self._unsub:
            self._unsub()
            self._unsub = None
        if self._timer:
            self._timer()
            self._timer = None

    @callback
    def _changed(self, _event: Event[EventStateChangedData]) -> None:
        if not options(self.tracker)["on"]:
            return
        if self._timer:
            self._timer()
        self._timer = async_call_later(self.hass, SETTLE_S, self._run)

    @callback
    def _run(self, _now: Any) -> None:
        self._timer = None
        self.tracker.entry.async_create_background_task(
            self.hass, self._safe(), f"{DOMAIN}_refuel_alert"
        )

    async def _safe(self) -> None:
        try:
            await check(self.tracker)
        except Exception:  # noqa: BLE001 - a notice must never break the integration
            _LOGGER.debug("The refuel notice could not look around", exc_info=True)
