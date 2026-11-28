"""Tests for the multi-currency patches."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CC = ROOT / "custom_components" / "car_costs"


def test_sensor_apply_currency_exists():
    src = (CC / "sensor.py").read_text(encoding="utf-8")
    assert "def _apply_currency(desc: CarCostSensorDescription, currency: str)" in src
    assert "replace(" in src
    assert "CONF_CURRENCY" in src


def test_config_flow_currency_selector():
    src = (CC / "config_flow.py").read_text(encoding="utf-8")
    assert "CONF_CURRENCY" in src
    assert "CURRENCIES" in src
    assert "SelectSelector" in src
    assert "_number(f\"{SYMBOL}/kWh\", 100, 0.001)" in src


def test_translations_neutral():
    for name in ["strings.json", "translations/en.json", "translations/de.json", "translations/it.json"]:
        text = (CC / name).read_text(encoding="utf-8").lower()
        assert "euro" not in text
