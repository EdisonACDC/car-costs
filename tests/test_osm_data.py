"""0.5.2b1: the squares of the map from the repository EdisonACDC/car-costs-data.

Its weekly workflow takes the stations of Europe from Geofabrik's extracts, adds the Open Charge
Map points under CC BY 4.0 and publishes squares of 2° with index.json in its release "data".
In a repository of its own, so that HACS never offers a release of data as a version of the
integration: here there is no workflow of data and no release that is not a version.
fixtures/osm_tiles_ocm/ is a square made by that export from made-up stations and points.
"""

from __future__ import annotations

import json
from pathlib import Path

from homeassistant.core import HomeAssistant

from custom_components.car_costs import sources
from custom_components.car_costs.const import CONF_OCM_KEY
from custom_components.car_costs.sources import osm

from .conftest import ALL_PROVIDERS
from .test_osm import VERCELLI, _tracker

ROOT = Path(__file__).parents[1]
TILES = Path(__file__).parent / "fixtures" / "osm_tiles_ocm"
DEMO_KEY = "demo-ocm-key-0000-not-real"


def test_the_data_comes_from_car_costs_data() -> None:
    assert osm.DATA_URL == "https://github.com/EdisonACDC/car-costs-data/releases/download/data/"
    for flow in (ROOT / ".github" / "workflows").glob("*.yml"):
        text = flow.read_text("utf-8")
        assert "geofabrik" not in text.lower() and "OCM_API_KEY" not in text, flow.name
        assert "gh release create" not in text, flow.name  # only release.yml's zip, on a version
    assert not (ROOT / "tools" / "osm_export.py").exists()


def test_the_square_says_its_licences() -> None:
    index = json.loads((TILES / "index.json").read_text("utf-8"))
    assert index["format"] == osm.FORMAT and index["license"] == "ODbL-1.0"
    assert index["ocm"]["license"] == "CC-BY-4.0"


async def test_open_charge_map_from_the_squares_without_a_key(
    hass: HomeAssistant, aioclient_mock, monkeypatch
) -> None:
    index = json.loads((TILES / "index.json").read_text("utf-8"))
    square = (TILES / "n44_e008.geojson.gz").read_bytes()
    aioclient_mock.get(osm.DATA_URL + "index.json", text=json.dumps(index))
    aioclient_mock.get(osm.DATA_URL + "n44_e008.geojson.gz", content=square)
    kept = tuple(p for p in ALL_PROVIDERS if p.id != "ladesaeulenregister")
    monkeypatch.setattr(sources, "PROVIDERS", kept)
    found, used, errors, *_ = await sources.around(_tracker(hass), "charger", *VERCELLI, 10)
    by_source = {c["provider"]: c for c in found}
    assert set(used) == {"openchargemap_data", "openstreetmap"} and not errors
    point = by_source["openchargemap_data"]
    assert point["name"] == "Colonnina Demo 1" and point["dc_kw"] == 50
    assert "CC BY 4.0" in point["credit"]
    provider = next(p for p in sources.status(_tracker(hass)) if p["id"] == "openchargemap_data")
    assert provider["license"] == "CC BY 4.0" and provider["key"] is False


async def test_with_a_key_of_ones_own_open_charge_map_itself(
    hass: HomeAssistant, monkeypatch
) -> None:
    asked: list[str] = []

    async def ask(tracker, provider, lat, lon, radius, force):
        asked.append(provider.id)
        return sources.Answer([])

    kept = tuple(p for p in ALL_PROVIDERS if p.id != "ladesaeulenregister")
    monkeypatch.setattr(sources, "PROVIDERS", kept)
    monkeypatch.setattr(sources, "_ask", ask)
    tracker = _tracker(hass)
    tracker.opt = {CONF_OCM_KEY: DEMO_KEY}.get
    await sources.around(tracker, "charger", *VERCELLI, 10)
    assert "openchargemap" in asked and "openchargemap_data" not in asked
    tracker.opt = {}.get
    asked.clear()
    await sources.around(tracker, "charger", *VERCELLI, 10)
    assert "openchargemap_data" in asked and "openchargemap" not in asked
