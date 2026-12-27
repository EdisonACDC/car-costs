"""Where the car was parked, and since when.

Car integrations usually send a position only when the car has been parked, and nothing while it
drives. So the last parking is remembered (also across restarts, which would otherwise make it
look new), together with the km and the lock at that time: if those change later and the position
does not, the position is not up to date.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any

from homeassistant.core import Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util

from . import geocode, vehicle
from .const import CONF_CAR_ADDRESS, CONF_ODOMETER_ENTITY
from .tracker import CarCostTracker

KEY = "parked"
# What the car sends belongs together if it arrives within this time.
SETTLE = timedelta(minutes=10)
KM_STEP = 1.0
# A car that was only locked or unlocked may well not have moved: that doubt does not last.
LOCK_DOUBT = timedelta(hours=2)

# Attributes in which an integration says when the position was taken.
STAMPS = (
    "parked_at",
    "car_captured",
    "car_captured_timestamp",
    "captured_at",
    "gps_timestamp",
    "position_timestamp",
    "timestamp",
    "last_updated",
    "last_update",
)
TRIP_ENDS = ("end_time", "ended_at", "trip_end", "end", "timestamp")
_DRIVING = ("driv", "moving", "in_motion", "in motion", "in_movement", "fahrt", "marcia", "jízd")


def _time(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        found: datetime | None = value
    elif isinstance(value, str) and "T" in value.replace(" ", "T") and ":" in value:
        found = dt_util.parse_datetime(value)
    else:
        return None
    if found is None:
        return None
    return dt_util.as_utc(found)


def _stamp_of(state: State) -> datetime | None:
    now = dt_util.utcnow()
    for key in STAMPS:
        found = _time(state.attributes.get(key))
        if found is not None and found <= now + timedelta(minutes=5):
            return found
    return None


def _odometer(tracker: CarCostTracker, roles: dict[str, Any]) -> State | None:
    entity_id = roles.get("odometer") or tracker.opt(CONF_ODOMETER_ENTITY)
    return tracker.hass.states.get(str(entity_id)) if entity_id else None


def _km_of(state: State | None) -> float | None:
    try:
        return float(state.state) if state else None
    except ValueError:
        return None


def _lock_of(hass: HomeAssistant, roles: dict[str, Any]) -> tuple[str, State] | None:
    """("locked" | "unlocked", the state that says so)."""
    state = hass.states.get(str(roles.get("lock") or ""))
    if state is not None and state.state in ("locked", "unlocked"):
        return state.state, state
    state = hass.states.get(str(roles.get("locked") or ""))
    if state is not None and state.state in ("on", "off"):  # device class "lock": on = unlocked
        return ("unlocked" if state.state == "on" else "locked"), state
    return None


def record(tracker: CarCostTracker, roles: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """Take note of what the car says now; return the last parking known."""
    hass = tracker.hass
    roles = vehicle.roles_of(tracker) if roles is None else roles
    kept: dict[str, Any] | None = tracker.data.get(KEY)
    entity_id = str(roles.get("location") or "")
    if kept and kept.get("entity") != entity_id:
        kept = None  # another car or tracker
    state = hass.states.get(entity_id)
    lat = state.attributes.get("latitude") if state else None
    lon = state.attributes.get("longitude") if state else None
    odometer = _odometer(tracker, roles)
    km = _km_of(odometer)
    lock = _lock_of(hass, roles)
    if state is None or not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
        lat = lon = None
    before = dict(kept) if kept else None
    if lat is not None and lon is not None:
        assert state is not None
        said = _stamp_of(state)
        new = kept is None or abs(kept["lat"] - lat) >= 1e-6 or abs(kept["lon"] - lon) >= 1e-6
        if not new and kept is not None and said is not None:
            noted = dt_util.parse_datetime(kept["at"])
            new = noted is None or said > noted  # parked again at the very same spot
        if new:
            kept = {
                "entity": entity_id,
                "lat": lat,
                "lon": lon,
                "at": (said or state.last_updated).isoformat(),
                "km": km,
                "lock": lock[0] if lock else None,
                "km_at": None,  # since when the km, or the lock, say something happened after
                "lock_at": None,
            }
    if kept is None:
        return None
    kept = dict(kept)
    since = dt_util.parse_datetime(kept["at"]) or dt_util.utcnow()
    for key, value, source in (
        ("km", km, odometer),
        ("lock", lock[0] if lock else None, lock[1] if lock else None),
    ):
        if value is None or source is None:
            continue
        old = kept.get(key)
        if old is None:
            kept[key] = value
            continue
        if (value - old < KM_STEP) if key == "km" else value == old:
            continue
        kept[key] = value
        if source.last_changed - since > SETTLE:
            kept[f"{key}_at"] = source.last_changed.isoformat()
    if kept != before:
        tracker.data[KEY] = kept
        tracker.save()
    return kept


def says_moving(entity_id: str, value: str) -> bool:
    """Whether a state of the movement entity means the car is driving."""
    if entity_id.startswith("binary_sensor."):
        return value == "on"
    value = value.lower()
    return "park" not in value and any(word in value for word in _DRIVING)


def _moving(hass: HomeAssistant, roles: dict[str, Any]) -> bool:
    state = hass.states.get(str(roles.get("motion") or ""))
    return state is not None and says_moving(state.entity_id, state.state)


def _last_trip(hass: HomeAssistant, roles: dict[str, Any]) -> datetime | None:
    state = hass.states.get(str(roles.get("last_trip") or ""))
    if state is None:
        return None
    if found := _time(state.state):
        return found
    return next((t for k in TRIP_ENDS if (t := _time(state.attributes.get(k)))), None)


def outdated(kept: dict[str, Any]) -> bool:
    """The km rose, or lately the lock changed, after the position: and the position did not."""
    if kept.get("km_at"):
        return True
    locked = dt_util.parse_datetime(kept.get("lock_at") or "")
    return locked is not None and dt_util.utcnow() - locked < LOCK_DOUBT


def brand(tracker: CarCostTracker) -> str:
    """Who makes the car, as the device says; empty if it does not."""
    device = vehicle.device_id(tracker)
    entry = dr.async_get(tracker.hass).async_get(device) if device else None
    return (entry.manufacturer or "") if entry else ""


def car_location(tracker: CarCostTracker, roles: dict[str, Any]) -> dict[str, Any] | None:
    """Where the car is, or was last parked.

    ``status``: "parked", "driving" (it moves, or a trip ended after this position) or "last"
    (the car gives no position at the moment). ``stale``: km or lock changed since, the position
    did not.
    """
    hass = tracker.hass
    now = vehicle.position(hass, roles)
    kept = record(tracker, roles)
    if now is None and kept is None:
        return None
    result: dict[str, Any] = dict(now) if now else {"state": "unknown", "home": False}
    live = "lat" in result
    if kept is None:
        return result
    if not live:
        result |= vehicle.place(hass, kept["lat"], kept["lon"])
    at = dt_util.parse_datetime(kept["at"]) or dt_util.utcnow()
    trip = _last_trip(hass, roles)
    if _moving(hass, roles) or (trip is not None and trip - at > SETTLE):
        status = "driving"
    else:
        status = "parked" if live else "last"
    result |= {
        "at": kept["at"],
        "status": status,
        "stale": status == "parked" and outdated(kept),
        "brand": brand(tracker),
        "address": None,
    }
    if not result["home"] and tracker.opt(CONF_CAR_ADDRESS):
        result["address"] = geocode.address(tracker, kept["lat"], kept["lon"])
    return result


class ParkingWatcher:
    """Notes a parking when the car reports it, also while nobody looks."""

    def __init__(self, tracker: CarCostTracker) -> None:
        self.tracker = tracker
        self.roles = vehicle.roles_of(tracker)
        self._unsub: Callable[[], None] | None = None

    @callback
    def async_start(self) -> None:
        if "location" not in self.roles:
            return
        watched = [self.roles[r] for r in ("location", "lock", "locked") if r in self.roles]
        if meter := self.roles.get("odometer") or self.tracker.opt(CONF_ODOMETER_ENTITY):
            watched.append(str(meter))
        self._unsub = async_track_state_change_event(self.tracker.hass, watched, self._changed)
        record(self.tracker, self.roles)

    @callback
    def async_stop(self) -> None:
        if self._unsub:
            self._unsub()
            self._unsub = None

    @callback
    def _changed(self, _event: Event[EventStateChangedData]) -> None:
        record(self.tracker, self.roles)
