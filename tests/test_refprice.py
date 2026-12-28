"""0.5.7b1: the other car's fuel at the market price of each refuel and charge. Made-up numbers."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.car_costs import refprice

from .test_car_costs import BASE, _setup

MARKET = "custom_components.car_costs.refprice.market"
HERE = {"latitude": 52.52, "longitude": 13.405}  # Berlin's centre
MILAN = {"latitude": 45.464, "longitude": 9.19}


def _found(price: float, country: str = "DE") -> dict:
    return {
        "price": price,
        "at": dt_util.utcnow().isoformat(),
        "country": country,
        "source": "test",
        "attribution": "Test",
        "stations": 9,
        "basis": "market",
    }


async def _car(hass: HomeAssistant, **more):
    hass.states.async_set("sensor.kodiaq_km", "1000")
    entry = await _setup(
        hass,
        {
            **BASE,
            "ref_consumption": 6.0,
            "ref_fuel_price": 1.5,
            "start_odometer": 1000,
            "ref_price_mode": "auto",
            **more,
        },
    )
    return entry.runtime_data


async def _km(hass: HomeAssistant, total: int) -> None:
    hass.states.async_set("sensor.kodiaq_km", str(1000 + total))
    await hass.async_block_till_done()


async def _entry(hass, tracker, price, *, charge=False, where=HERE, country="DE", **more):
    with patch(MARKET, AsyncMock(return_value=None if price is None else _found(price, country))):
        add = tracker.add_charge if charge else tracker.add_refuel
        item = add(10, 5, **where, **more)
        await hass.async_block_till_done(wait_background_tasks=True)
    return next(e for e in tracker.data["log"] if e["id"] == item["id"])


async def _again(hass: HomeAssistant, tracker, price: float) -> int:
    with patch(MARKET, AsyncMock(return_value=_found(price))) as asked:
        tracker.prices.refresh()
        await hass.async_block_till_done(wait_background_tasks=True)
        tracker.prices.refresh()
        await hass.async_block_till_done(wait_background_tasks=True)
    return asked.await_count


async def test_each_price_holds_until_the_next_one(hass: HomeAssistant) -> None:
    tracker = await _car(hass)
    await _entry(hass, tracker, 2.0)
    await _km(hass, 500)
    await _entry(hass, tracker, 1.8, charge=True)  # a charge makes a price too
    await _km(hass, 800)
    s = tracker.summary()
    assert s.reference_cost == pytest.approx(60.0 + 32.4)  # the electric km are in it
    assert (s.ref_auto_count, s.ref_hand_count) == (2, 0)
    assert s.ref_price_avg == pytest.approx(92.4 / 48, abs=0.001)
    assert not s.ref_price_approx
    history = tracker.history()
    assert sum(m["reference_cost"] for m in history["months"]) == pytest.approx(s.reference_cost)
    assert history["daily"][-1]["reference_cost"] == s.reference_cost


def test_the_median_leaves_out_the_absurd_and_the_old() -> None:
    now = dt_util.utcnow()

    def station(price: float, days: int = 0) -> dict:
        at = (now - timedelta(days=days)).isoformat()
        return {"prices": {"diesel": price}, "price_at": at, "country": "DE", "currency": "EUR"}

    items = [station(2.0), station(2.1), station(2.2), station(9.99), station(1.0, days=5)]
    price, stations, _used = refprice.station_median(items, "diesel", "DE", "EUR", now)
    assert (price, stations) == (2.1, 3)
    assert refprice.station_median(items, "diesel", "IT", "EUR", now) is None
    assert refprice.station_median(items, "lpg", "DE", "EUR", now) is None


def test_a_days_file_counts_to_the_end_of_its_day() -> None:
    now = dt_util.utcnow().replace(hour=23, minute=0)

    def of(days: int) -> list:
        day = (now - timedelta(days=days)).date().isoformat()
        item = {"prices": {"diesel": 2.0}, "price_at": f"{day}T00:00:00+00:00", "country": "IT"}
        return [item]

    assert refprice.station_median(of(2), "diesel", "IT", "EUR", now)
    assert refprice.station_median(of(3), "diesel", "IT", "EUR", now) is None


async def test_a_source_that_fails_is_stood_in_for_then_tried_again_once(
    hass: HomeAssistant,
) -> None:
    tracker = await _car(hass)
    item = await _entry(hass, tracker, None)
    assert (item["ref_price"]["basis"], item["ref_price"]["price"]) == ("fixed", 1.5)
    assert "pending" in item["ref_price"]
    assert tracker.summary().ref_hand_count == 1
    assert await _again(hass, tracker, 2.0) == 1
    assert tracker.data["log"][0]["ref_price"]["price"] == 2.0


async def test_after_a_day_the_price_is_not_asked_any_more(hass: HomeAssistant, freezer) -> None:
    tracker = await _car(hass)
    await _entry(hass, tracker, None)
    freezer.tick(timedelta(hours=25))
    assert await _again(hass, tracker, 2.0) == 0
    kept = tracker.data["log"][0]["ref_price"]
    assert (kept["price"], kept["basis"]) == (1.5, "fixed") and "pending" not in kept


async def test_the_last_price_of_the_same_country_stands_in(hass: HomeAssistant) -> None:
    tracker = await _car(hass)
    await _entry(hass, tracker, 2.0)
    same = await _entry(hass, tracker, None)
    abroad = await _entry(hass, tracker, None, where=MILAN)
    assert (same["ref_price"]["basis"], same["ref_price"]["price"]) == ("last", 2.0)
    assert (abroad["ref_price"]["basis"], abroad["ref_price"]["price"]) == ("fixed", 1.5)


async def test_each_country_has_its_own_price(hass: HomeAssistant) -> None:
    tracker = await _car(hass)
    await _entry(hass, tracker, 2.0)
    await _km(hass, 100)
    await _entry(hass, tracker, 1.7, where=MILAN, country="IT")
    await _km(hass, 200)
    assert tracker.summary().reference_cost == pytest.approx(6 * 2.0 + 6 * 1.7)


async def test_an_old_entry_never_gets_todays_price_and_a_hand_price_stays(
    hass: HomeAssistant,
) -> None:
    tracker = await _car(hass)
    day = (dt_util.now().date() - timedelta(days=10)).isoformat()
    old = await _entry(hass, tracker, 2.0, day=day)
    assert old["ref_price"] == {"price": 1.5, "basis": "fixed"}
    new = await _entry(hass, tracker, None)
    tracker.update(new["id"], {"ref_price": 2.3})
    assert await _again(hass, tracker, 2.0) == 0
    assert tracker.data["log"][-1]["ref_price"] == {"price": 2.3, "basis": "manual"}


async def test_a_change_touches_only_its_own_km(hass: HomeAssistant) -> None:
    tracker = await _car(hass)
    first = await _entry(hass, tracker, 2.0)
    await _km(hass, 500)
    second = await _entry(hass, tracker, 1.8)
    await _km(hass, 800)
    hass.config_entries.async_update_entry(
        tracker.entry, options={**tracker.entry.options, "ref_fuel_price": 3.0}
    )
    await hass.async_block_till_done()
    assert tracker.summary().reference_cost == pytest.approx(92.4)  # an option leaves the past
    tracker.update(second["id"], {"ref_price": 2.2})
    assert tracker.summary().reference_cost == pytest.approx(60.0 + 39.6)
    tracker.delete(second["id"])
    assert tracker.summary().reference_cost == pytest.approx(96.0)
    tracker.update(first["id"], {"date": (dt_util.now().date() - timedelta(days=3)).isoformat()})
    assert tracker.data["log"][0]["ref_price"]["basis"] == "fixed"  # not today's of that day


async def test_fixed_asks_nobody_and_counts_as_before(hass: HomeAssistant) -> None:
    tracker = await _car(hass, ref_price_mode="fixed")
    with patch(MARKET, AsyncMock()) as asked:
        tracker.add_refuel(10, 5, **HERE)
        await _km(hass, 100)
    assert asked.await_count == 0 and "ref_price" not in tracker.data["log"][0]
    s = tracker.summary()
    assert s.reference_cost == pytest.approx(9.0) and not s.ref_price_auto


async def test_germany_without_a_key_is_said(hass: HomeAssistant) -> None:
    tracker = await _car(hass)
    await _entry(hass, tracker, None)
    assert tracker.summary().ref_key_missing
