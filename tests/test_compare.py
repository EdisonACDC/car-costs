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

from .test_car_costs import BASE, TODAY, _setup

CAR = {"name": "Testwagen", "purchase_price": 30000, "extra_investment": 0, "start_odometer": 0}
FIXED_MINE = {"new_tax": 120, "new_insurance": 480, "new_maintenance": 250}


def _sensor(hass: HomeAssistant, entry: config_entries.ConfigEntry, key: str):
    """The state of one of the car's sensors, by its key; None when it was never made."""
    entity_id = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_{key}")
    return hass.states.get(entity_id) if entity_id else None


def _fields(result) -> set[str]:
    return {str(k) for k in result["data_schema"].schema}


async def _start(hass: HomeAssistant, mode: str):
    r = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert "compare" in _fields(r)  # "What do you want to know?" comes first
    r = await hass.config_entries.flow.async_configure(
        r["flow_id"], {"compare": mode, **CAR, "start_date": "2026-11-01"}
    )
    assert r["step_id"] == "energy"
    return await hass.config_entries.flow.async_configure(r["flow_id"], {"electricity_price": 0.3})


async def _finish(hass: HomeAssistant, r, fixed: dict) -> MockConfigEntry:
    assert r["step_id"] == "payment"
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {})
    assert r["step_id"] == "fixed"
    r = await hass.config_entries.flow.async_configure(r["flow_id"], fixed)
    assert r["step_id"] == "vehicle"
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {})
    assert r["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    return hass.config_entries.async_get_entry(r["result"].entry_id)


async def test_only_my_car_skips_the_other_car(hass: HomeAssistant) -> None:
    r = await _start(hass, "none")
    assert r["step_id"] == "payment"  # no "comparison car" step
    assert "pay_down_old" not in _fields(r) and "pay_balloon_old" not in _fields(r)
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {})
    assert r["step_id"] == "fixed"
    assert not {"ref_tax", "ref_insurance", "ref_maintenance", "ref_repairs"} & _fields(r)
    assert {"new_tax_due", "show_tco", "own_years"} <= _fields(r)
    r = await hass.config_entries.flow.async_configure(r["flow_id"], FIXED_MINE)
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {})
    assert r["type"] is FlowResultType.CREATE_ENTRY
    assert r["data"]["compare"] == "none"
    await hass.async_block_till_done()
    entry = r["result"]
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
    assert "pay_down_old" in _fields(r)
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
    assert "pay_down_old" not in _fields(r)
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

    async def options(mode: str, extra: list[dict]) -> None:
        r = await hass.config_entries.options.async_init(entry.entry_id)
        d = {
            k: BASE[k]
            for k in ("purchase_price", "extra_investment", "start_date", "start_odometer")
        }
        r = await hass.config_entries.options.async_configure(
            r["flow_id"], {**d, "name": "Kodiaq", "compare": mode}
        )
        r = await hass.config_entries.options.async_configure(
            r["flow_id"], {"electricity_price": 0.3}
        )
        for step in extra:
            r = await hass.config_entries.options.async_configure(r["flow_id"], step)
        assert r["step_id"] == "vehicle"
        r = await hass.config_entries.options.async_configure(r["flow_id"], {})
        assert r["type"] is FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

    entry.runtime_data.add_refuel(40, 70.0)
    await options(
        "none", [{}, {k: BASE[k] for k in ("new_tax", "new_insurance", "new_maintenance")}]
    )
    entry = hass.config_entries.async_get_entry(entry.entry_id)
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
    ref = {k: BASE[k] for k in ("ref_name", "ref_fuel", "ref_consumption", "ref_fuel_price")}
    fixed = {
        k: BASE[k]
        for k in (
            "new_tax",
            "new_insurance",
            "new_maintenance",
            "ref_tax",
            "ref_insurance",
            "ref_maintenance",
        )
    }
    await options("old_car", [{**ref, "old_car_sale_price": 11000}, {}, fixed])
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
    assert tco["purchase_how"] == "plan" and tco["purchase"] == 5000.0
    assert tco["total"] == round(tco["energy"] + tco["fixed"] + tco["purchase"], 2)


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
