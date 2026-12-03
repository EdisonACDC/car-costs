"""Vehicle type, km sensors, public charging price, currencies, Home Assistant's language, and
the extra amortization costs (0.3.0b10)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.car_costs.const import DOMAIN
from custom_components.car_costs.lang import LANGS, TEXTS
from custom_components.car_costs.receipt import structure

from .test_car_costs import BASE, _setup, val

ROOT = Path(__file__).parent.parent / "custom_components" / "car_costs"


async def _set(hass: HomeAssistant, entity: str, value: float) -> None:
    hass.states.async_set(entity, str(value))
    await hass.async_block_till_done()


async def _charge(hass: HomeAssistant, kwh: float, **extra) -> dict:
    result = await hass.services.async_call(
        DOMAIN, "add_charge", {"kwh": kwh, **extra}, blocking=True, return_response=True
    )
    return result["entry"]


async def _refuel(hass: HomeAssistant, liters: float, cost: float) -> None:
    await hass.services.async_call(
        DOMAIN, "add_refuel", {"liters": liters, "total_cost": cost}, blocking=True
    )


async def test_existing_installation_is_unchanged(hass: HomeAssistant) -> None:
    """No new option set: a plug-in hybrid in euro, the estimate as before, the same fixed costs."""
    entry = await _setup(hass, {**BASE, "ev_consumption": 20})
    await _set(hass, "sensor.kodiaq_km", 1010)
    await _charge(hass, 100, total_cost=40)
    tracker = entry.runtime_data
    s = tracker.summary()
    assert (tracker.currency, s.vehicle_type) == ("EUR", "phev")
    assert s.ev_share_pct == 50.0 and not s.ev_share_measured
    assert s.petrol_km == 500 and s.ev_km == 500
    assert s.electric_consumption is None  # it would only repeat the configured one
    assert s.fixed_cost_savings == round((265 + 500 + 700 - 930) * s.days / 365, 2)
    assert hass.states.get("sensor.kodiaq_total_savings").attributes["unit_of_measurement"] == "EUR"
    per100 = hass.states.get("sensor.kodiaq_cost_per_100_km")
    assert per100.attributes["unit_of_measurement"] == "EUR/100 km"
    # a public charge without an amount still takes the home price
    assert (await _charge(hass, 10))["total_cost"] == 3.0


@pytest.mark.parametrize("sensors", [("ev", "petrol"), ("ev",), ("petrol",)])
async def test_phev_with_km_sensors(hass: HomeAssistant, sensors: tuple[str, ...]) -> None:
    hass.states.async_set("sensor.km_ev", "5000")
    hass.states.async_set("sensor.km_petrol", "9000")
    data = {**BASE, "ev_consumption": 20}
    for kind in sensors:
        data[f"{kind}_km_entity"] = f"sensor.km_{kind}"
    entry = await _setup(hass, data)
    # 30 km are not enough to trust the counters: the estimate stays
    await _set(hass, "sensor.kodiaq_km", 40)
    await _set(hass, "sensor.km_ev", 5024)
    await _set(hass, "sensor.km_petrol", 9006)
    assert not entry.runtime_data.summary().ev_share_measured
    await _set(hass, "sensor.kodiaq_km", 1010)
    await _set(hass, "sensor.km_ev", 5800)
    await _set(hass, "sensor.km_petrol", 9200)
    await _refuel(hass, 40, 70)  # the first tank: the reference, not consumption
    await _refuel(hass, 12, 21)
    await _charge(hass, 160, total_cost=48)
    s = entry.runtime_data.summary()
    assert s.ev_share_measured and s.ev_share_pct == 80.0
    assert (s.ev_km, s.petrol_km) == (800, 200)
    assert s.petrol_consumption == 6.0  # 12 L on 200 petrol km, not on all 1000
    assert s.electric_consumption == 20.0
    assert s.fuel_cost_per_100km == 10.5 and s.electricity_cost_per_100km == 6.0
    assert val(hass, "electric_share") == "80.0"
    assert val(hass, "consumption_on_petrol_km") == "6.0"


async def test_vehicle_types(hass: HomeAssistant) -> None:
    entry = await _setup(hass, {**BASE, "vehicle_type": "combustion", "ev_consumption": 20})
    await _set(hass, "sensor.kodiaq_km", 1010)
    await _refuel(hass, 30, 50)  # the first tank: the reference, not consumption
    await _refuel(hass, 60, 100)
    s = entry.runtime_data.summary()
    assert s.ev_share_pct is None and s.petrol_km == 1000 and s.petrol_consumption == 6.0
    share = er.async_get(hass).async_get("sensor.kodiaq_electric_share")
    assert share is not None and share.disabled
    hass.config_entries.async_update_entry(entry, options={"vehicle_type": "electric"})
    await hass.async_block_till_done()
    await _charge(hass, 180, total_cost=60)
    s = entry.runtime_data.summary()
    assert s.ev_share_pct == 100 and s.ev_km == 1000 and s.petrol_km == 0
    assert s.electric_consumption == 18.0 and s.petrol_consumption is None


async def test_public_charging_price(hass: HomeAssistant) -> None:
    await _setup(hass, {**BASE, "away_price": 0.6})
    assert (await _charge(hass, 10))["total_cost"] == 6.0
    assert (await _charge(hass, 10, location="home"))["total_cost"] == 3.0
    assert (await _charge(hass, 10, total_cost=2.5))["total_cost"] == 2.5


async def test_receipt_of_a_public_charge_without_amount(hass: HomeAssistant) -> None:
    asked: list[dict] = []

    async def ai(call: ServiceCall):
        asked.append(dict(call.data))
        return {"data": {"kind": "charge", "kwh": 20}}

    hass.services.async_register(
        "ai_task", "generate_data", ai, supports_response=SupportsResponse.ONLY
    )
    entry = await _setup(hass, {**BASE, "away_price": 15, "currency": "CZK"})
    await hass.services.async_call(
        DOMAIN, "scan_receipt", {"image": "media-source://x/y.jpg"}, blocking=True
    )
    assert entry.runtime_data.data["log"][-1]["total_cost"] == 300
    assert "CZK" in asked[0]["instructions"]
    assert asked[0]["structure"]["total_cost"]["selector"]["number"]["max"] == 50000
    assert structure("EUR")["price_per_unit"]["selector"]["number"]["max"] == 10


@pytest.mark.parametrize("currency", ["CZK", "GBP"])
async def test_currency_changes_units_only(hass: HomeAssistant, currency: str) -> None:
    entry = await _setup(hass)
    await _refuel(hass, 10, 17)
    hass.config_entries.async_update_entry(entry, options={"currency": currency})
    await hass.async_block_till_done()
    cost = hass.states.get("sensor.kodiaq_fuel_cost")
    assert cost.attributes["unit_of_measurement"] == currency and cost.state == "17.0"
    per100 = hass.states.get("sensor.kodiaq_cost_per_100_km")
    assert per100.attributes["unit_of_measurement"] == f"{currency}/100 km"


async def test_options_flow_offers_the_new_fields(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    r = await hass.config_entries.options.async_init(entry.entry_id)
    assert {"vehicle_type", "currency"} <= {str(k) for k in r["data_schema"].schema}
    base = {k: BASE[k] for k in ("name", "purchase_price", "extra_investment", "start_date")}
    r = await hass.config_entries.options.async_configure(
        r["flow_id"], {**base, "start_odometer": 10, "currency": "CZK"}
    )
    fields = {str(k) for k in r["data_schema"].schema}
    assert {"away_price", "ev_km_entity", "petrol_km_entity"} <= fields
    r = await hass.config_entries.options.async_configure(r["flow_id"], {"electricity_price": 6.5})
    r = await hass.config_entries.options.async_configure(
        r["flow_id"],
        {
            "ref_name": "Passat",
            "ref_fuel": "diesel",
            "ref_consumption": 6,
            "ref_fuel_price": 38.9,
            "old_car_sale_price": 250000,
        },
    )
    assert {"ref_repairs", "new_depreciation"} <= {str(k) for k in r["data_schema"].schema}


async def test_repairs_and_depreciation(hass: HomeAssistant) -> None:
    entry = await _setup(hass, {**BASE, "ref_repairs": 365, "new_depreciation": 730})
    s = entry.runtime_data.summary()
    assert s.fixed_cost_savings == round((265 + 500 + 700 + 365 - 930 - 730) * s.days / 365, 2)


async def test_home_assistant_in_german(hass: HomeAssistant, hass_ws_client) -> None:
    hass.config.language = "de"
    notify = async_mock_service(hass, "notify", "mobile_app_marius")
    entry = await _setup(hass)
    from custom_components.car_costs.devices import hub_of

    hub = hub_of(hass)
    hub.notify = ["mobile_app_marius"]
    request = await hub.async_create_request("", "", "10.0.0.1")
    await hass.async_block_till_done()
    assert request["name"] == "Handy"
    assert notify[0].data["title"] == "Autokosten"
    assert "möchte zugreifen" in notify[0].data["message"]
    assert [a["title"] for a in notify[0].data["data"]["actions"]] == ["Annehmen", "Ablehnen"]
    assert hass.data["frontend_panels"]["costi-auto"].sidebar_title == "Autokosten"
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": "car_costs/entries", "config_entry_id": entry.entry_id})
    result = (await ws.receive_json())["result"]
    assert (result["language"], result["currency"]) == ("de", "EUR")
    # the sidebar follows a change of Home Assistant's language; an unknown language is English
    await hass.config.async_update(language="fr")
    await hass.async_block_till_done()
    assert hass.data["frontend_panels"]["costi-auto"].sidebar_title == "Car Costs"


@pytest.mark.parametrize(("language", "name"), [("cs", "Náklady na auto"), ("fr", "Car Costs")])
async def test_phone_api_tells_the_language(
    hass: HomeAssistant, hass_client_no_auth, language: str, name: str
) -> None:
    hass.config.language = language
    await _setup(hass)
    client = await hass_client_no_auth()
    version = await (await client.get("/api/car_costs/app/version")).json()
    assert version["language"] == (language if language in LANGS else "en")
    manifest = await client.get("/car_costs_static/app/manifest.webmanifest")
    assert (await manifest.json(content_type=None))["name"] == name


def _keys(node: object, prefix: str = "") -> set[str]:
    if not isinstance(node, dict):
        return {prefix}
    return set().union(*(_keys(v, f"{prefix}.{k}") for k, v in node.items()))


def test_translations_are_complete() -> None:
    english = _keys(json.loads((ROOT / "strings.json").read_text(encoding="utf8")))
    for language in LANGS:
        path = ROOT / "translations" / f"{language}.json"
        assert _keys(json.loads(path.read_text(encoding="utf8"))) == english, language
        assert TEXTS[language].keys() == TEXTS["en"].keys(), language
