"""0.4.0b4: nothing is assumed full, and how the car was paid."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.car_costs import consumption
from custom_components.car_costs.const import DEFAULTS, DOMAIN

from .fake_car import eid, make_car
from .test_car_costs import BASE, _setup

TANK = eid("sensor", "fuel_level")
SOC = eid("sensor", "battery_percentage")


def _fill(item_id: str, day: str, liters: float = 24.6, cost: float = 45.99, **more):
    return {
        "id": item_id, "kind": "refuel", "date": day, "created": f"{day}T{item_id}",
        "liters": liters, "total_cost": cost, "source": "manual", **more,
    }  # fmt: skip


def _set(hass: HomeAssistant, entity_id: str, value) -> None:
    hass.states.async_set(entity_id, str(value), {"unit_of_measurement": "%"})


async def _car(hass: HomeAssistant, board: str | None = "8.83", **options):
    """A case: the car linked at 153 km with 65 % in the tank; start at 21 km."""
    device = make_car(hass)
    if board:
        _add_board(hass, device, "overall_average_fuel_consumption", board)
    _set(hass, TANK, 65)
    _set(hass, SOC, 64)
    hass.states.async_set("sensor.odo", "153")
    entry = await _setup(
        hass,
        {
            **BASE, "start_date": "2026-11-28", "start_odometer": 21,
            "odometer_entity": "sensor.odo", "car_device": device,
            "ref_consumption": 6.5, "ref_fuel_price": 1.9, **options,
        },
    )  # fmt: skip
    return entry.runtime_data


def _add_board(hass: HomeAssistant, device: str, key: str, value: str) -> str:
    from homeassistant.helpers import entity_registry as er

    registry = er.async_get(hass)
    source = registry.async_get(TANK).config_entry_id
    entity = registry.async_get_or_create(
        "sensor", "myskoda", key, device_id=device, translation_key=key,
        config_entry=hass.config_entries.async_get_entry(source),
        suggested_object_id=f"car_{key}", unit_of_measurement="L/100km",
    )  # fmt: skip
    hass.states.async_set(entity.entity_id, value, {"unit_of_measurement": "L/100km"})
    return entity.entity_id


async def test_no_full_tank_is_assumed(hass: HomeAssistant) -> None:
    tracker = await _car(hass)
    tracker.data["log"] = [_fill("01", "2026-12-01")]  # before the car was linked, level unknown
    s = tracker.summary()
    anchor = tracker.data["anchors"]["fuel"]
    assert (anchor["level"], anchor["odometer"]) == (65, 153)
    assert (s.fuel_basis, s.fuel_before_basis, s.fuel_before_km) == ("level", "board", 132)
    assert s.fuel_used_l == round(8.83 * 132 / 100, 2)  # 11.7 L, nothing since: the same level
    assert s.avg_fuel_consumption == 8.83
    # 0.5.6b3: the tank holds more than was bought, so nothing paid has been burnt yet
    assert (s.fuel_used_cost, s.tank_delivered_l) == (0, round(8.83 * 1.32 + 29.25 - 24.6, 2))
    assert (s.energy_cost, s.tank_liters) == (45.99, 29.2)

    # from there on it is measured, whatever is put in
    hass.states.async_set("sensor.odo", "353")
    _set(hass, TANK, 30)
    await hass.async_block_till_done()
    s = tracker.summary()
    assert s.fuel_used_l == round(8.83 * 1.32 + 0.35 * 45, 2)
    tracker.data["anchors"]["fuel"]["date"] = "2026-12-01"
    tracker.data["log"].append(_fill("02", "2026-12-02", 10, 19))
    assert tracker.summary().fuel_used_l == round(8.83 * 1.32 + 0.35 * 45 + 10, 2)


async def test_a_fill_of_today_counts_once_the_car_reports_it(hass: HomeAssistant) -> None:
    tracker = await _car(hass)
    today = dt_util.now().date().isoformat()
    tracker.data["anchors"]["fuel"]["date"] = "2026-11-30"
    before = tracker.summary().fuel_used_l
    await hass.services.async_call(
        DOMAIN, "add_refuel", {"liters": 20, "total_cost": 37}, blocking=True
    )
    assert tracker.summary().fuel_used_l == before  # the sensor still shows the old level
    _set(hass, TANK, 100)
    await hass.async_block_till_done()
    assert tracker.data["rises"]["fuel"] == [today]
    used = tracker.summary().fuel_used_l
    assert used == round(before + 20 - 0.35 * 45, 2)


async def test_without_the_board_computer(hass: HomeAssistant) -> None:
    tracker = await _car(hass, board=None)
    tracker.data["log"] = [_fill("01", "2026-12-01")]
    s = tracker.summary()
    assert (s.fuel_before_basis, s.fuel_used_l) == ("assumed", 24.6)
    # as soon as enough is measured, its average is used for the km before
    hass.states.async_set("sensor.odo", "253")
    _set(hass, TANK, 45)
    await hass.async_block_till_done()
    s = tracker.summary()
    assert (s.fuel_before_basis, s.fuel_used_l) == ("average", round(9 + 9 * 1.32, 2))


async def test_the_trips_average_stands_in(hass: HomeAssistant) -> None:
    device = make_car(hass)
    trip = _add_board(hass, device, "last_trip_average_fuel_consumption", "8")
    _set(hass, TANK, 65)
    entry = await _setup(hass, {**BASE, "car_device": device})
    hass.states.async_set(trip, "10")
    await hass.async_block_till_done()
    assert entry.runtime_data.board_fuel() == 9


async def test_a_level_written_by_hand_starts_earlier(hass: HomeAssistant) -> None:
    tracker = await _car(hass)
    tracker.data["log"] = [_fill("01", "2026-11-29", level_after=80, odometer=33)]
    s = tracker.summary()
    assert (s.fuel_since, s.fuel_before_km, s.fuel_before_basis) == ("2026-11-29", 12, "board")
    assert s.fuel_used_l == round(8.83 * 0.12 + 0.15 * 45, 2)


async def test_without_a_sensor_two_written_levels_measure(hass: HomeAssistant) -> None:
    hass.states.async_set("sensor.odo", "700")
    entry = await _setup(
        hass,
        {
            **BASE,
            "start_date": "2026-11-28",
            "start_odometer": 100,
            "odometer_entity": "sensor.odo",
        },
    )
    tracker = entry.runtime_data
    tracker.data["log"] = [_fill("01", "2026-11-29", odometer=100)]
    assert (tracker.summary().fuel_basis, tracker.summary().fuel_used_l) == ("spent", 24.6)
    tracker.data["log"] = [
        _fill("01", "2026-11-29", odometer=100, level_after=100),
        _fill("02", "2026-12-01", 30, 60, odometer=600, level_after=100),
    ]
    s = tracker.summary()
    assert (s.fuel_basis, s.fuel_used_l) == ("full", 36.0)  # 30 L over 500 km, for 600


async def test_the_battery_starts_at_its_first_reading_too(hass: HomeAssistant) -> None:
    tracker = await _car(hass)
    tracker.data["log"] = [
        {"id": "c1", "kind": "charge", "date": "2026-11-30", "created": "x", "kwh": 16.75,
         "total_cost": 8.21, "location": "public", "source": "manual"},
    ]  # fmt: skip
    s = tracker.summary()
    # 0.5.6b3: charged before and not in the battery at the first reading: used
    assert (s.electricity_basis, s.electricity_before_basis) == ("level", "assumed")
    assert s.electricity_used_kwh == round(16.75 * 0.9 - 0.64 * 19.7, 2)
    assert s.battery_kwh == 12.6
    hass.states.async_set("sensor.odo", "193")
    _set(hass, SOC, 24)
    await hass.async_block_till_done()
    s = tracker.summary()
    # all that was charged, less what is still in the battery (with the losses)
    assert s.electricity_used_kwh == round(16.75 * 0.9 - 0.24 * 19.7, 2)


def test_the_kodiaq_iv_is_the_default() -> None:
    assert (DEFAULTS["tank_capacity"], DEFAULTS["battery_capacity"]) == (45, 19.7)


async def test_an_earlier_reading_from_the_recorder(hass: HomeAssistant, monkeypatch) -> None:
    """MySkoda linked on 02/12 at 22:24: 65 % at 153 km, found after the update."""
    tracker = await _car(hass)
    hass.states.async_set("sensor.odo", "300")
    when = dt_util.parse_datetime("2026-12-02T22:24:00+01:00")

    async def recorded(_hass, entity_id, _start, _end):
        if entity_id == TANK:
            return [(when, 65.0), (when.replace(hour=23), 90.0)]
        if entity_id == "sensor.odo":
            return [(when.replace(hour=22, minute=20), 153.0), (when.replace(hour=23), 160.0)]
        return []

    monkeypatch.setattr(consumption, "recorded", recorded)
    await tracker.async_read_history()
    anchor = tracker.data["anchors"]["fuel"]
    assert (anchor["level"], anchor["odometer"], anchor["date"]) == (65, 153, "2026-12-02")
    assert tracker.data["rises"]["fuel"] == ["2026-12-02"]
