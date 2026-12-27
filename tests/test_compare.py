"""0.5.0b10: only my car, my old car, or a reference car. Made-up cars and numbers."""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.car_costs import ownership, payment
from custom_components.car_costs.__init__ import overview
from custom_components.car_costs.const import DOMAIN

from .flows import fields, saved, section
from .test_car_costs import BASE, TODAY, _setup

CAR = {"name": "Testwagen", "start_odometer": 0}
PRICE = {"purchase_price": 30000, "extra_investment": 0}
FIXED_MINE = {"new_tax": 120, "new_insurance": 480, "new_maintenance": 250}


def _sensor(hass: HomeAssistant, entry: config_entries.ConfigEntry, key: str):
    """The state of one of the car's sensors, by its key; None when it was never made."""
    entity_id = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_{key}")
    return hass.states.get(entity_id) if entity_id else None


_fields = fields


async def _start(hass: HomeAssistant, mode: str):
    """0.5.1 b4: the first installation is short, my car then what it is compared with."""
    r = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert r["step_id"] == "user" and "purchase_price" not in _fields(r)
    r = await hass.config_entries.flow.async_configure(
        r["flow_id"], {**CAR, "start_date": "2026-11-01"}
    )
    assert r["step_id"] == "compare" and _fields(r) == {"compare"}
    return await hass.config_entries.flow.async_configure(r["flow_id"], {"compare": mode})


async def _finish(hass: HomeAssistant, r, fixed: dict) -> MockConfigEntry:
    """Created; then the price and the yearly costs, each in its own section of the options."""
    assert r["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    entry = hass.config_entries.async_get_entry(r["result"].entry_id)
    entry = await saved(hass, entry, "purchase", PRICE)
    return await saved(hass, entry, "fixed", fixed)


async def test_only_my_car_skips_the_other_car(hass: HomeAssistant) -> None:
    r = await _start(hass, "none")
    assert r["type"] is FlowResultType.CREATE_ENTRY  # no "comparison car" step
    assert r["data"]["compare"] == "none"
    await hass.async_block_till_done()
    entry = r["result"]
    r = await section(hass, entry, "purchase")
    assert "pay_down_old" not in _fields(r) and "pay_balloon_old" not in _fields(r)
    assert "own_years" in _fields(r)
    r = await section(hass, entry, "fixed")
    assert not {"ref_tax", "ref_insurance", "ref_maintenance", "ref_repairs"} & _fields(r)
    assert "new_tax_due" in _fields(r)
    assert "show_tco" in _fields(await section(hass, entry, "app"))
    entry = await saved(hass, entry, "fixed", FIXED_MINE)
    assert _sensor(hass, entry, "energy_cost") is not None  # spending: there
    for key in ("total_savings", "amortization", "break_even_date", "reference_cost", "investment"):
        assert _sensor(hass, entry, key) is None  # comparing: not made


async def test_my_old_car_as_today(hass: HomeAssistant) -> None:
    r = await _start(hass, "old_car")
    assert r["step_id"] == "reference"
    assert "old_car_sale_price" in _fields(r) and "ref_purchase_price" not in _fields(r)
    r = await hass.config_entries.flow.async_configure(
        r["flow_id"],
        {
            "ref_name": "Altwagen",
            "ref_fuel": "diesel",
            "ref_consumption": 6.0,
            "ref_fuel_price": 1.6,
            "old_car_sale_price": 8000,
        },
    )
    entry = r["result"]
    await hass.async_block_till_done()
    assert "pay_down_old" in _fields(await section(hass, entry, "purchase"))
    entry = await _finish(
        hass, r, {**FIXED_MINE, "ref_tax": 250, "ref_insurance": 500, "ref_maintenance": 600}
    )
    assert entry.data["compare"] == "old_car"
    assert _sensor(hass, entry, "investment").state == "22000.0"
    assert _sensor(hass, entry, "amortization") is not None


async def test_a_reference_car_has_nothing_to_pay_back(hass: HomeAssistant) -> None:
    r = await _start(hass, "reference")
    assert r["step_id"] == "reference_car"
    assert "ref_purchase_price" in _fields(r) and "old_car_sale_price" not in _fields(r)
    r = await hass.config_entries.flow.async_configure(
        r["flow_id"],
        {
            "ref_name": "Diesel media",
            "ref_fuel": "diesel",
            "ref_consumption": 6.0,
            "ref_fuel_price": 1.7,
        },
    )
    await hass.async_block_till_done()
    assert "pay_down_old" not in _fields(await section(hass, r["result"], "purchase"))
    entry = await _finish(hass, r, FIXED_MINE)  # the reference car's own costs may stay empty
    assert entry.data["compare"] == "reference"
    assert _sensor(hass, entry, "reference_cost") is not None
    assert _sensor(hass, entry, "amortization") is None  # no purchase to recover
    tracker = entry.runtime_data
    s = tracker.summary()
    assert s.investment == 0 and s.amortization is None and s.break_even_date is None
    assert s.fixed_cost_savings == 0  # my yearly costs are not "lost savings" against nothing


async def test_changing_the_mode_back_and_forth_loses_nothing(
    hass: HomeAssistant, caplog: pytest.LogCaptureFixture
) -> None:
    entry = await _setup(hass)  # from before 0.5.0b10: no "compare" saved
    assert entry.runtime_data.compare == "old_car"
    reg = er.async_get(hass)
    assert hass.states.get("sensor.kodiaq_total_savings") is not None

    entry.runtime_data.add_refuel(40, 70.0)
    entry = await saved(hass, entry, "compare", {"compare": "none"})  # one step: nothing to ask
    assert entry.runtime_data.compare == "none"
    st = hass.states.get("sensor.kodiaq_total_savings")
    assert st is None or st.state == "unavailable"  # no "saved" in this mode
    assert reg.async_get("sensor.kodiaq_total_savings") is not None  # kept, for later
    o = overview(entry.runtime_data)
    assert o["compare"] == "none" and o["summary"]["total_savings"] == 0
    assert len(entry.runtime_data.data["log"]) == 1  # no entry lost

    # back to the old car: everything entered before is still there
    current = {**entry.data, **entry.options}
    assert current["ref_name"] == "Passat B8" and current["old_car_sale_price"] == 11000
    assert current["ref_tax"] == 265
    r = await section(hass, entry, "compare", {"compare": "old_car"})
    assert r["step_id"] == "reference"
    ref = {k: BASE[k] for k in ("ref_name", "ref_fuel", "ref_consumption", "ref_fuel_price")}
    r = await hass.config_entries.options.async_configure(
        r["flow_id"], {**ref, "old_car_sale_price": 11000}
    )
    assert r["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    assert entry.runtime_data.compare == "old_car"
    assert hass.states.get("sensor.kodiaq_total_savings").state not in ("unavailable", "unknown")
    assert hass.states.get("sensor.kodiaq_investment").state == "27000.0"
    assert len(entry.runtime_data.data["log"]) == 1
    assert not [r for r in caplog.records if r.levelname in ("ERROR", "CRITICAL")]  # no errors


async def test_only_my_car_overview_has_no_savings(hass: HomeAssistant) -> None:
    due = (TODAY + timedelta(days=40)).isoformat()
    entry = await _setup(
        hass,
        {
            **BASE,
            "compare": "none",
            "new_insurance_due": due,
            "show_tco": True,
            "own_years": 10,
            "pay_down": 5000,
            "pay_down_old": 11000,
        },
    )
    o = overview(entry.runtime_data)
    assert o["compare"] == "none"
    assert o["next_fixed"] == {"kind": "insurance", "date": due, "amount": 600}
    s = o["summary"]
    assert s["total_savings"] == 0 and s["investment"] == 0 and s["amortization"] is None
    # the old car's share of a payment counts for nothing without the old car
    assert o["payment"]["down_old"] == 0 and o["payment"]["old_car"] == 0
    assert "old" not in o["payment"]["mismatch"]
    tco = o["tco"]
    # 0.5.6b3: the car's price over the years it is kept, not what was paid over the days gone
    days = o["summary"]["days"]
    assert tco["purchase_how"] == "spread"
    assert tco["purchase"] == round(5000 * days / (10 * 365), 2)
    assert tco["total"] == pytest.approx(tco["energy"] + tco["fixed"] + tco["purchase"], abs=0.011)


def test_next_due_and_the_total_cost() -> None:
    today = date(2026, 12, 5)
    assert ownership.next_due(date(2026, 12, 20), today) == date(2026, 12, 20)
    assert ownership.next_due(date(2025, 3, 1), today) == date(2027, 3, 1)  # every year
    assert ownership.next_due(date(2024, 2, 29), today) == date(2027, 2, 28)
    values = {
        "new_tax": 100,
        "new_tax_due": "2026-03-01",
        "new_insurance": 500,
        "new_insurance_due": "2026-12-31",
        "new_maintenance": 0,
        "new_maintenance_due": "2027-01-01",
    }
    assert ownership.next_fixed(values, today) == {
        "kind": "insurance",
        "date": "2026-12-31",
        "amount": 500.0,
    }
    assert ownership.next_fixed({"new_tax": 100}, today) is None  # no day: nothing to say

    class S:  # the few values of a summary the total cost uses
        days, km_driven, energy_cost = 365, 10000, 1500.0

    spread = ownership.tco(
        {"show_tco": True, "purchase_price": 32000, "own_years": 8, "new_tax": 100}, S, None
    )
    assert spread["purchase"] == 4000.0 and spread["fixed"] == 100.0 and spread["total"] == 5600.0
    assert spread["per_km"] == 0.56 and spread["per_month"] == round(5600 / 365 * 30.44, 2)
    assert ownership.tco({"purchase_price": 32000}, S, None) is None  # not asked for
    assert payment.for_mode({"pay_down_old": 3}, "none")["pay_down_old"] == 0.0
    assert payment.for_mode({"pay_down_old": 3}, "old_car")["pay_down_old"] == 3
