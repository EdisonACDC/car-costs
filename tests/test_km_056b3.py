"""0.5.6b3: what the climate took before leaving is not driving. Made-up numbers."""

from __future__ import annotations

from typing import Any

import pytest

from custom_components.car_costs import kmmeter

from .test_rc3 import _at

SIZES = kmmeter.Sizes(battery_kwh=20, tank_l=50, ev_per_100=20, petrol_per_100=None)
DAY = "2026-11-10"


def _read(meter: dict[str, Any], clock: str, km: float, soc: float) -> None:
    kmmeter.step(meter, kmmeter.Reading(_at(f"{DAY} {clock}"), km, soc, 60), SIZES)


def _climate(meter: dict[str, Any], clock: str, on: bool) -> None:
    kmmeter.saw_climate(meter, _at(f"{DAY} {clock}"), on)


def test_the_climate_before_a_short_trip_is_apart() -> None:
    meter: dict[str, Any] = {}
    _read(meter, "07:00", 5000, 80)
    _climate(meter, "07:30", True)
    _climate(meter, "07:54", False)  # 24 minutes: at most 2 kWh
    _read(meter, "07:55", 5000, 70)  # 2 kWh down, the car still
    _read(meter, "08:30", 5002, 65)  # the km come: 1 kWh more
    [trip] = kmmeter.trips(meter)
    assert (trip["clim_kwh"], trip["kwh"]) == (2, 1)
    total = kmmeter.totals(meter)
    assert total is not None
    assert total["kwh"] == pytest.approx(1) and total["pre_kwh"] == pytest.approx(2)
    assert total["climate_kwh"] == total["idle_kwh"] == pytest.approx(2)


def test_the_climate_never_takes_what_the_km_need() -> None:
    meter: dict[str, Any] = {}
    _read(meter, "07:00", 5000, 80)
    _climate(meter, "07:00", True)
    _read(meter, "07:55", 5000, 70)  # 2 kWh
    _read(meter, "08:00", 5010, 70)  # 10 km: at least 1.2 kWh of driving
    [trip] = kmmeter.trips(meter)
    assert (trip["clim_kwh"], trip["kwh"]) == (0.8, 1.2)


def test_without_the_climate_on_the_drop_is_driving() -> None:
    meter: dict[str, Any] = {}
    _read(meter, "07:00", 5000, 80)
    _read(meter, "07:55", 5000, 70)
    _read(meter, "08:30", 5002, 65)
    [trip] = kmmeter.trips(meter)
    assert (trip["clim_kwh"], trip["kwh"]) == (0, 3)


def test_one_reading_with_the_movement_sensor() -> None:
    meter: dict[str, Any] = {}
    _read(meter, "07:00", 5000, 80)
    _climate(meter, "07:40", True)
    kmmeter.saw_motion(meter, _at(f"{DAY} 08:00"), True)
    kmmeter.saw_motion(meter, _at(f"{DAY} 08:10"), False)
    _read(meter, "08:11", 5005, 65)  # 3 kWh: 20 minutes of climate before leaving
    [trip] = kmmeter.trips(meter)
    assert trip["clim_kwh"] == pytest.approx(1.67) and trip["kwh"] == pytest.approx(1.33)


def test_the_history_gives_the_times_of_the_climate() -> None:
    samples: list[tuple[Any, str, Any]] = []
    for clock, kind, value in [
        ("07:00", "odometer", 5000),
        ("07:00", "battery", 80),
        ("07:30", "climate", True),
        ("07:42", "climate", False),  # 12 minutes: at most 1 kWh
        ("07:55", "battery", 70),
        ("08:30", "odometer", 5002),
        ("08:30", "battery", 65),
    ]:
        samples.append((_at(f"{DAY} {clock}"), kind, value))
    [trip] = kmmeter.trips(kmmeter.replay(samples, SIZES))
    assert (trip["clim_kwh"], trip["kwh"]) == (1, 2)
