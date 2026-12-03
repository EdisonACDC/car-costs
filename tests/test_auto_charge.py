"""Charges recognised from the car, merging them with receipts, and resetting home charging."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

from custom_components.car_costs.const import DOMAIN
from custom_components.car_costs.devices import HUB_KEY

from .fake_car import eid, make_car
from .test_car_costs import BASE, TODAY, _setup
from .test_phones import _send

NO_METER = {k: v for k, v in BASE.items() if k != "home_energy_entity"}


def _set(hass: HomeAssistant, domain: str, key: str, state: str, **attrs) -> None:
    hass.states.async_set(eid(domain, key), state, attrs)


async def _charge(hass: HomeAssistant, start: int, end: int, where: str = "home") -> None:
    _set(hass, "device_tracker", "location", where, latitude=48.9, longitude=9.3)
    _set(hass, "sensor", "battery_percentage", str(start))
    _set(hass, "sensor", "charging_state", "charging")
    await hass.async_block_till_done()
    _set(hass, "sensor", "battery_percentage", str(end))
    _set(hass, "sensor", "charging_state", "conserving")
    await hass.async_block_till_done()


async def _settle(hass: HomeAssistant, minutes: int = 3) -> None:
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=minutes))
    await hass.async_block_till_done()


async def _car(hass: HomeAssistant, data=NO_METER, **extra):
    device = make_car(hass)
    # no losses, so the numbers below are the battery's own; the losses have their own checks
    return await _setup(hass, {**data, "car_device": device, "charge_efficiency": 100, **extra})


async def test_home_charge_without_meter(hass: HomeAssistant) -> None:
    entry = await _car(hass, battery_capacity=20)
    sent = async_mock_service(hass, "notify", "mobile_app_anna")
    hass.data[HUB_KEY].notify = ["mobile_app_anna"]
    await _charge(hass, 20, 80)
    log = entry.runtime_data.data["log"]
    assert not log  # waits: a short pause is the same charge
    await _settle(hass)
    assert len(log) == 1
    item = log[0]
    assert (item["kwh"], item["location"], item["source"]) == (12.0, "home", "auto")
    assert item["total_cost"] == 3.6 and "confirm" not in item
    assert "12.0 kWh" in sent[0].data["message"]
    assert sent[0].data["data"]["actions"][0]["uri"] == f"/costi-auto?receipt={item['id']}"


async def test_public_charge_confirm_pause_and_ok(hass: HomeAssistant) -> None:
    entry = await _car(hass, battery_capacity=20, away_price=0.6)
    await _charge(hass, 30, 40, "not_home")
    _set(hass, "sensor", "charging_state", "charging")  # it goes on before it has settled
    await hass.async_block_till_done()
    await _settle(hass)
    log = entry.runtime_data.data["log"]
    assert not log
    _set(hass, "sensor", "charging_state", "unavailable")  # nothing known: nothing happens
    await hass.async_block_till_done()
    _set(hass, "sensor", "battery_percentage", "80")
    _set(hass, "sensor", "charging_state", "ready_for_charging")
    await hass.async_block_till_done()
    await _settle(hass)
    item = log[0]
    # no price is known there: none is made up, not even the usual one away from home
    assert (item["kwh"], item["total_cost"], item["unpriced"], item["confirm"]) == (
        10.0,
        0.0,
        True,
        True,
    )
    assert item["latitude"] == 48.9 and "priced" not in item
    hass.bus.async_fire(
        "mobile_app_notification_action", {"action": f"CAR_COSTS_CHARGE_OK_{item['id']}"}
    )
    await hass.async_block_till_done()
    assert item["confirm"]  # "fine" is not enough without an amount
    entry.runtime_data.update(item["id"], {"total_cost": 6})
    assert "confirm" not in item and "unpriced" not in item and item["priced"]


async def test_meter_counts_the_home_charge(hass: HomeAssistant) -> None:
    entry = await _car(hass, BASE)
    await _charge(hass, 20, 80)
    await _settle(hass)
    assert not entry.runtime_data.data["log"]


async def test_tiny_change_is_no_charge(hass: HomeAssistant) -> None:
    entry = await _car(hass)
    await _charge(hass, 50, 51)
    await _settle(hass)
    assert not entry.runtime_data.data["log"]


async def test_receipt_merges_with_the_recognised_charge(hass: HomeAssistant) -> None:
    entry = await _car(hass, battery_capacity=20)
    await _charge(hass, 20, 80, "not_home")
    await _settle(hass)

    async def add(**data):
        await hass.services.async_call(DOMAIN, "add_charge", data, blocking=True)

    await add(kwh=12.9, total_cost=7.5, station="EnBW")  # within 10 %
    log = entry.runtime_data.data["log"]
    assert len(log) == 1
    assert (log[0]["kwh"], log[0]["total_cost"], log[0]["station"]) == (12.9, 7.5, "EnBW")
    assert log[0]["source"] == "manual" and log[0]["priced"] and "confirm" not in log[0]
    await add(kwh=12.9, total_cost=7.5)  # a second one is a second charge
    await add(kwh=30, total_cost=15)
    assert len(log) == 3


async def test_entered_by_hand_first(hass: HomeAssistant) -> None:
    entry = await _car(hass, battery_capacity=20)
    _set(hass, "device_tracker", "location", "not_home")
    _set(hass, "sensor", "battery_percentage", "20")
    _set(hass, "sensor", "charging_state", "charging")
    await hass.async_block_till_done()
    await hass.services.async_call(
        DOMAIN, "add_charge", {"kwh": 12, "total_cost": 6}, blocking=True
    )
    _set(hass, "sensor", "battery_percentage", "80")
    _set(hass, "sensor", "charging_state", "connect_cable")
    await hass.async_block_till_done()
    await _settle(hass)
    assert len(entry.runtime_data.data["log"]) == 1


async def test_session_survives_a_reload(hass: HomeAssistant) -> None:
    entry = await _car(hass, battery_capacity=20)
    _set(hass, "device_tracker", "location", "home")
    _set(hass, "sensor", "battery_percentage", "20")
    _set(hass, "sensor", "charging_state", "charging")
    await hass.async_block_till_done()
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    _set(hass, "sensor", "battery_percentage", "70")
    _set(hass, "sensor", "charging_state", "connect_cable")
    await hass.async_block_till_done()
    await _settle(hass)
    assert entry.runtime_data.data["log"][0]["kwh"] == 10.0


async def test_reset_home_charging(hass: HomeAssistant, hass_ws_client) -> None:
    entry = await _setup(hass)
    tracker = entry.runtime_data
    hass.states.async_set("sensor.presa_auto_energy", "110")
    await hass.async_block_till_done()
    old = (TODAY - timedelta(days=10)).isoformat()
    tracker.data["home_daily"][old] = {"kwh": 5.0, "cost": 1.5}
    tracker.data["home_kwh"] += 5
    tracker.data["home_cost"] += 1.5
    tracker.snapshot()
    before = dict(tracker.data["history"][-1])
    assert before["home_cost"] == 4.5

    ws = await hass_ws_client(hass)
    message = {"type": "car_costs/reset_home", "config_entry_id": entry.entry_id}
    today = dt_util.now().date()  # the day as Home Assistant counts it
    await _send(ws, {**message, "from_date": today.isoformat()})
    assert (await ws.receive_json())["result"] == {"kwh": 10.0, "cost": 3.0}
    after = tracker.data["history"][-1]
    assert (tracker.data["home_kwh"], tracker.data["home_cost"]) == (5.0, 1.5)
    assert after["energy_cost"] == round(before["energy_cost"] - 3.0, 2)
    assert after["total_savings"] == round(before["total_savings"] + 3.0, 2)
    assert list(tracker.data["home_daily"]) == [old]

    await _send(ws, message)
    assert (await ws.receive_json())["result"] == {"kwh": 5.0, "cost": 1.5}
    assert tracker.data["home_kwh"] == 0 and not tracker.data["home_daily"]
    assert tracker.data["activity"][-1]["what"] == "reset_home"
    # the meter goes on from where it is
    hass.states.async_set("sensor.presa_auto_energy", "112")
    await hass.async_block_till_done()
    assert tracker.data["home_kwh"] == 2.0


async def test_reset_home_needs_an_admin(
    hass: HomeAssistant, hass_ws_client, hass_read_only_access_token
) -> None:
    entry = await _setup(hass)
    ws = await hass_ws_client(hass, hass_read_only_access_token)
    await _send(ws, {"type": "car_costs/reset_home", "config_entry_id": entry.entry_id})
    assert (await ws.receive_json())["error"]["code"] == "unauthorized"


async def test_another_meter_is_a_new_start(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    hass.states.async_set("sensor.washing_machine", "500")
    hass.config_entries.async_update_entry(
        entry, options={"home_energy_entity": "sensor.washing_machine"}
    )
    await hass.async_block_till_done()
    assert entry.runtime_data.data["home_kwh"] == 0
