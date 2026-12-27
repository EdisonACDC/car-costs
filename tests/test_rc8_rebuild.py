"""0.5.0rc8: the measured km rebuilt from the recorder's history when the rules change.

A store written by 0.5.0rc5 has no version: it is rebuilt by the new rules from the history the
recorder kept (the sequence of test_rc3, 02/12 → 05/12, anonymous). The standby counts against
the day as a whole (STANDBY_KW_DAY); the button rebuilds the same way, whatever the store says."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant

from custom_components.car_costs import consumption, kmmeter

from .test_b4 import _car
from .test_rc3 import _at, _readings


def _rc5_store() -> dict[str, Any]:
    """What 0.5.0rc5 left: no version, the standby up to 36 kWh and 5 L of a tank that stayed."""
    return {
        "since": _at("2026-12-02 22:24").isoformat(),
        "since_day": "2026-12-02",
        "since_odometer": 153,
        "from_history": True,
        "days": {
            "2026-12-04": {
                "ev_km": 0.0,
                "petrol_km": 0.0,
                "kwh": 40.71,
                "l": 4.99,
                "idle_kwh": 36.44,
                "climate_kwh": 6.11,
            }
        },
    }


async def nowhere(_hass, _entity_id, _start, _end):
    return []


def _recorder(monkeypatch, tracker) -> None:
    """The recorder's samples of the test sequence: battery, km 3 s later, tank 6 s later."""
    found = tracker._meter_entities()
    series: dict[str, list[tuple[Any, Any]]] = {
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
    monkeypatch.setattr(consumption, "recorded_positions", nowhere)


async def test_a_store_of_the_old_rules_is_rebuilt_from_the_history(
    hass: HomeAssistant, monkeypatch
) -> None:
    tracker = await _car(hass, ev_consumption=22, battery_capacity=19.7, tank_capacity=45)
    tracker.data[kmmeter.KEY] = _rc5_store()
    _recorder(monkeypatch, tracker)

    assert await tracker.async_rebuild_meter() is True
    meter = tracker.data[kmmeter.KEY]
    assert meter["version"] == kmmeter.VERSION and meter["since_day"] == "2026-12-02"
    # the standby is capped per day: 1.5 kWh a day, four days (02/12 → 05/12)
    for values in meter["days"].values():
        assert values.get("standby_kwh", 0.0) <= kmmeter.STANDBY_KW_DAY + 1e-9
    total = kmmeter.totals(meter)
    assert total is not None
    # followed by km within two hours: driving, but for the warm-up of 03/12 (0.5.6b3, 3 %)
    assert total["idle_kwh"] == total["climate_kwh"] == total["pre_kwh"] == round(0.03 * 19.7, 3)
    assert total["l"] == 0  # the tank stayed at 64–65 %: no litres
    assert total["petrol_km"] == 0  # the km were driven on the battery
    assert round(total["ev_km"], 1) == 53  # the km of the sequence, all on the battery
    assert await tracker.async_rebuild_meter() is False  # current now, once


async def test_the_button_rebuilds_even_a_current_store(hass: HomeAssistant, monkeypatch) -> None:
    tracker = await _car(hass, ev_consumption=22, battery_capacity=19.7, tank_capacity=45)
    _recorder(monkeypatch, tracker)
    assert await tracker.async_rebuild_meter() is True
    assert await tracker.async_rebuild_meter() is False
    hass.config.components.add("recorder")
    done = await tracker.async_rebuild_from_history("test")
    assert done == {"rebuilt": True, "since": "2026-12-02"}


async def test_no_history_changes_nothing(hass: HomeAssistant, monkeypatch) -> None:
    tracker = await _car(hass, ev_consumption=22, battery_capacity=19.7, tank_capacity=45)
    tracker.data[kmmeter.KEY] = _rc5_store()
    assert "recorder" not in hass.config.components  # no recorder: nothing to read
    assert await tracker.async_rebuild_from_history("test") == {"rebuilt": False, "since": None}
    hass.config.components.add("recorder")  # the recorder is there, but it kept nothing

    async def nothing(_hass, _entity_id, _start, _end):
        return []

    async def no_states(_hass, _entity_id, _start, _end):
        return []

    monkeypatch.setattr(consumption, "recorded", nothing)
    monkeypatch.setattr(consumption, "recorded_states", no_states)
    monkeypatch.setattr(consumption, "recorded_positions", no_states)
    done = await tracker.async_rebuild_from_history("test")
    assert done == {"rebuilt": False, "since": None}
    assert tracker.data[kmmeter.KEY] == _rc5_store()  # the old store stays as it is


def test_the_standby_is_capped_per_day_and_the_rest_is_driving() -> None:
    meter: dict[str, Any] = {}
    for hours in (1.2, 1.2):  # two standing waits of one day, 1.2 kWh of standby each
        kmmeter._settle(
            meter,
            {"day": "2026-12-03", "clim": 0.0, "rest": hours},
        )
    today = meter["days"]["2026-12-03"]
    assert round(today["standby_kwh"], 2) == 1.5  # the day's cap
    assert round(today["idle_kwh"], 2) == 1.5
    assert round(today["kwh"], 2) == 0.9  # what was over the cap was driving
