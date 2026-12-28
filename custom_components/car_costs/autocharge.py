"""Charges recognised from the car itself (with a linked car device).

When the charging state turns to "charging" the battery level is noted; when charging has ended
the energy drawn is estimated as (end − start) × usable capacity ÷ charging efficiency, from the
battery's readings between the two (also those the recorder kept). At home without a meter on the
home socket it is a home charge; with a meter nothing is added (the meter already counts it);
anywhere else it is a public charge "to confirm".

Nothing is made up. Without a reading at the start or at the end there is no entry, only a notice
to enter the receipt. Without a known price (what was paid at that place before, or the price the
station publishes) the entry has no cost and counts nowhere until it is confirmed. A position is
taken only if the car reported it for this charge. The session survives a restart.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_change,
)
from homeassistant.util import dt as dt_util
from homeassistant.util.location import distance

from . import consumption, homeplaces, parking, places, refprice, vehicle
from .const import (
    CONF_BATTERY_CAPACITY,
    CONF_CHARGE_EFFICIENCY,
    CONF_HOME_ENERGY_ENTITY,
    DEFAULTS,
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
# The car silent for longer than this during a charge: how it ended is not known.
GAP = timedelta(hours=6)
# Nothing charges longer than this: an older session was never closed.
LONGEST = timedelta(hours=48)
# A position reported this long before the charge began is that of the car being plugged in.
PLUG_IN = timedelta(minutes=15)
MIN_KWH = 0.5
AT_PLACE_KM = 0.15
REMIND_HOUR = 10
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

    @property
    def efficiency(self) -> float:
        """How much of what is drawn from the socket ends up in the battery (0.5–1)."""
        try:
            value = float(str(self.tracker.opt(CONF_CHARGE_EFFICIENCY) or 0))
        except (TypeError, ValueError):
            value = 0.0
        usual = float(str(DEFAULTS[CONF_CHARGE_EFFICIENCY]))
        return min(1.0, max(0.5, (value or usual) / 100))

    @callback
    def async_start(self) -> None:
        self._unsubs.append(
            async_track_time_change(self.hass, self._remind, hour=REMIND_HOUR, minute=0, second=0)
        )
        if dt_util.now().hour >= REMIND_HOUR:
            self._remind(dt_util.now())
        if not ("charge_state" in self.roles and "battery" in self.roles and self.capacity > 0):
            if self.tracker.data.pop("charge_session", None) is not None:
                self.tracker.save()
            return
        watched = [
            self.roles[r] for r in ("charge_state", "battery", "location") if r in self.roles
        ]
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
    def _remind(self, _now: datetime) -> None:
        """The day after: what is still to be confirmed is said once more."""
        for item in self.tracker.take_reminders(dt_util.now().date().isoformat()):
            self.hass.async_create_task(notify_waiting(self.hass, self.tracker, item))

    @callback
    def evaluate(self) -> None:
        now = dt_util.utcnow()
        session: dict[str, Any] | None = self.tracker.data.get("charge_session")
        if session is not None and session["ended"] is None and _broken_off(session, now):
            self._cancel_timer()
            self.tracker.data.pop("charge_session")
            self.tracker.save()
            self.hass.async_create_task(notify_unseen(self.hass, self.tracker, session["started"]))
            session = None
        _raw, category = vehicle.charge_state(self.hass, self.roles)
        if category is None:  # the car is not reachable: nothing is known, since when is noted
            if session is not None and not session.get("lost"):
                session["lost"] = now.isoformat()
                self.tracker.save()
            return
        if session is not None:
            session.pop("lost", None)
        level = vehicle.battery_level(self.hass, self.roles)
        if category == "charging":
            if session is None:
                session = {
                    "start_pct": level,
                    "end_pct": level,
                    "started": now.isoformat(),
                    "ended": None,
                    "at_home": None,
                    "fresh": False,
                }
                self.tracker.data["charge_session"] = session
                if self.tracker.ref_auto:  # the price of when the charge started
                    self.tracker.entry.async_create_background_task(
                        self.hass, self._start_price(session), "car_costs price at the start"
                    )
            self._cancel_timer()
            session["ended"] = None
        elif session is None:
            return
        elif session["ended"] is None:
            session["ended"] = now.isoformat()
        started = _stamp(session["started"])
        if level is not None:
            if session["start_pct"] is None and now - started <= SETTLE:
                session["start_pct"] = level
            known = session["end_pct"]
            session["end_pct"] = level if known is None else max(known, level)
            state = self.hass.states.get(self.roles["battery"])
            if state is not None and state.last_updated > started:
                session["fresh"] = True
        self._note_place(session, now)
        if session["ended"] is not None and self._timer is None:
            wait = max(0.0, (_stamp(session["ended"]) + SETTLE - now).total_seconds())
            self._timer = async_call_later(self.hass, wait, self._finish)
        self.tracker.save()

    async def _start_price(self, session: dict[str, Any]) -> None:
        here = vehicle.position(self.hass, self.roles) or {}
        if "lat" not in here:
            return
        where = (round(here["lat"], 3), round(here["lon"], 3))
        if found := await refprice.market(self.tracker, *where):
            session["ref_price"] = found
            self.tracker.save()

    def _note_place(self, session: dict[str, Any], now: datetime) -> None:
        """Whether this is at home, and where: only from a position that belongs to this charge."""
        if session["ended"] is not None and now - _stamp(session["ended"]) > SETTLE:
            return
        where = vehicle.position(self.hass, self.roles)
        if where is None:
            return
        kept = parking.record(self.tracker, self.roles)
        outdated = kept is not None and parking.outdated(kept)
        if session["at_home"] is None and not outdated:
            session["at_home"] = where["home"]
        if where["home"] or "lat" not in where or kept is None or outdated:
            return
        reported = dt_util.parse_datetime(kept["at"])
        if reported is not None and reported >= _stamp(session["started"]) - PLUG_IN:
            session["spot"] = [where["lat"], where["lon"]]

    @callback
    def _finish(self, _now: datetime) -> None:
        self._timer = None
        session = self.tracker.data.pop("charge_session", None)
        if session is None:
            return
        self.tracker.save()
        self.hass.async_create_task(self._close(session))

    async def _levels(self, session: dict[str, Any]) -> tuple[float | None, float | None]:
        """The battery at the start and at the end; None where that was never reported."""
        started = _stamp(session["started"])
        until = _stamp(session["ended"]) + SETTLE
        try:
            samples = await consumption.recorded(self.hass, self.roles["battery"], started, until)
        except Exception:  # noqa: BLE001 - without the history, what was seen live counts
            _LOGGER.debug("Could not read the battery's history", exc_info=True)
            samples = []
        samples = [(at, v) for at, v in samples if 0 <= v <= 100]
        start, end = session["start_pct"], session["end_pct"]
        if start is None:
            start = next((v for at, v in samples if at <= started + SETTLE), None)
        if values := [v for _at, v in samples]:
            end = max(values if end is None else [end, *values])
        reported = session.get("fresh") or any(
            at > started + timedelta(seconds=1) for at, _v in samples
        )
        if not reported or vehicle.battery_level(self.hass, self.roles) is None:
            end = None
        return start, end

    async def _close(self, session: dict[str, Any]) -> None:
        start, end = await self._levels(session)
        at_home = session["at_home"] is True
        if at_home and self.tracker.opt(CONF_HOME_ENERGY_ENTITY):
            return  # the meter on the home socket has counted it
        if start is None or end is None:
            await notify_unseen(self.hass, self.tracker, session["started"])
            return
        kwh = round((end - start) / 100 * self.capacity / self.efficiency, 2)
        if kwh < MIN_KWH:
            return
        started = _local_day(session["started"])
        ended = _local_day(session["ended"])
        if self.tracker.manual_charge_since(session["started"], (started, ended), kwh):
            return  # already entered by hand (or from its receipt) meanwhile
        spot = None if at_home else session.get("spot")
        known: dict[str, Any] | None = None
        # one of my other homes: a home charge at its own price, whatever the car's zone says
        own = homeplaces.near(self.tracker.data, spot[0], spot[1]) if spot else None
        if own:
            at_home, spot = True, None
            known = {"price": own["price"], "station": None, "source": "place"}
        else:
            known = await self._known_price(spot) if spot else None
        estimate: dict[str, Any] = {
            "estimated": True,
            "soc": [round(start, 1), round(end, 1)],
            "started_at": session["started"],
            "ended_at": session["ended"],
        }
        if price := session.get("ref_price"):
            estimate["ref_price"] = price
        if known:
            estimate.update(price_source=known["source"], price=known["price"])
        item = self.tracker.add_charge(
            kwh,
            round(kwh * known["price"], 2) if known else None,
            location=LOCATION_HOME if at_home else LOCATION_PUBLIC,
            day=ended,
            station=known["station"] if known else None,
            source=SOURCE_AUTO,
            confirm=not at_home,
            started=started,
            latitude=spot[0] if spot else None,
            longitude=spot[1] if spot else None,
            estimate=estimate,
            place=own["name"] if own else None,
        )
        if not own:
            places.look_later(self.tracker, item)
        await notify_charge(self.hass, self.tracker, item)

    async def _known_price(self, spot: list[float]) -> dict[str, Any] | None:
        """The price per kWh known for that place: what I last paid there, else what the station
        publishes. None: not known, and then no price is made up."""
        if paid := self.tracker.last_paid_near(spot[0], spot[1], AT_PLACE_KM):
            return {**paid, "source": "mine"}
        try:
            found = (
                await places.chargers_around(self.tracker, round(spot[0], 2), round(spot[1], 2), 5)
            )[0]
        except Exception:  # noqa: BLE001 - a source that fails gives no price
            _LOGGER.debug("Could not ask for the station the car charged at", exc_info=True)
            return None
        near = sorted(
            (
                ((distance(spot[0], spot[1], c["lat"], c["lon"]) or 0.0) / 1000, c)
                for c in found
                if c.get("lat") is not None
            ),
            key=lambda pair: pair[0],
        )
        if not near or near[0][0] > AT_PLACE_KM:
            return None
        station = near[0][1]
        price = station.get("price")
        if not price or station.get("currency", self.tracker.currency) != self.tracker.currency:
            return None
        return {"price": float(price), "station": station.get("name") or None, "source": "public"}


def _stamp(value: str) -> datetime:
    return dt_util.parse_datetime(value) or dt_util.utcnow()


def _broken_off(session: dict[str, Any], now: datetime) -> bool:
    """A charge that can no longer be followed to its end."""
    lost = session.get("lost")
    if lost and now - _stamp(lost) > GAP:
        return True
    return now - _stamp(session["started"]) > LONGEST


def _local_day(stamp: str) -> str:
    return dt_util.as_local(_stamp(stamp)).date().isoformat()


def _short_day(day: str) -> str:
    return f"{day[8:10]}/{day[5:7]}"


async def _tell(
    hass: HomeAssistant,
    tracker: CarCostTracker,
    tag: str,
    message: str,
    link: str,
    more: list[dict[str, str]],
) -> None:
    """One notice, on the chosen phones and in Home Assistant."""
    from .devices import hub_of  # noqa: PLC0415

    title = f"{text(hass, 'app_name')} · {tracker.entry.title}"
    persistent_notification.async_create(
        hass,
        f"{message}\n\n[{text(hass, 'add_receipt')}]({link})",
        title=title,
        notification_id=tag,
    )
    data = {
        "title": title,
        "message": message,
        "data": {
            "tag": tag,
            "url": link,
            "clickAction": link,
            "actions": [{"action": "URI", "title": text(hass, "add_receipt"), "uri": link}, *more],
        },
    }
    for service in hub_of(hass).notify:
        try:
            await hass.services.async_call("notify", service, data, blocking=False)
        except Exception:  # noqa: BLE001 - a missing phone must not stop the others
            _LOGGER.warning("Could not notify %s", service)


def _fine(hass: HomeAssistant, item: dict[str, Any]) -> list[dict[str, str]]:
    """ "That's fine" only where there is nothing left to enter."""
    if item.get("unpriced"):
        return []
    return [{"action": f"{ACTION_OK}{item['id']}", "title": text(hass, "charge_ok")}]


async def notify_charge(hass: HomeAssistant, tracker: CarCostTracker, item: dict[str, Any]) -> None:
    """ "Charge finished: add the receipt?"""
    key = "charge_done_noprice" if item.get("unpriced") else "charge_done"
    await _tell(
        hass,
        tracker,
        f"{DOMAIN}_charge_{item['id']}",
        text(hass, key, kwh=number(hass, item["kwh"])),
        f"/{PANEL_URL_PATH}?receipt={item['id']}",
        _fine(hass, item),
    )


async def notify_unseen(hass: HomeAssistant, tracker: CarCostTracker, started: str) -> None:
    """A charge was seen, but not how much: the receipt says it."""
    await _tell(
        hass,
        tracker,
        f"{DOMAIN}_{tracker.entry.entry_id}_unseen",
        text(hass, "charge_unseen", date=_short_day(_local_day(started))),
        f"/{PANEL_URL_PATH}?add=charge",
        [],
    )


async def notify_waiting(
    hass: HomeAssistant, tracker: CarCostTracker, item: dict[str, Any]
) -> None:
    await _tell(
        hass,
        tracker,
        f"{DOMAIN}_charge_{item['id']}",
        text(
            hass,
            "charge_waiting",
            date=_short_day(item["date"]),
            kwh=number(hass, item["kwh"]),
        ),
        f"/{PANEL_URL_PATH}?receipt={item['id']}",
        _fine(hass, item),
    )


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
