"""Plugged in away from home: unplug notices and the blocking fee. Names and prices are made up."""

from __future__ import annotations

from datetime import timedelta

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import (
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.car_costs import places
from custom_components.car_costs.const import DOMAIN
from custom_components.car_costs.devices import hub_of

from .test_car_costs import BASE, _setup

STATE = "sensor.muster_charging_state"
PLUG = "binary_sensor.muster_charger_connected"
LEVEL = "sensor.muster_battery_percentage"
LIMIT = "number.muster_charge_limit"
WHERE = "device_tracker.muster_position"
AWAY = {"latitude": 51.62, "longitude": 10.66}


def _car(hass: HomeAssistant, state: str, plug: str = "on", level: int = 50, home: bool = False):
    hass.states.async_set(STATE, state)
    hass.states.async_set(PLUG, plug, {"device_class": "plug"})
    hass.states.async_set(
        LEVEL, str(level), {"device_class": "battery", "unit_of_measurement": "%"}
    )
    hass.states.async_set(LIMIT, "80")
    hass.states.async_set(WHERE, "home" if home else "not_home", {} if home else AWAY)


@pytest.fixture(name="phone")
def _phone(hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch):
    async def chargers(tracker, lat, lon, radius, force=False):
        station = {"id": "a", "name": "Muster Station", "lat": 51.6201, "lon": 10.6601, "ac_kw": 22}
        return [station], [], [], None, False

    monkeypatch.setattr(places, "chargers_around", chargers)
    return async_mock_service(hass, "notify", "mobile_app_muster")


async def _start(hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch):
    from custom_components.car_costs import vehicle

    roles = {
        "charge_state": STATE,
        "plug": PLUG,
        "battery": LEVEL,
        "charge_limit": LIMIT,
        "location": WHERE,
    }
    monkeypatch.setattr(vehicle, "roles_of", lambda tracker: roles)
    _car(hass, "ready_for_charging", home=True)
    entry = await _setup(hass, BASE)
    hub_of(hass).notify = ["mobile_app_muster"]
    # the notice on arrival at a station has its own tests (test_charge_qr.py)
    entry.runtime_data.data["charge_qr_options"] = {"propose_scan": False, "notify_arrival": False}
    return entry


async def _pass(hass: HomeAssistant, freezer: FrozenDateTimeFactory, minutes: float) -> None:
    freezer.tick(timedelta(minutes=minutes))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


async def _card(hass: HomeAssistant, **extra) -> None:
    await hass.services.async_call(
        DOMAIN, "set_charge_card", {"name": "Muster Card", "price_ac": 0.5, **extra}, blocking=True
    )


async def test_blocking_fee_warned_before_and_when_it_starts(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch, phone
) -> None:
    entry = await _start(hass, monkeypatch)
    await _card(hass, penalty_ac=0.2, grace_ac=60)
    _car(hass, "charging")
    await hass.async_block_till_done(wait_background_tasks=True)
    session = entry.runtime_data.data["public_charge"]
    assert session["station"] == "Muster Station" and session["per_min"] == 0.2
    await _pass(hass, freezer, 49)
    assert phone == []
    await _pass(hass, freezer, 2)
    assert (
        "starts in 9 minutes" in phone[0].data["message"] and "0.20 EUR" in phone[0].data["message"]
    )
    await _pass(hass, freezer, 10)
    assert "has started" in phone[1].data["message"]
    await _pass(hass, freezer, 30)
    assert len(phone) == 2
    _car(hass, "connect_cable", plug="off")
    await hass.async_block_till_done()
    assert "public_charge" not in entry.runtime_data.data


async def test_unplug_when_full_and_nothing_more_after_unplugging(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch, phone
) -> None:
    entry = await _start(hass, monkeypatch)
    await _card(hass, penalty_ac=0.2, grace_ac=240)
    _car(hass, "charging")
    await hass.async_block_till_done(wait_background_tasks=True)
    _car(hass, "ready_for_charging", level=80)
    await hass.async_block_till_done()
    await _pass(hass, freezer, 3)
    assert [c.data["message"] for c in phone if "receipt" not in c.data["message"]] == [
        "Muster Station: the battery is at its charge limit (80 %). Unplug the car."
    ]
    _car(hass, "connect_cable", plug="off", level=80)
    await hass.async_block_till_done()
    await _pass(hass, freezer, 300)
    assert len([c for c in phone if "Unplug" in c.data["message"]]) == 1
    assert "public_charge" not in entry.runtime_data.data


async def test_no_fee_set_and_at_home(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch, phone
) -> None:
    entry = await _start(hass, monkeypatch)
    await _card(hass)  # no blocking fee on the card
    _car(hass, "charging", home=True)
    await hass.async_block_till_done()
    assert "public_charge" not in entry.runtime_data.data
    _car(hass, "charging")
    await hass.async_block_till_done(wait_background_tasks=True)
    await _pass(hass, freezer, 600)
    assert phone == []
    # a fee set for this station counts, and survives a restart
    await hass.services.async_call(
        DOMAIN,
        "set_station_penalty",
        {"station": "Muster Station", "penalty_per_min": 0.1, "grace_min": 30},
        blocking=True,
    )
    _car(hass, "charging", home=True)
    await hass.async_block_till_done()
    _car(hass, "charging")
    await hass.async_block_till_done(wait_background_tasks=True)
    assert entry.runtime_data.data["public_charge"]["grace"] == 30
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    hub_of(hass).notify = ["mobile_app_muster"]
    await _pass(hass, freezer, 31)
    assert any("has started" in c.data["message"] for c in phone)
