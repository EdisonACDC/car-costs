"""Behaviour tests for multi-currency and hybrid/PHEV support."""

import json
import re
from pathlib import Path
from types import SimpleNamespace

from custom_components.car_costs import config_flow, overview
from custom_components.car_costs.const import (
    CONF_CURRENCY,
    CURRENCIES,
    CURRENCY_SYMBOLS,
    DEFAULT_CURRENCY,
    DEFAULTS,
)
from custom_components.car_costs.receipt import STRUCTURE
from custom_components.car_costs.sensor import SENSORS, _apply_currency
from custom_components.car_costs.tracker import Summary, charge_price

CC = Path(__file__).resolve().parents[1] / "custom_components" / "car_costs"


def test_existing_installations_keep_eur():
    """Upstream default is EUR; no stored currency must silently switch units."""
    assert DEFAULT_CURRENCY == "EUR"
    assert DEFAULTS[CONF_CURRENCY] == "EUR"
    assert set(CURRENCIES) >= {"EUR", "CZK", "GBP"}
    assert set(CURRENCY_SYMBOLS) >= set(CURRENCIES)


def test_sensor_units_follow_selected_currency():
    for desc in SENSORS:
        assert "CZK" not in (desc.native_unit_of_measurement or "")
    money = [d for d in SENSORS if d.device_class == "monetary"]
    assert money

    for desc in money:
        assert _apply_currency(desc, "EUR").native_unit_of_measurement == "EUR"
        assert _apply_currency(desc, "CZK").native_unit_of_measurement == "CZK"
    per100 = [
        d for d in SENSORS if "{currency}/100 km" in (d.native_unit_of_measurement or "")
    ]
    assert per100
    for desc in per100:
        assert _apply_currency(desc, "GBP").native_unit_of_measurement == "GBP/100 km"
    # Non-monetary units are untouched.
    distance = next(d for d in SENSORS if d.key == "km_driven")
    assert _apply_currency(distance, "CZK") is distance


def test_config_flow_currency_symbols_are_not_shared():
    assert not hasattr(config_flow, "SYMBOL")
    assert config_flow._sym({CONF_CURRENCY: "CZK"}) == CURRENCY_SYMBOLS["CZK"]
    assert config_flow._sym({}) == "€"
    czk = config_flow._price({CONF_CURRENCY: "CZK"}, "/L", 100, 0.001).config
    eur = config_flow._price({CONF_CURRENCY: "EUR"}, "/L", 100, 0.001).config
    gbp = config_flow._amount({CONF_CURRENCY: "GBP"}).config
    assert czk["unit_of_measurement"].startswith("K")
    assert eur["unit_of_measurement"].startswith("€")
    assert gbp["unit_of_measurement"] == "£"
    assert config_flow._sym({CONF_CURRENCY: "EUR"}) == "€"  # no leftover state


def test_overview_currency_defaults_to_eur():
    summary = Summary(
        days=1, km_driven=0, fuel_liters=0, fuel_cost=0, electricity_kwh=0,
        electricity_cost=0, home_kwh=0, energy_cost=0, cost_per_100km=None,
        avg_fuel_consumption=None, reference_cost=0, reference_cost_per_100km=None,
        energy_savings=0, fixed_cost_savings=0, total_savings=0, investment=0,
        amortization=None, break_even_date=None, savings_per_month=None,
    )
    tracker = SimpleNamespace(
        opt=lambda key: None,
        electricity_price=0.32,
        ref_fuel_price=1.65,
        summary=lambda: summary,
        recent=lambda limit: [],
        entry=SimpleNamespace(entry_id="entry1", title="Kodiaq"),
    )
    assert overview(tracker)["currency"] == "EUR"
    assert overview(tracker)["summary"]["vehicle_type"] == "ICE"
    assert overview(tracker)["summary"]["away_cost"] == 0.0
    tracker.opt = lambda key: {"currency": "CZK"}.get(key)
    assert overview(tracker)["currency"] == "CZK"


def test_charge_price_use_away_price_only_when_set():
    assert charge_price(0.32, 0.0, "public") == 0.32
    assert charge_price(0.32, 6.0, "public") == 6.0
    assert charge_price(0.32, 6.0, "home") == 0.32


def test_receipt_price_limit_allows_other_currencies():
    price = STRUCTURE["price_per_unit"]["selector"]["number"]
    assert price["max"] >= 100  # CZK per litre is around 35-40


def test_translations_have_same_keys():
    def keys(data):
        return (
            {k for sec in ("config", "options") for k in data.get(sec, {}).get("step", {})}
            | set(data.get("entity", {}).get("sensor", {}))
            | set(data.get("selector", {}))
        )

    base = json.loads((CC / "strings.json").read_text(encoding="utf-8"))
    expected = keys(base)
    assert expected
    for path in sorted((CC / "translations").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        assert keys(data) == expected, path.name


def test_card_renders_hybrid_tiles_once():
    src = (CC / "frontend" / "car-costs-card.js").read_text(encoding="utf-8")
    for key in ("evShare", "petrolOnly", "evUse", "fuelPer100", "elPer100"):
        assert len(re.findall(rf"(?<![A-Za-z]){key}:", src)) == 4  # it / en / de / cs
        assert src.count(f"t.{key}") == 1  # rendered once


def test_frontend_versions_come_from_one_source():
    """Cache-busting version lives only in version.js and matches manifest.json."""
    manifest = json.loads((CC / "manifest.json").read_text(encoding="utf-8"))
    version = (CC / "frontend" / "version.js").read_text(encoding="utf-8")
    match = re.search(r'self\.CAR_COSTS_VERSION\s*=\s*"([^"]+)"', version)
    assert match and match.group(1) == manifest["version"]

    card = (CC / "frontend" / "car-costs-card.js").read_text(encoding="utf-8")
    app = (CC / "frontend" / "app" / "app.js").read_text(encoding="utf-8")
    sw = (CC / "frontend" / "app" / "sw.js").read_text(encoding="utf-8")
    assert 'import "./version.js";' in card
    assert 'import "./version.js";' in app
    assert 'importScripts("version.js");' in sw
    assert "0.2.2" not in card + app + sw  # no duplicated literals left


def test_frontend_supports_czech():
    """The new Czech translation is usable in both the card and the web app."""
    card = (CC / "frontend" / "car-costs-card.js").read_text(encoding="utf-8")
    app = (CC / "frontend" / "app" / "app.js").read_text(encoding="utf-8")
    assert re.search(r"\n  cs: \{", card)
    assert re.search(r"\n  cs: \{", app)
    assert '"en", "it", "de", "cs"' in app
