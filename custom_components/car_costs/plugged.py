"""While the car is plugged in away from home: say when to unplug.

Two kinds of notice, to the linked phones and in Home Assistant:

* the charge has ended (the battery is at its charge limit) and the cable is still in;
* the card usually used has a blocking fee there: ten minutes before the free time is over, and
  when the fee starts. The fee is whatever was entered on the card or on the station; none is
  assumed.

"Plugged in" ends when the car says so (plug sensor, charging state), when it has moved away, or
is at home. What is known of the charge survives a restart.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.event import async_call_later, async_track_state_change_event
from homeassistant.util import dt as dt_util
from homeassistant.util.location import distance

from . import cards, places, vehicle
from .const import DOMAIN
from .lang import number, text
from .tracker import CarCostTracker

_LOGGER = logging.getLogger(__name__)

KEY = "public_charge"
WARN_BEFORE = timedelta(minutes=10)
# A charge that pauses for less than this has not ended.
SETTLE = timedelta(minutes=2)
GIVE_UP = timedelta(hours=24)
AT_STATION_KM = 0.15
MOVED_KM = 0.3
DC_FROM_KW = 25.0


def _km(a: tuple[float, float], b: tuple[float, float]) -> float:
    return (distance(a[0], a[1], b[0], b[1]) or 0.0) / 1000


def _when(stamp: str) -> datetime:
    return dt_util.parse_datetime(stamp) or dt_util.utcnow()


class PluggedWatcher:
    """Follows one car while it is plugged in somewhere that is not home."""

    def __init__(self, tracker: CarCostTracker) -> None:
        self.tracker = tracker
        self.hass: HomeAssistant = tracker.hass
        self.roles = vehicle.roles_of(tracker)
        self._unsubs: list[Callable[[], None]] = []
        self._timers: dict[str, Callable[[], None]] = {}

    @property
    def session(self) -> dict[str, Any] | None:
        found: dict[str, Any] | None = self.tracker.data.get(KEY)
        return found

    @callback
    def async_start(self) -> None:
        if not ("charge_state" in self.roles and "location" in self.roles):
            if self.tracker.data.pop(KEY, None) is not None:
                self.tracker.save()
            return
        watched = [
            self.roles[r]
            for r in ("charge_state", "plug", "location", "battery")
            if r in self.roles
        ]
        self._unsubs.append(async_track_state_change_event(self.hass, watched, self._changed))
        if self.session is not None:  # after a restart
            if self.session.get("looked"):
                self._schedule()
            else:
                self._look_later()
        self.evaluate()

    @callback
    def async_stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        self._cancel()

    def _cancel(self, name: str | None = None) -> None:
        for key in [name] if name else list(self._timers):
            if unsub := self._timers.pop(key, None):
                unsub()

    @callback
    def _changed(self, _event: Event[EventStateChangedData]) -> None:
        self.evaluate()

    @callback
    def evaluate(self) -> None:
        _raw, category = vehicle.charge_state(self.hass, self.roles)
        where = vehicle.position(self.hass, self.roles)
        session = self.session
        if session is None:
            if category == "charging" and where and "lat" in where and not where["home"]:
                self.tracker.data[KEY] = {
                    "started": dt_util.utcnow().isoformat(),
                    "lat": where["lat"],
                    "lon": where["lon"],
                    "ended": None,
                    "sent": [],
                }
                self.tracker.save()
                self._look_later()
            return
        if self._gone(session, category, where):
            self._cancel()
            self.tracker.data.pop(KEY, None)
            self.tracker.save()
            return
        if category == "charging":
            self._cancel("finished")
            if session["ended"] is not None:
                session["ended"] = None
                self.tracker.save()
        elif category is not None and session["ended"] is None:
            session["ended"] = dt_util.utcnow().isoformat()
            self.tracker.save()
        waiting = session["ended"] is not None and "unplug" not in session["sent"]
        if waiting and "finished" not in self._timers:
            wait = (_when(session["ended"]) + SETTLE - dt_util.utcnow()).total_seconds()
            self._timers["finished"] = async_call_later(self.hass, max(0.0, wait), self._finished)

    def _gone(
        self, session: dict[str, Any], category: str | None, where: dict[str, Any] | None
    ) -> bool:
        plug = self.hass.states.get(self.roles["plug"]) if "plug" in self.roles else None
        if category == "unplugged" or (plug is not None and plug.state == "off"):
            return True
        if where and (
            where["home"]
            or (
                "lat" in where
                and _km((session["lat"], session["lon"]), (where["lat"], where["lon"])) > MOVED_KM
            )
        ):
            return True
        return dt_util.utcnow() - _when(session["started"]) > GIVE_UP

    # ------------------------------------------------------------ where, and what it costs
    @callback
    def _look_later(self) -> None:
        self.tracker.entry.async_create_background_task(
            self.hass, self._look(), f"{DOMAIN}_plugged"
        )

    async def _look(self) -> None:
        """Which station the car is at, and whether the usual card has a blocking fee there."""
        session = self.session
        if session is None:
            return
        here = (session["lat"], session["lon"])
        station: dict[str, Any] | None = None
        try:
            found = (
                await places.chargers_around(self.tracker, round(here[0], 2), round(here[1], 2), 5)
            )[0]
            near = sorted(
                ((_km(here, (c["lat"], c["lon"])), c) for c in found if c.get("lat") is not None),
                key=lambda pair: pair[0],
            )
            if near and near[0][0] <= AT_STATION_KM:
                station = near[0][1]
        except Exception:  # noqa: BLE001 - the notices work without the station's name
            _LOGGER.debug("Could not ask for the station the car is at", exc_info=True)
        if self.session is not session:
            return  # unplugged meanwhile
        session["looked"] = True
        session["station"] = station["name"] if station else None
        card = cards.usual(self.tracker.data)
        if card is not None:
            current = self._current(station)
            at = cards.station_of(self.tracker.data, station["name"]) if station else None
            per_min, grace = cards.penalty_terms(card, current, at)
            if per_min > 0:
                session.update(per_min=per_min, grace=grace, card=card["name"])
        self.tracker.save()
        self._schedule()

    def _current(self, station: dict[str, Any] | None) -> str:
        state = (
            self.hass.states.get(self.roles["charge_power"])
            if "charge_power" in self.roles
            else None
        )
        try:
            power = float(state.state) if state else 0.0
        except ValueError:
            power = 0.0
        if state and state.attributes.get("unit_of_measurement") == "W":
            power /= 1000
        if power > 0:
            return cards.DC if power > DC_FROM_KW else cards.AC
        only_dc = station and station.get("dc_kw") and not station.get("ac_kw")
        return cards.DC if only_dc else cards.AC

    # --------------------------------------------------------------------------- notices
    @callback
    def _schedule(self) -> None:
        session = self.session
        if session is None or not session.get("per_min"):
            return
        now = dt_util.utcnow()
        begins = _when(session["started"]) + timedelta(minutes=session["grace"])
        due = {"soon": begins - WARN_BEFORE, "started": begins}
        if session["grace"] <= 0 or now >= begins:
            del due["soon"]  # nothing left to warn of
        for kind, at in due.items():
            if kind in session["sent"]:
                continue
            self._cancel(kind)
            self._timers[kind] = async_call_later(
                self.hass, max(0.0, (at - now).total_seconds()), self._penalty(kind, begins)
            )

    def _penalty(self, kind: str, begins: datetime) -> Callable[[datetime], None]:
        @callback
        def due(_now: datetime) -> None:
            self._timers.pop(kind, None)
            session = self.session
            if session is None or kind in session["sent"]:
                return
            if not any(c["name"] == session["card"] for c in cards.active(self.tracker.data)):
                return  # the card was switched off meanwhile
            left = max(1, round((begins - dt_util.utcnow()).total_seconds() / 60))
            fee = f"{session['per_min']:.2f}".replace(".", text(self.hass, "decimal"))
            self._tell(
                kind,
                text(
                    self.hass,
                    f"penalty_{kind}",
                    station=self._name(session),
                    min=str(min(left, int(WARN_BEFORE.total_seconds() // 60))),
                    fee=f"{fee} {self.tracker.currency}",
                    card=session["card"],
                ),
            )

        return due

    @callback
    def _finished(self, _now: datetime) -> None:
        self._timers.pop("finished", None)
        session = self.session
        if session is None or session["ended"] is None or "unplug" in session["sent"]:
            return
        level = vehicle.battery_level(self.hass, self.roles)
        limit_state = (
            self.hass.states.get(self.roles["charge_limit"])
            if "charge_limit" in self.roles
            else None
        )
        try:
            limit = float(limit_state.state) if limit_state else 100.0
        except ValueError:
            limit = 100.0
        full = level is not None and level >= limit - 1
        key = "unplug_full" if full else "unplug_done"
        if level is None:
            key = "unplug_ended"
        self._tell(
            "unplug",
            text(
                self.hass,
                key,
                station=self._name(session),
                level="" if level is None else number(self.hass, level)[:-2],
            ),
        )

    def _name(self, session: dict[str, Any]) -> str:
        return str(session.get("station") or text(self.hass, "a_charger"))

    @callback
    def _tell(self, kind: str, message: str) -> None:
        assert self.session is not None
        self.session["sent"].append(kind)
        self.tracker.save()
        self.hass.async_create_task(send(self.hass, self.tracker, kind, message))


async def send(hass: HomeAssistant, tracker: CarCostTracker, kind: str, message: str) -> None:
    from .devices import hub_of  # noqa: PLC0415

    title = f"{text(hass, 'app_name')} · {tracker.entry.title}"
    tag = f"{DOMAIN}_{tracker.entry.entry_id}_{'unplug' if kind == 'unplug' else 'penalty'}"
    persistent_notification.async_create(hass, message, title=title, notification_id=tag)
    data = {"title": title, "message": message, "data": {"tag": tag}}
    for service in hub_of(hass).notify:
        try:
            await hass.services.async_call("notify", service, data, blocking=False)
        except Exception:  # noqa: BLE001 - a missing phone must not stop the others
            _LOGGER.warning("Could not notify %s", service)
