"""0.5.0rc9: the tank's 65 → 64 % with nothing bought is the sensor's noise, not litres.

The case of the car (anonymous): 132 km before the readings, estimated with the board's average
(3,13 L/100 km → 4,54 L); after the readings the tank went 65 → 64 %. rc8 counted 0,45 L more."""

from __future__ import annotations

from custom_components.car_costs import consumption, kmmeter
from custom_components.car_costs.const import KIND_REFUEL


def _petrol(level: float, noise: float) -> consumption.Energy:
    source = consumption.Source(
        capacity=45,
        level=level,
        anchor={"date": "2026-12-02", "level": 65, "odometer": 153},
        board=3.13,
        hybrid=True,
        price=1.9,
        noise=noise,
    )
    return consumption.energy(
        [],
        KIND_REFUEL,
        source,
        start="2026-11-28",
        today="2026-12-06",
        km=300,
        start_odometer=21,
        odometer=310,
    )


def test_one_percent_less_is_no_litre() -> None:
    found = _petrol(64, kmmeter.FUEL_STEP)
    assert round(found.before, 2) == round(3.13 * 132 / 100, 2)  # 4,13 L for the km before
    assert found.used == found.before  # 0 L measured after
    assert found.basis == consumption.BASIS_LEVEL and found.since == "2026-12-02"
    # rc8 had no noise rule: 0,45 L more
    assert round(_petrol(64, 0.0).used - found.used, 2) == 0.45


def test_a_real_drop_counts() -> None:
    found = _petrol(60, kmmeter.FUEL_STEP)  # 5 % = 2,25 L
    assert round(found.used - found.before, 2) == 2.25
