"""0.4.0b6: the age of the lock state, what is open, a wake-up at most every 10 minutes."""

from __future__ import annotations

from datetime import timedelta

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.car_costs import vehicle

from .test_car_costs import BASE, _setup

LOCKED = "binary_sensor.muster_vehicle_locked"
BOOT = "binary_sensor.muster_trunk"
DOOR = "binary_sensor.muster_front_left_door"
STAMP = "sensor.muster_last_update"
WAKE = "button.muster_wakeup"


async def _car(hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch):
    roles = {"locked": LOCKED, "openings": [BOOT, DOOR], "last_update": STAMP, "refresh": WAKE}
    monkeypatch.setattr(vehicle, "roles_of", lambda tracker: roles)
    return await _setup(hass, BASE)


@pytest.mark.parametrize(("state", "locked"), [("on", False), ("off", True)])
async def test_lock_device_class(
    hass: HomeAssistant, monkeypatch, state: str, locked: bool
) -> None:
    entry = await _car(hass, monkeypatch)
    hass.states.async_set(LOCKED, state, {"device_class": "lock"})
    assert vehicle.vehicle_state(entry.runtime_data)["security"]["locked"] is locked


async def test_age_of_the_data_and_what_is_open(hass: HomeAssistant, monkeypatch) -> None:
    entry = await _car(hass, monkeypatch)
    hass.states.async_set(LOCKED, "on", {"device_class": "lock"})
    hass.states.async_set(BOOT, "on", {"device_class": "opening", "friendly_name": "Bagagliaio"})
    hass.states.async_set(DOOR, "on", {"device_class": "door", "friendly_name": "Front left door"})
    hass.states.async_set(STAMP, "2026-12-02T09:59:00+00:00", {"device_class": "timestamp"})
    security = vehicle.vehicle_state(entry.runtime_data)["security"]
    assert security["data_at"] == "2026-12-02T09:59:00+00:00"
    assert [o["kind"] for o in security["open_items"]] == ["trunk", "door"]
    assert security["open"] == ["Bagagliaio", "Front left door"]
    # without the car's own time stamp: the newest change of what is shown
    hass.states.async_set(STAMP, "unknown")
    assert vehicle.vehicle_state(entry.runtime_data)["security"]["data_at"] is not None


async def test_wake_up_at_most_every_ten_minutes(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch
) -> None:
    entry = await _car(hass, monkeypatch)
    pressed = async_mock_service(hass, "button", "press")
    tracker = entry.runtime_data
    await vehicle.async_command(tracker, "refresh", who="Muster")
    assert vehicle.vehicle_state(tracker)["security"]["refresh_at"]
    freezer.tick(timedelta(minutes=9))
    with pytest.raises(vehicle.CommandError) as refused:
        await vehicle.async_command(tracker, "refresh", who="Muster")
    assert (refused.value.code, refused.value.status, len(pressed)) == ("too_soon", 429, 1)
    freezer.tick(timedelta(minutes=2))
    await vehicle.async_command(tracker, "refresh", who="Muster")
    assert len(pressed) == 2


async def test_a_failed_wake_up_does_not_count(hass: HomeAssistant, monkeypatch) -> None:
    entry = await _car(hass, monkeypatch)
    with pytest.raises(vehicle.CommandError):
        await vehicle.async_command(entry.runtime_data, "refresh", who="Muster")  # no such service
    assert "refreshed_at" not in entry.runtime_data.data
