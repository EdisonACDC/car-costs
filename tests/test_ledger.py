"""0.5.6b3: one account, the same figure everywhere. Made-up numbers."""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.core import HomeAssistant

from custom_components.car_costs import consumption, kmmeter, ledger, names
from custom_components.car_costs.const import DOMAIN, KIND_CHARGE, KIND_REFUEL

from .test_car_costs import BASE, _setup
from .test_rc3 import _at

SIZES = kmmeter.Sizes(battery_kwh=20, tank_l=45, ev_per_100=20, petrol_per_100=None)


def _refuel(day: str, liters: float, cost: float, level: float | None = None) -> dict[str, Any]:
    entry = {"kind": KIND_REFUEL, "date": day, "liters": liters, "total_cost": cost}
    return entry if level is None else {**entry, "level_after": level}


def _charge(day: str, kwh: float, cost: float) -> dict[str, Any]:
    return {"kind": KIND_CHARGE, "date": day, "kwh": kwh, "total_cost": cost}


def _book(log, meter, fuel=None, electricity=None, today="2026-11-30", efficiency=0.9):
    return ledger.build(
        log,
        meter,
        fuel or consumption.Energy(used=0, used_cost=0),
        electricity or consumption.Energy(used=0, used_cost=0),
        efficiency=efficiency,
        home_daily={},
        home=(0.0, 0.0),
        today=today,
        rises={},
    )


def _drive(rows: list[tuple[str, float, float, float]], counter=None, l100=None) -> dict[str, Any]:
    meter: dict[str, Any] = {}
    for when, km, soc, tank in rows:
        r = kmmeter.Reading(_at(when), km, soc, tank)
        if counter:
            r.trip_km, r.trip_l100 = counter.get(km), l100
        kmmeter.step(meter, r, SIZES)
    return meter


def test_the_receipts_between_two_full_tanks_are_the_litres() -> None:
    meter = _drive(
        [
            ("2026-11-02 08:00", 1000, 0, 100),
            ("2026-11-03 09:00", 1300, 0, 60),
            ("2026-11-04 09:00", 1600, 0, 20),
            ("2026-11-04 09:30", 1600, 0, 100),  # filled up
        ]
    )
    log = [_refuel("2026-11-02", 10, 20, 100), _refuel("2026-11-04", 44, 88, 100)]
    book = _book(log, meter, consumption.Energy(used=0, used_cost=0, stored=45, delivered=40))
    assert book.fuel.used == pytest.approx(44)  # not the 36 L the per cents say
    assert sum(t["l"] for t in ledger.trips(book)) == pytest.approx(44)


def test_without_a_second_full_tank_the_car_s_average_counts() -> None:
    rows = [("2026-11-02 08:00", 1000, 0, 100), ("2026-11-03 09:00", 1600, 0, 100 - 34 / 0.45)]
    meter = _drive(rows, counter={1000: 0, 1600: 600}, l100=6.5)
    level = consumption.Energy(used=0, used_cost=0, stored=45 - 34, delivered=45)
    book = _book([_refuel("2026-11-01", 40, 80)], meter, level)
    assert book.fuel.used == pytest.approx(39) and book.fuel.estimated


def test_a_kwh_of_the_battery_costs_the_losses_too() -> None:
    meter = _drive([("2026-11-02 08:00", 1000, 80, 0), ("2026-11-02 09:00", 1045, 35, 0)])
    level = consumption.Energy(used=0, used_cost=0, stored=7, delivered=0)
    book = _book([_charge("2026-11-01", 20, 8)], meter, electricity=level)
    [trip] = ledger.trips(book)
    assert trip["kwh"] == 9 and trip["cost"] == 4.0  # 9 / 0.9 x 0.40, not 3.60


def test_the_climate_is_on_the_trip_and_not_in_its_consumption() -> None:
    meter: dict[str, Any] = {}

    def read(clock: str, km: float, soc: float) -> None:
        kmmeter.step(meter, kmmeter.Reading(_at(f"2026-11-02 {clock}"), km, soc, 60), SIZES)

    read("07:00", 1000, 80)
    kmmeter.saw_climate(meter, _at("2026-11-02 07:20"), True)
    kmmeter.saw_climate(meter, _at("2026-11-02 07:45"), False)
    read("07:46", 1000, 70)
    read("08:30", 1002, 68)
    [trip] = ledger.trips(_book([_charge("2026-11-01", 20, 8)], meter))
    assert (trip["kwh"], trip["clim_kwh"]) == (0.4, 2)
    assert trip["kwh"] / trip["km"] * 100 == pytest.approx(20)


def _month() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Ten trips, three fills, six charges, the climate and a stop."""
    meter: dict[str, Any] = {}
    soc, tank, km = 90.0, 90.0, 5000.0
    kmmeter.step(meter, kmmeter.Reading(_at("2026-11-01 06:00"), km, soc, tank), SIZES)
    for n in range(10):
        day = f"2026-11-{2 + n * 2:02d}"
        km += 30
        soc = 40.0 if n % 2 == 0 else soc
        tank -= 5 if n % 2 else 0
        kmmeter.step(meter, kmmeter.Reading(_at(f"{day} 08:00"), km, soc, tank), SIZES)
        soc = 90.0
        tank = 90.0 if n in (3, 7) else tank
        kmmeter.step(meter, kmmeter.Reading(_at(f"{day} 18:00"), km, soc, tank), SIZES)
    kmmeter.saw_climate(meter, _at("2026-11-25 07:00"), True)
    kmmeter.step(meter, kmmeter.Reading(_at("2026-11-25 07:30"), km, 80, tank), SIZES)
    kmmeter.step(meter, kmmeter.Reading(_at("2026-11-25 12:00"), km, 80, tank), SIZES)
    log = [_refuel(f"2026-11-{d:02d}", 10, 18 + d / 10) for d in (1, 9, 17)]
    log += [_charge(f"2026-11-{d:02d}", 11, 4 + d / 20) for d in (1, 5, 9, 13, 17, 21)]
    return log, meter


def test_the_identities_of_a_month() -> None:
    log, meter = _month()
    fuel = consumption.Energy(used=0, used_cost=0, stored=30, delivered=20)
    electricity = consumption.Energy(used=0, used_cost=0, stored=16, delivered=18)
    book = _book(log, meter, fuel, electricity)
    spent = sum(e["total_cost"] for e in log)
    # 1: real cost = spent - in the tank - in the battery
    assert book.real_cost == round(
        round(spent, 2) - book.fuel.stored_value - book.electricity.stored_value, 2
    )
    total = book.between("0000", "9999")
    # 2: all the days are the whole account
    assert total["cost"] == pytest.approx(book.real_cost, abs=0.01)
    assert total["l"] == pytest.approx(book.fuel.used)
    assert total["kwh"] + total["clim_kwh"] + total["idle_kwh"] == pytest.approx(
        book.electricity.used
    )
    # 3: the legs of a day and its standing are the day
    for day, values in book.days.items():
        legs = [leg for t in book.meter["trips"] for leg in t["legs"] if leg["end"][:10] == day]
        if legs and day != "2026-11-30":
            assert sum(leg["km"] for leg in legs) == pytest.approx(values["km"])
            assert sum(leg["cost"] for leg in legs) <= values["cost"] + 1e-9
            assert sum(leg["kwh"] for leg in legs) == pytest.approx(values["kwh"])
    # 4: electric + petrol km = km driven (what is not told apart is what is left)
    assert total["ev_km"] + total["petrol_km"] <= total["km"] + 1e-9
    assert total["km"] == pytest.approx(300)


def test_one_more_day_leaves_the_days_before_as_they_were() -> None:
    log, meter = _month()
    before = _book(log, meter).days
    kmmeter.step(meter, kmmeter.Reading(_at("2026-11-28 09:00"), 5340, 60, 80), SIZES)
    log = [*log, _refuel("2026-11-28", 20, 50), _charge("2026-11-28", 10, 9)]
    after = _book(log, meter).days
    for day, values in before.items():
        assert after[day] == pytest.approx(values), day


async def test_a_new_price_of_the_old_car_from_today_leaves_the_km_behind(
    hass: HomeAssistant,
) -> None:
    hass.states.async_set("sensor.kodiaq_km", "1000")
    hass.states.async_set("sensor.kodiaq_km", "1000")
    entry = await _setup(
        hass,
        {
            **BASE,
            "ref_fuel_price": 2.0,
            "ref_consumption": 6.0,
            "odometer_entity": "sensor.kodiaq_km",
            "start_odometer": 1000,
        },
    )
    tracker = entry.runtime_data
    hass.states.async_set("sensor.kodiaq_km", "2000")
    await hass.async_block_till_done()
    before = tracker.summary().reference_cost
    assert before == pytest.approx(1000 * 6 / 100 * 2.0)

    async def save(**options: Any) -> Any:
        hass.config_entries.async_update_entry(entry, options={**entry.options, **options})
        await hass.async_block_till_done()
        return entry.runtime_data

    tracker = await save(ref_fuel_price=1.8, ref_price_scope="today")
    assert tracker.summary().reference_cost == before
    assert tracker.summary().ref_fuel_price == 1.8
    tracker = await save(name="Another name")  # another option changes nothing
    assert tracker.summary().reference_cost == before
    hass.states.async_set("sensor.kodiaq_km", "2100")
    await hass.async_block_till_done()
    assert tracker.summary().reference_cost == pytest.approx(before + 100 * 6 / 100 * 1.8)
    tracker = await save(ref_fuel_price=1.5, ref_price_scope="all")
    assert tracker.summary().reference_cost == pytest.approx(1100 * 6 / 100 * 1.5)


def test_one_spelling_for_a_place_and_the_unusual_price() -> None:
    log = [
        {"id": str(i), "kind": KIND_CHARGE, "station": name, "kwh": 10, "total_cost": cost}
        for i, (name, cost) in enumerate(
            [
                ("Haus, Nord", 4.0),
                ("Haus nord", 4.1),
                ("Haus Nord", 4.0),
                ("EDEKA", 5),
                ("Edeka", 9),
            ]
        )
    ]
    assert names.merge(log)
    assert len({e["station"] for e in log[:3]}) == 1
    assert {e["station"] for e in log[3:]} == {"Edeka"}
    assert names.odd_prices(log) == set()  # only two at that place: no usual price yet
    log[2]["total_cost"] = 6.0
    assert names.odd_prices(log) == {"2"}
    names.merge(log, ["Haus Nord"])
    assert log[0]["station"] == "Haus Nord"  # a place of my own wins


async def test_a_place_from_a_charge_and_the_past_charges_there(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    tracker = entry.runtime_data
    made = tracker.add_charge(10, 4.0, location="public", latitude=10.0, longitude=20.0)
    other = tracker.add_charge(5, 3.0, location="public", latitude=10.0, longitude=20.0005)
    saved = await hass.services.async_call(
        DOMAIN,
        "set_home_place",
        {"name": "Garden", "price": 0.25, "from_entry": made["id"]},
        blocking=True,
        return_response=True,
    )
    assert saved["past"] == 2
    assert other["location"] == "public"  # nothing changes without a yes
    await hass.services.async_call(
        DOMAIN, "mark_home_charges", {"place_id": saved["place"]["id"]}, blocking=True
    )
    assert [(e["location"], e["total_cost"]) for e in tracker.data["log"]] == [
        ("home", 4.0),
        ("home", 3.0),
    ]
    assert tracker.summary().home_total_kwh >= 15
