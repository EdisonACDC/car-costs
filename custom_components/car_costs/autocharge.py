"""Charges recognised from the car itself (with a linked car device).

When the charging state turns to "charging" the battery level is noted; when charging has ended
the energy is estimated as (end − start) × usable capacity. At home without a meter on the home
socket it is a home charge; with a meter nothing is added (the meter already counts it); anywhere
else it is a public charge "to confirm" at the public price. The session survives a restart.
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

from . import vehicle
from .const import (
    CONF_BATTERY_CAPACITY,
    CONF_HOME_ENERGY_ENTITY,
    DOMAIN,
    LOCATION_HOME,
    LOCATION_PUBLIC,
    PANEL_URL_PATH,
    SOURCE_AUTO,
)
from .lang import number, text
from .tracker import CarCostTracker

_LOGGER = logging.getLogger(__name__)

# A charge that pauses for less than this goes on as the same charge.
SETTLE = timedelta(minutes=2)
MIN_KWH = 0.5
ACTION_OK = "CAR_COSTS_CHARGE_OK_"


class ChargeWatcher:
    """Follows one car's charging state and battery level."""

    def __init__(self, tracker: CarCostTracker) -> None:
        self.tracker = tracker
        self.hass: HomeAssistant = tracker.hass
        self.roles = vehicle.roles_of(tracker)
        self._unsubs: list[Callable[[], None]] = []
        self._timer: Callable[[], None] | None = None

    @property
    def capacity(self) -> float:
        try:
            return float(self.tracker.opt(CONF_BATTERY_CAPACITY) or 0)
        except (TypeError, ValueError):
            return 0.0

    @callback
    def async_start(self) -> None:
        if not ("charge_state" in self.roles and "battery" in self.roles and self.capacity > 0):
            if self.tracker.data.pop("charge_session", None) is not None:
                self.tracker.save()
            return
        watched = [self.roles[r] for r in ("charge_state", "battery") if r in self.roles]
        self._unsubs.append(async_track_state_change_event(self.hass, watched, self._changed))
        self.evaluate()

    @callback
    def async_stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        self._cancel_timer()

    def _cancel_timer(self) -> None:
        if self._timer is not None:
            self._timer()
            self._timer = None

    @callback
    def _changed(self, _event: Event[EventStateChangedData]) -> None:
        self.evaluate()

    @callback
    def evaluate(self) -> None:
        _raw, category = vehicle.charge_state(self.hass, self.roles)
        if category is None:
            return  # the car is not reachable: nothing is known, nothing changes
        level = vehicle.battery_level(self.hass, self.roles)
        session: dict[str, Any] | None = self.tracker.data.get("charge_session")
        if category == "charging":
            if session is None:
                if level is None:
                    return
                session = {
                    "start_pct": level,
                    "end_pct": level,
                    "started": dt_util.utcnow().isoformat(),
                    "ended": None,
                    "at_home": None,
                }
                self.tracker.data["charge_session"] = session
            self._cancel_timer()
            session["ended"] = None
        elif session is None:
            return
        elif session["ended"] is None:
            session["ended"] = dt_util.utcnow().isoformat()
        if level is not None:
            session["end_pct"] = max(session["end_pct"], level)
        if session["at_home"] is None and (where := vehicle.position(self.hass, self.roles)):
            session["at_home"] = where["home"]
        if session["ended"] is not None and self._timer is None:
            ended = dt_util.parse_datetime(session["ended"]) or dt_util.utcnow()
            wait = max(0.0, (ended + SETTLE - dt_util.utcnow()).total_seconds())
            self._timer = async_call_later(self.hass, wait, self._finish)
        self.tracker.save()

    @callback
    def _finish(self, _now: datetime) -> None:
        self._timer = None
        session = self.tracker.data.pop("charge_session", None)
        if session is None:
            return
        self.tracker.save()
        kwh = round((session["end_pct"] - session["start_pct"]) / 100 * self.capacity, 2)
        if kwh < MIN_KWH:
            return
        at_home = session["at_home"] is True
        if at_home and self.tracker.opt(CONF_HOME_ENERGY_ENTITY):
            return  # the meter on the home socket has counted it
        started = _local_day(session["started"])
        ended = _local_day(session["ended"])
        if self.tracker.manual_charge_since(session["started"], (started, ended), kwh):
            return  # already entered by hand (or from its receipt) meanwhile
        where = None if at_home else vehicle.position(self.hass, self.roles)
        if where and where["home"]:
            where = None  # the car has come home since: that is not where it charged
        item = self.tracker.add_charge(
            kwh,
            None,
            location=LOCATION_HOME if at_home else LOCATION_PUBLIC,
            day=ended,
            source=SOURCE_AUTO,
            confirm=not at_home,
            started=started,
            latitude=where.get("lat") if where else None,
            longitude=where.get("lon") if where else None,
        )
        from .places import look_later  # noqa: PLC0415 - places needs the tracker

        look_later(self.tracker, item)
        self.hass.async_create_task(notify_charge(self.hass, self.tracker, item))


def _local_day(stamp: str) -> str:
    parsed = dt_util.parse_datetime(stamp) or dt_util.utcnow()
    return dt_util.as_local(parsed).date().isoformat()


async def notify_charge(hass: HomeAssistant, tracker: CarCostTracker, item: dict[str, Any]) -> None:
    """ "Charge finished: add the receipt?" on the chosen phones and in Home Assistant."""
    from .devices import hub_of  # noqa: PLC0415

    title = f"{text(hass, 'app_name')} · {tracker.entry.title}"
    message = text(hass, "charge_done", kwh=number(hass, item["kwh"]))
    link = f"/{PANEL_URL_PATH}?receipt={item['id']}"
    persistent_notification.async_create(
        hass,
        f"{message}\n\n[{text(hass, 'add_receipt')}]({link})",
        title=title,
        notification_id=f"{DOMAIN}_charge_{item['id']}",
    )
    data = {
        "title": title,
        "message": message,
        "data": {
            "tag": f"{DOMAIN}_charge_{item['id']}",
            "url": link,
            "clickAction": link,
            "actions": [
                {"action": "URI", "title": text(hass, "add_receipt"), "uri": link},
                {"action": f"{ACTION_OK}{item['id']}", "title": text(hass, "charge_ok")},
            ],
        },
    }
    for service in hub_of(hass).notify:
        try:
            await hass.services.async_call("notify", service, data, blocking=False)
        except Exception:  # noqa: BLE001 - a missing phone must not stop the others
            _LOGGER.warning("Could not notify %s", service)


@callback
def listen_for_answers(hass: HomeAssistant) -> None:
    """The "That's fine" button of the notification."""

    @callback
    def answered(event: Event) -> None:
        action = str(event.data.get("action", ""))
        if not action.startswith(ACTION_OK):
            return
        item_id = action[len(ACTION_OK) :]
        for entry in hass.config_entries.async_loaded_entries(DOMAIN):
            if entry.runtime_data.confirm_entry(item_id):
                persistent_notification.async_dismiss(hass, f"{DOMAIN}_charge_{item_id}")

    hass.bus.async_listen("mobile_app_notification_action", answered)
