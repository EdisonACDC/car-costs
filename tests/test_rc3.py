"""0.5.0rc3: electric and petrol km MEASURED from the car's readings, the estimate for the km
before the first reading made once, "Climate and stops", charges below 1 kWh to be checked.

The readings follow a real plug-in hybrid (19.7 kWh, 45 L) from 02/12 22:24 (153 km) to 05/12
(206 km): the tank stays at 64–65 %, the battery goes down once a day and is charged in the
evening. The times of the readings in between are made up."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.car_costs import consumption, kmmeter
from custom_components.car_costs.__init__ import overview

from .fake_car import eid
from .test_b4 import SOC, TANK, _add_board, _car, _set

SIZES = kmmeter.Sizes(battery_kwh=19.7, tank_l=45, ev_per_100=22, petrol_per_100=None)
CLIMATE = eid("climate", "air_conditioning")

# (when, km, battery %, tank %, climate on)
HISTORY = [
    ("2026-12-02 22:24", 153, 64, 64, False),  # the first reading
    ("2026-12-03 07:30", 153, 61, 65, True),  # warmed up from the app, standing
    ("2026-12-03 08:05", 162, 47, 64, False),
    ("2026-12-03 12:10", 162, 47, 65, False),  # the tank says 65 again: rounding
    ("2026-12-03 17:40", 171, 18, 64, False),
    ("2026-12-03 19:30", 171, 80, 64, False),  # charged 13.56 kWh
    ("2026-12-04 07:20", 171, 77, 64, True),
    ("2026-12-04 08:00", 180, 60, 65, False),
    ("2026-12-04 13:00", 189, 38, 64, False),
    ("2026-12-04 18:10", 189, 36, 64, False),  # standing, climate off
    ("2026-12-04 18:30", 193, 14, 64, False),
    ("2026-12-04 21:00", 193, 85, 64, False),  # charged 16.83 kWh
    ("2026-12-05 08:00", 201, 62, 65, False),
    ("2026-12-05 12:00", 203, 62, 65, False),  # a short trip: nothing went down yet
    ("2026-12-05 16:00", 206, 31, 64, False),
]


def _at(text: str) -> datetime:
    return dt_util.as_local(
        datetime.fromisoformat(text).replace(tzinfo=dt_util.get_default_time_zone())
    )


def _readings() -> list[kmmeter.Reading]:
    return [kmmeter.Reading(_at(w), km, soc, tank, clim) for w, km, soc, tank, clim in HISTORY]


def _measured(readings: list[kmmeter.Reading]) -> dict[str, Any]:
    meter: dict[str, Any] = {}
    for r in readings:
        kmmeter.step(meter, r, SIZES)
    return meter


def test_the_real_days_are_all_electric() -> None:
    meter = _measured(_readings())
    t = kmmeter.totals(meter)
    assert t is not None
    assert round(t["ev_km"], 1) == 53 and t["petrol_km"] == 0 and t["l"] == 0
    assert meter["since_day"] == "2026-12-02" and meter["since_odometer"] == 153
    days = meter["days"]
    assert round(days["2026-12-03"]["ev_km"]) == 18
    assert round(days["2026-12-04"]["ev_km"]) == 22
    assert round(days["2026-12-05"]["ev_km"]) == 13  # the short trip waited, then counted
    assert meter["pending"] == []


def test_the_battery_down_standing_is_climate_and_stops() -> None:
    t = kmmeter.totals(_measured(_readings()))
    assert t is not None
    assert round(t["idle_kwh"], 3) == round(0.08 * 19.7, 3)  # 3 % + 3 % + 2 %
    assert round(t["climate_kwh"], 3) == round(0.06 * 19.7, 3)  # with the climate on
    # never in the km: the electric km took only what went down while driving
    driving = (14 + 29) + (17 + 22 + 22) + (23 + 31)  # % gone down while the km went up
    assert round(t["kwh"], 2) == round(driving / 100 * 19.7, 2)


def test_the_tank_counts_once_it_went_down_more_than_one_per_cent() -> None:
    readings = [
        kmmeter.Reading(_at("2026-12-06 08:00"), 300, 30, 65),
        kmmeter.Reading(_at("2026-12-06 09:00"), 320, 30, 64),  # 1 %: not yet
        kmmeter.Reading(_at("2026-12-06 10:00"), 340, 30, 63),  # 2 % in all: petrol
        kmmeter.Reading(_at("2026-12-06 11:00"), 350, 26, 63),  # battery only: electric
        kmmeter.Reading(_at("2026-12-06 12:00"), 370, 20, 60),  # both: by the energy
        kmmeter.Reading(_at("2026-12-06 13:00"), 370, 20, 95),  # a fill
        kmmeter.Reading(_at("2026-12-06 14:00"), 380, 20, 92),
    ]
    meter = _measured(readings)
    day = meter["days"]["2026-12-06"]
    electric = 0.06 * 19.7 / 22
    both = electric / (electric + 0.03 * 45 / kmmeter.PETROL_PER_100)
    assert round(day["petrol_km"], 3) == round(40 + 20 * (1 - both) + 10, 3)
    assert round(day["ev_km"], 3) == round(10 + 20 * both, 3)
    assert round(day["l"], 2) == round((0.02 + 0.03 + 0.03) * 45, 2)


def test_rebuilt_from_the_history_as_it_came() -> None:
    """Each sensor its own event, seconds apart: one reading each time."""
    samples = []
    for r in _readings():
        samples += [
            (r.at, "battery", r.battery),
            (r.at + timedelta(seconds=4), "odometer", r.odometer),
            (r.at + timedelta(seconds=9), "fuel", r.fuel),
        ]
        if r.climate:
            samples.append((r.at - timedelta(minutes=20), "climate", True))
    meter = kmmeter.replay(samples, SIZES)
    assert meter["days"] == _measured(_readings())["days"]


async def test_the_summary_uses_the_measured_km(hass: HomeAssistant) -> None:
    tracker = await _car(hass, ev_consumption=22, battery_capacity=19.7, tank_capacity=45)
    tracker.data["log"] = [
        {"id": "c1", "kind": "charge", "date": "2026-12-02", "created": "2026-12-02T15:00:00+00:00",
         "kwh": 16.75, "total_cost": 8.21, "location": "public", "source": "manual"},
        {"id": "c2", "kind": "charge", "date": "2026-12-03", "created": "2026-12-03T19:00:00+00:00",
         "kwh": 13.56, "total_cost": 6.64, "location": "public", "source": "manual"},
        {"id": "c3", "kind": "charge", "date": "2026-12-04", "created": "2026-12-04T20:00:00+00:00",
         "kwh": 16.83, "total_cost": 8.25, "location": "public", "source": "manual"},
    ]  # fmt: skip
    for r in _readings():
        tracker.meter_step(r)
    hass.states.async_set("sensor.odo", "206")
    _set(hass, SOC, 31)
    _set(hass, TANK, 64)
    await hass.async_block_till_done()
    s = tracker.summary(today=_at("2026-12-05 18:00").date())
    assert s.ev_share_measured is True
    assert s.km_measured_since and s.km_measured_since.startswith("2026-12-02T22:24")
    assert (s.ev_km_measured, s.petrol_km_measured) == (53, 0)
    # before the first reading: 145 km, of which the 16.75 kWh charged before drove ~76
    assert (s.before_km, s.before_ev_km, s.before_petrol_km) == (145, 76.1, 68.9)
    assert s.ev_km == round(76.1 + 53, 1) and s.petrol_km == 68.9
    assert s.month_ev_km == 53 and s.month_petrol_km == 0
    assert s.idle_kwh == round(0.08 * 19.7, 2) and s.climate_kwh == round(0.06 * 19.7, 2)
    assert s.idle_week_cost == round(0.08 * 19.7 * tracker.electricity_price, 2)


async def test_the_estimate_before_the_first_reading_stays(hass: HomeAssistant) -> None:
    """0.5.0b6 point 8 did not hold: the board's average of today moved it every day."""
    tracker = await _car(hass, board="8.8")
    first = tracker.summary()
    assert (first.fuel_before_basis, first.fuel_before_km) == ("board", 145)
    assert first.fuel_before_l == round(145 * 8.8 / 100, 2)
    for value in ("6.1", "3.21"):  # the next days the board's average goes down
        _add_board(hass, tracker.opt("car_device"), "overall_average_fuel_consumption", value)
        await hass.async_block_till_done()
        assert tracker.summary().fuel_before_l == first.fuel_before_l
    assert tracker.data["anchors"]["fuel"]["before"] == {"board": 8.8}


async def test_the_meter_waits_for_the_readings_to_settle(hass: HomeAssistant, freezer) -> None:
    tracker = await _car(hass, ev_consumption=22, battery_capacity=19.7)
    tracker.meter_step()  # the first reading: 153 km, 64 %
    _set(hass, SOC, 50)
    await hass.async_block_till_done()
    hass.states.async_set("sensor.odo", "163")
    await hass.async_block_till_done()
    assert tracker.data["km_meter"]["days"] == {}  # not yet: the readings come one by one
    freezer.tick(timedelta(seconds=kmmeter.SETTLE + 1))
    from pytest_homeassistant_custom_component.common import async_fire_time_changed  # noqa: PLC0415

    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    t = kmmeter.totals(tracker.data["km_meter"])
    assert t is not None and t["ev_km"] == 10 and t["petrol_km"] == 0


async def test_climate_on_marks_what_the_battery_loses_next(hass: HomeAssistant) -> None:
    tracker = await _car(hass, ev_consumption=22, battery_capacity=19.7)
    tracker.meter_step()
    hass.states.async_set(CLIMATE, "heat_cool")
    await hass.async_block_till_done()
    hass.states.async_set(CLIMATE, "off")
    _set(hass, SOC, 61)
    await hass.async_block_till_done()
    tracker.meter_step()
    t = kmmeter.totals(tracker.data["km_meter"])
    assert t is not None and t["climate_kwh"] == t["idle_kwh"] == pytest.approx(0.03 * 19.7)


async def test_rebuilt_from_the_recorder(hass: HomeAssistant, monkeypatch) -> None:
    tracker = await _car(hass, ev_consumption=22, battery_capacity=19.7, tank_capacity=45)
    found = tracker._meter_entities()
    series: dict[str, list[tuple[datetime, float]]] = {
        found["odometer"]: [],
        found["battery"]: [],
        found["fuel"]: [],
    }
    for r in _readings():
        series[found["battery"]].append((r.at, r.battery))
        series[found["odometer"]].append((r.at + timedelta(seconds=3), r.odometer))
        series[found["fuel"]].append((r.at + timedelta(seconds=6), r.fuel))

    async def recorded(_hass, entity_id, _start, _end):
        return series.get(entity_id, [])

    async def recorded_states(_hass, _entity_id, _start, _end):
        return [(_at("2026-12-03 07:10"), "heat_cool"), (_at("2026-12-03 07:25"), "off")]

    monkeypatch.setattr(consumption, "recorded", recorded)
    monkeypatch.setattr(consumption, "recorded_states", recorded_states)
    tracker.meter_step()  # a meter started today, after the update
    assert await tracker.async_rebuild_meter() is True
    meter = tracker.data["km_meter"]
    assert meter["since_day"] == "2026-12-02" and meter["from_history"] is True
    assert round(kmmeter.totals(meter)["ev_km"], 1) == 53
    assert await tracker.async_rebuild_meter() is False  # once


async def test_charges_below_one_kwh_are_to_be_checked(hass: HomeAssistant) -> None:
    tracker = await _car(hass)
    for kwh in (0.44, 0.03, 16.75):
        tracker.add_charge(kwh, round(kwh * 0.49, 2), day="2026-12-05", separate=True)
    entries = overview(tracker)["entries"]
    flagged = sorted(e["kwh"] for e in entries if e.get("check") == "small")
    assert flagged == [0.03, 0.44]
