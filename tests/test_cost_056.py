"""0.5.6b3: the real cost is what was spent less what is left of it in the car. Made-up numbers."""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant

from custom_components.car_costs import consumption
from custom_components.car_costs.const import KIND_CHARGE, KIND_REFUEL

from .test_b4 import _car

KNOWN = {
    "start": "2026-11-01",
    "today": "2026-11-20",
    "km": 300,
    "start_odometer": 1000,
    "odometer": 1300,
}


def _entry(kind: str, amount: float, cost: float, day: str = "2026-11-02") -> dict:
    key = "liters" if kind == KIND_REFUEL else "kwh"
    return {"kind": kind, key: amount, "total_cost": cost, "date": day}


def _source(capacity: float, anchor: float, level: float, **more) -> consumption.Source:
    first = {"date": "2026-11-05", "level": anchor, "odometer": 1000}
    return consumption.Source(capacity=capacity, level=level, anchor=first, **more)


def test_the_fuel_the_car_came_with_is_not_paid() -> None:
    # 10 L in it at delivery, 40 L bought for 80 EUR, 30 L in it now
    found = consumption.energy(
        [_entry(KIND_REFUEL, 40, 80, "2026-11-08")], KIND_REFUEL, _source(50, 20, 60), **KNOWN
    )
    assert (found.stored, found.stored_value, found.used_cost) == (30, 60, 20)
    assert found.delivered == 10


def test_a_tank_never_filled_costs_nothing() -> None:
    found = consumption.energy([], KIND_REFUEL, _source(50, 60, 40, price=2.0), **KNOWN)
    assert (found.stored_value, found.used_cost, found.delivered) == (0, 0, 30)


def test_what_was_charged_before_the_first_reading_is_used() -> None:
    # 30 kWh from the socket before; at the first reading 9 kWh in the battery = 10 of the socket
    source = _source(20, 45, 45, efficiency=0.9)
    found = consumption.energy([_entry(KIND_CHARGE, 30, 9)], KIND_CHARGE, source, **KNOWN)
    assert found.used == pytest.approx(20) and found.used_cost == pytest.approx(6)
    assert found.stored_value == pytest.approx(3) and found.delivered == 0


async def test_the_account_adds_up_to_the_cent(hass: HomeAssistant) -> None:
    tracker = await _car(hass, ev_consumption=22, battery_capacity=19.7, tank_capacity=45)
    tracker.data["log"] = [
        {**_entry(KIND_REFUEL, 31.37, 57.77), "id": "a", "location": "public"},
        {**_entry(KIND_CHARGE, 17.33, 5.55), "id": "b", "location": "public"},
    ]
    s = tracker.summary()
    assert s.tank_value and s.battery_value
    assert s.real_cost == round(s.energy_cost - s.tank_value - s.battery_value, 2)
