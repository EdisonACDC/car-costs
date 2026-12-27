"""0.5.6b4: every fill keeps its litres, and an account that cannot be right is said.
Made-up numbers."""

from __future__ import annotations

import random
from datetime import datetime, timedelta
from typing import Any

import pytest
from homeassistant.core import HomeAssistant

from custom_components.car_costs import consumption, kmmeter, ledger
from custom_components.car_costs.const import KIND_REFUEL

from .test_car_costs import BASE, _setup
from .test_rc3 import _at

TANK = 45.0


def _refuel(day: str, liters: float, level: float | None = 100) -> dict[str, Any]:
    entry = {"kind": KIND_REFUEL, "date": day, "liters": liters, "total_cost": liters * 2}
    return entry if level is None else {**entry, "level_after": level}


def _meter(rows: list[tuple[str, float, float]]) -> dict[str, Any]:
    meter: dict[str, Any] = {}
    sizes = kmmeter.Sizes(battery_kwh=20, tank_l=TANK, ev_per_100=20, petrol_per_100=None)
    for when, km, tank in rows:
        kmmeter.step(meter, kmmeter.Reading(_at(when), km, 0, tank), sizes)
    return meter


def _book(log, meter, level=100.0, **more: Any) -> ledger.Book:
    stored = None if level is None else level / 100 * TANK
    return ledger.build(
        log,
        meter,
        consumption.Energy(used=0, used_cost=0, stored=stored, delivered=0),
        consumption.Energy(used=0, used_cost=0),
        efficiency=0.9,
        home_daily={},
        home=(0.0, 0.0),
        today="2027-01-01",
        rises={},
        tank=TANK,
        **more,
    )


def _litres(book: ledger.Book, first: str, last: str) -> float:
    return sum(t.get("l", 0) for t in book.meter["trips"] if first <= t["end"][:10] <= last)


def test_fills_on_two_days_in_a_row_keep_their_litres() -> None:
    meter = _meter(
        [
            ("2026-11-10 07:00", 1000, 30),
            ("2026-11-10 08:00", 1000, 100),  # 30 L
            ("2026-11-10 20:00", 1650, 8),
            ("2026-11-11 08:00", 1650, 100),  # 42 L
            ("2026-11-14 20:00", 1900, 67),
            ("2026-11-18 08:00", 1900, 100),  # 15 L
        ]
    )
    log = [_refuel("2026-11-10", 30), _refuel("2026-11-11", 42), _refuel("2026-11-18", 15)]
    book = _book(log, meter)
    assert _litres(book, "2026-11-10", "2026-11-10") == pytest.approx(42)
    assert _litres(book, "2026-11-12", "2026-11-18") == pytest.approx(15)
    assert book.fuel.stored == pytest.approx(TANK) and not book.check


def test_two_fills_on_one_day_with_a_drive_between() -> None:
    meter = _meter(
        [
            ("2026-11-10 07:00", 1000, 30),
            ("2026-11-10 07:30", 1000, 100),
            ("2026-11-10 12:00", 1500, 20),
            ("2026-11-10 13:00", 1500, 100),
        ]
    )
    book = _book([_refuel("2026-11-10", 31), _refuel("2026-11-10", 36)], meter)
    assert _litres(book, "2026-11-10", "2026-11-10") == pytest.approx(36)


def test_a_receipt_dated_the_day_after() -> None:
    meter = _meter(
        [
            ("2026-11-10 07:00", 1000, 30),
            ("2026-11-10 08:00", 1000, 100),
            ("2026-11-10 18:00", 1400, 30),
            ("2026-11-15 08:00", 1400, 100),
        ]
    )
    book = _book([_refuel("2026-11-11", 31), _refuel("2026-11-15", 33)], meter)
    assert _litres(book, "2026-11-10", "2026-11-10") == pytest.approx(33)


def test_a_fill_with_no_drive_before_it_stays_in_the_account() -> None:
    meter = _meter([("2026-11-10 07:00", 1000, 100), ("2026-11-20 07:00", 1100, 80)])
    log = [_refuel("2026-11-01", 20), _refuel("2026-11-02", 25)]
    book = _book(log, meter, level=80)
    fuel = book.fuel
    assert fuel.unassigned == pytest.approx(25)
    assert 45 + fuel.initial == pytest.approx(fuel.used + fuel.stored)


def test_after_the_last_full_tank_what_is_left_is_what_was_not_used() -> None:
    meter: dict[str, Any] = {}
    sizes = kmmeter.Sizes(battery_kwh=20, tank_l=TANK, ev_per_100=20, petrol_per_100=None)
    rows = [("2026-11-10 07:00", 1000, 30, 0), ("2026-11-10 08:00", 1000, 100, 0),
            ("2026-11-12 08:00", 1600, 16, 600)]  # fmt: skip
    for when, km, tank, counter in rows:
        r = kmmeter.Reading(_at(when), km, 0, tank)
        r.trip_km, r.trip_l100 = counter, 6.5
        kmmeter.step(meter, r, sizes)
    book = _book([_refuel("2026-11-10", 31)], meter, level=16)
    assert book.fuel.stored == pytest.approx(TANK - 39)


def test_an_account_that_cannot_be_right_is_said_and_the_level_counts() -> None:
    meter = _meter([("2026-11-10 07:00", 1000, 100), ("2026-11-20 07:00", 2000, 13)])
    # 39 L by the level for 1000 km: less than half of the board computer's 14 L/100 km
    book = _book([_refuel("2026-11-09", 5, None)], meter, level=13, board=14.0, km=1000)
    assert book.check == ["consumption"]
    assert 0 <= book.fuel.stored <= TANK * 1.1
    assert book.fuel.stored == pytest.approx(0.13 * TANK)


def _month(seed: int) -> tuple[list[dict[str, Any]], dict[str, Any], float, float]:
    """A month of driving: full and half fills, days in a row, receipts lost or dated late."""
    rng = random.Random(seed)
    at, km, tank = datetime(2026, 11, 1, 7), 1000.0, rng.uniform(20, TANK)
    rows = [(at, km, tank)]
    log: list[dict[str, Any]] = []
    while at.day < 28:
        at += timedelta(hours=rng.choice([3, 5, 12, 24, 30]))
        if tank < 15 or rng.random() < 0.2:
            after = TANK if rng.random() < 0.7 else min(TANK, tank + rng.uniform(8, 25))
            if after - tank >= 5:
                if rng.random() > 0.1:  # one in ten receipts is never entered
                    day = at.date() + timedelta(days=rng.random() < 0.15)
                    log.append(_refuel(day.isoformat(), round(after - tank, 2), None))
                tank = after
        else:
            driven = min(rng.uniform(5, 200), (tank - 2) / 0.065)
            km, tank = km + driven, tank - driven * 0.065
        rows.append((at, km, tank))
    meter = _meter([(f"{w:%Y-%m-%d %H:%M}", round(k), round(t / TANK * 100)) for w, k, t in rows])
    log.sort(key=lambda e: e["date"])
    return log, meter, round(tank / TANK * 100), km


def test_two_hundred_random_months() -> None:
    checked = 0
    for seed in range(200):
        log, meter, level, driven = _month(seed)
        km = driven - 1000
        book = _book(log, meter, level=level, board=6.5, km=km)
        fuel = book.fuel
        bought = sum(e["liters"] for e in log)
        assigned = fuel.used - fuel.unassigned
        assert bought + fuel.initial == pytest.approx(assigned + fuel.stored + fuel.unassigned), (
            seed
        )
        assert min(assigned, fuel.unassigned, fuel.initial) >= -1e-6, seed
        assert -1e-6 <= fuel.stored <= TANK * 1.1, seed
        assert abs(fuel.stored - level / 100 * TANK) <= TANK * 0.2 + 1e-6, seed
        if km >= 50 and fuel.used / km * 100 < 6.5 / 2:
            assert "consumption" in book.check, seed
        checked += bool(book.check)
    print(f"to be checked: {checked} of 200")


async def test_the_summary_says_an_account_to_be_checked(hass: HomeAssistant, caplog) -> None:
    hass.states.async_set("sensor.kodiaq_km", "10")
    entry = await _setup(hass, {**BASE, "tank_capacity": 45})
    tracker = entry.runtime_data
    tracker.data["board"] = {"fuel": 8.0}
    tracker.add_refuel(5, 10)
    hass.states.async_set("sensor.kodiaq_km", "1010")
    await hass.async_block_till_done()
    s = tracker.summary()
    assert s.account_check == ["consumption"] and s.break_even_date is None
    assert "account to be checked" in caplog.text
