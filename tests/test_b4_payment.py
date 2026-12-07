"""How the car is paid. All numbers are made up."""

from datetime import date

from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.car_costs import payment
from custom_components.car_costs.const import DOMAIN

from .flows import section
from .test_car_costs import BASE, _setup

PLAN = {
    "purchase_price": 30000,
    "extra_investment": 3000,
    "old_car_sale_price": 7000,
    "pay_down": 7000,
    "pay_down_old": 4500,
    "pay_count": 36,
    "pay_amount": 350,
    "pay_balloon": 13400,
    "pay_balloon_old": 2500,
}


def test_add_months_keeps_to_the_end_of_the_month() -> None:
    assert payment.add_months(date(2027, 1, 31), 1) == date(2027, 2, 28)
    assert payment.add_months(date(2027, 11, 15), 2) == date(2028, 1, 15)


def test_before_the_first_instalment() -> None:
    p = payment.plan_of(PLAN, date(2026, 11, 28), date(2026, 12, 3))
    assert p["first"] == "2026-12-28"  # a month after the start
    assert (p["paid_count"], p["count"]) == (0, 36)
    assert p["own_out"] == 2500  # the rest of the down payment came from the old car
    assert p["remaining_rates"] == 12600
    assert (p["balloon_own"], p["balloon_date"]) == (10900, "2029-12-28")
    assert p["old_car"] == 7000
    assert p["mismatch"] == {}


def test_instalments_advance_with_the_date() -> None:
    values = {**PLAN, "pay_first": "2027-01-01"}
    p = payment.plan_of(values, date(2026, 11, 28), date(2027, 3, 1))
    assert (p["paid_count"], p["next"]) == (3, "2027-04-01")
    assert p["own_out"] == 2500 + 3 * 350
    assert p["paid_total"] == 7000 + 3 * 350
    p = payment.plan_of(values, date(2026, 11, 28), date(2031, 1, 1))
    assert (p["paid_count"], p["next"], p["balloon_paid"]) == (36, None, True)
    assert p["own_out"] == 2500 + 36 * 350 + 10900
    assert p["progress_pct"] == 100


def test_what_does_not_add_up() -> None:
    found = payment.mismatches({**PLAN, "pay_balloon": 13000, "pay_balloon_old": 2000})
    assert found["total"] == {"paid": 32600, "price": 33000}
    assert found["old"] == {"covered": 6500, "sale": 7000}
    assert payment.plan_of({"purchase_price": 1}, date(2026, 1, 1), date(2026, 1, 2)) is None


async def test_purchase_section_warns_once(hass: HomeAssistant) -> None:
    entry = await _setup(hass, {**BASE, "old_car_sale_price": 7000})
    first = {"purchase_price": 30000, "extra_investment": 3000}
    wrong = {"pay_down": 7000, "pay_down_old": 6000, "pay_count": 36, "pay_amount": 350}
    r = await section(hass, entry, "purchase", {**first, **wrong})
    assert r["errors"] == {"base": "payment_total"}
    assert r["description_placeholders"] == {"paid": "19600.00", "price": "33000.00"}
    r = await hass.config_entries.options.async_configure(r["flow_id"], {**first, **wrong})
    assert r["type"] is FlowResultType.CREATE_ENTRY  # the same again: kept
    await hass.async_block_till_done()
    assert entry.options["pay_count"] == 36


async def test_options_step_service_and_overview(hass: HomeAssistant, hass_ws_client) -> None:
    entry = await _setup(
        hass,
        {**BASE, "purchase_price": 30000, "extra_investment": 3000, "old_car_sale_price": 7000},
    )
    given = {k: v for k, v in PLAN.items() if k.startswith("pay_")}
    price = {"purchase_price": 30000, "extra_investment": 3000}
    r = await section(hass, entry, "purchase", {**price, **given})
    assert r["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["pay_count"] == 36
    investment = entry.runtime_data.summary().investment

    reply = await hass.services.async_call(
        DOMAIN,
        "set_payment_plan",
        {**given, "pay_first": "2027-01-05"},
        blocking=True,
        return_response=True,
    )
    await hass.async_block_till_done()
    assert reply == {"mismatch": {}}
    assert entry.options["pay_first"] == "2027-01-05"
    assert entry.runtime_data.summary().investment == 33000 - 7000
    assert investment == 33000 - 7000  # the plan does not change it

    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "car_costs/entries"})
    result = (await client.receive_json())["result"]
    assert result["payment"]["first"] == "2027-01-05"
