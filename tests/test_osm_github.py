"""0.5.1b3: OpenStreetMap from GitHub, not from Overpass at every opening.

One evening all the public Overpass instances were down at once (502, timeouts, "runtime error:
open64 … osm3s_osm_base") and Italy had no charging station on the map. Now a weekly workflow
publishes squares of 2° (tools/osm_export.py) and the integration downloads only the ones around
the map. fixtures/osm_tiles/ is the square of Vercelli made by the export from the recorded
Overpass answer of tests/fixtures/overpass/vercelli.json.
"""

from __future__ import annotations

import gzip
import hashlib
import importlib.util
import json
import re
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from homeassistant.core import HomeAssistant

from custom_components.car_costs import sources
from custom_components.car_costs.sources import osm
from custom_components.car_costs.sources.base import Answer, SourceError

from .conftest import ALL_PROVIDERS
from .test_car_costs import _setup
from .test_osm import MAIN, OTHER, VERCELLI, _fixture, _moved, _posts, _tracker, _where

TILES = Path(__file__).parent / "fixtures" / "osm_tiles"
INDEX = json.loads((TILES / "index.json").read_text("utf-8"))
SQUARE = (TILES / "tiles" / "n44_e008.geojson.gz").read_bytes()
EVERY = re.compile(re.escape(osm.DATA_URL) + ".*")

_spec = importlib.util.spec_from_file_location(
    "osm_export", Path(__file__).parents[1] / "tools" / "osm_export.py"
)
assert _spec and _spec.loader
export = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(export)


@pytest.fixture
def osm_on(monkeypatch):
    monkeypatch.setattr(osm, "BUSY_WAIT", 0)
    monkeypatch.setattr(
        sources, "PROVIDERS", tuple(p for p in ALL_PROVIDERS if p.id != "ladesaeulenregister")
    )


def _github(aioclient_mock, index: dict | None = None, square: bytes = SQUARE) -> None:
    aioclient_mock.get(osm.DATA_URL + "index.json", text=json.dumps(index or INDEX))
    aioclient_mock.get(osm.DATA_URL + "tiles/n44_e008.geojson.gz", content=square)


def _gets(aioclient_mock) -> list[str]:
    return [str(c[1]) for c in aioclient_mock.mock_calls if str(c[1]).startswith(osm.DATA_URL)]


# ----------------------------------------------------------------------- the export
def test_the_squares_are_named_as_the_integration_names_them() -> None:
    for lat, lon in [VERCELLI, (48.78, 9.18), (40.4, -3.7), (-0.5, -0.5), (64.1, -21.9)]:
        assert export.tile_name(lat, lon) == osm.tile_name(lat, lon)
    assert osm.tile_name(*VERCELLI) == "n44_e008"
    assert export.tile_box("n44_e008") == (44, 8, 46, 10)
    assert export.tile_box("n38_w010") == (38, -10, 40, -8)
    assert export.tiles_of_box(44, 8, 48, 12) == ["n44_e008", "n44_e010", "n46_e008", "n46_e010"]


def test_only_the_tags_the_app_reads() -> None:
    element = {
        "type": "way",
        "id": 7,
        "center": {"lat": 45.3, "lon": 8.4},
        "tags": {
            "amenity": "charging_station",
            "socket:type2": "2",
            "socket:type2:output": "22 kW",
            "operator": "Esempio",
            "phone": "+39 000",
            "website": "https://example.org",
            "description": "a long text",
        },
    }
    found = export.feature(element)
    assert found["id"] == "way/7" and found["geometry"]["coordinates"] == [8.4, 45.3]
    assert set(found["properties"]) == {
        "amenity",
        "socket:type2",
        "socket:type2:output",
        "operator",
    }
    assert export.feature({"type": "node", "id": 1, "tags": {"amenity": "fuel"}}) is None


def test_the_square_of_vercelli_says_where_it_comes_from() -> None:
    data = json.loads(gzip.decompress(SQUARE))
    assert data["attribution"] == "© OpenStreetMap contributors" and data["license"] == "ODbL-1.0"
    assert data["tile"] == "n44_e008" and len(data["features"]) == 32
    assert hashlib.sha256(SQUARE).hexdigest() == INDEX["tiles"]["n44_e008"]["sha256"]
    # read by the integration as an Overpass answer: the same stations
    from_square = osm.parse(osm.elements_of(data))
    from_overpass = osm.parse(_fixture("vercelli.json")["elements"])
    assert {c["id"] for c in from_square[0]} == {c["id"] for c in from_overpass[0]}
    assert len(from_square[0]) == 12 and len(from_square[1]) == 19


class _Asker:
    """Overpass as the test says: a box answers, or fails the first times."""

    def __init__(self, failing: dict[tuple, int] | None = None, always: set | None = None):
        self.failing = dict(failing or {})
        self.always = always or set()
        self.asked: list[tuple] = []

    def ask(self, body: str) -> list:
        box = tuple(int(float(v)) for v in re.search(r"\(([-\d.,]+)\)", body)[1].split(","))
        self.asked.append(box)
        if box in self.always or self.failing.get(box, 0) > 0:
            self.failing[box] = self.failing.get(box, 0) - 1
            raise export.Failed("HTTP 502")
        if box[:2] == (44, 8):  # the box with Vercelli in it
            return _fixture("vercelli.json")["elements"]
        return []


def test_a_box_that_fails_is_asked_again_and_then_in_squares(tmp_path) -> None:
    area = (44, 8, 48, 12)
    asker = _Asker(always={(44, 8, 48, 12)})
    index = export.run(tmp_path, area, asker, rounds=2, round_wait=0)
    # the 4° box failed, then its four squares of 2° were asked one by one
    assert asker.asked == [(44, 8, 48, 12), (44, 8, 46, 10), (44, 10, 46, 12), (46, 8, 48, 10),
                           (46, 10, 48, 12)]  # fmt: skip
    assert index["failed"] == [] and index["tiles"]["n44_e008"]["chargers"] == 13
    assert (tmp_path / "tiles" / "n44_e008.geojson.gz").exists()
    assert not (tmp_path / "tiles" / "n46_e010.geojson.gz").exists()  # empty: no file
    assert index["tiles"]["n46_e010"] == {
        "updated": index["generated"],
        "chargers": 0,
        "fuel": 0,
        "bytes": 0,
        "sha256": None,
    }
    assert index["attribution"] == "© OpenStreetMap contributors"


def test_what_failed_keeps_last_weeks_file_and_is_asked_the_next_night(tmp_path) -> None:
    area = (44, 8, 46, 10)
    monday = datetime(2026, 12, 7, 2, 17, tzinfo=UTC)
    first = export.run(tmp_path, area, _Asker(), rounds=1, now=monday)
    before = (tmp_path / "tiles" / "n44_e008.geojson.gz").read_bytes()
    # next Monday the instances are down: last week's file stays, the square is "failed"
    later = monday + timedelta(days=7)
    down = export.run(tmp_path, area, _Asker(always={area}), rounds=2, round_wait=0, now=later)
    assert down["failed"] == ["n44_e008"]
    assert (tmp_path / "tiles" / "n44_e008.geojson.gz").read_bytes() == before
    assert down["tiles"]["n44_e008"] == first["tiles"]["n44_e008"]
    # the night after, only what failed is asked
    asker = _Asker()
    again = export.run(tmp_path, (44, 8, 48, 12), asker, rounds=1, now=later + timedelta(days=1))
    assert asker.asked == [(44, 8, 46, 10)] and again["failed"] == []
    # and then nothing until the week is over
    asker = _Asker()
    export.run(tmp_path, area, asker, rounds=1, now=later + timedelta(days=2))
    assert asker.asked == []


def test_the_same_data_gives_the_same_file(tmp_path) -> None:
    one = export.collection("n44_e008", [], "2026-12-07T02:30:00+00:00")
    two = export.collection("n44_e008", [], "2026-12-07T02:30:00+00:00")
    assert one == two  # no time in the gzip header: nothing to publish when nothing changed


# ---------------------------------------------------------------- the integration
async def test_vercelli_from_github_with_overpass_down(
    hass: HomeAssistant, aioclient_mock, osm_on
) -> None:
    _github(aioclient_mock)
    for url in (MAIN, OTHER):
        aioclient_mock.post(url, status=502)
    found, used, errors, *_ = await sources.around(_tracker(hass), "charger", *VERCELLI, 10)
    assert len(found) == 12 and "openstreetmap" in used and not errors
    fuel, used, errors, *_ = await sources.around(_tracker(hass), "fuel", *VERCELLI, 10)
    assert len(fuel) == 19 and "openstreetmap_fuel" in used
    assert _posts(aioclient_mock) == []  # Overpass not asked
    assert _gets(aioclient_mock) == [
        osm.DATA_URL + "index.json",
        osm.DATA_URL + "tiles/n44_e008.geojson.gz",
    ]  # one square for both kinds


async def test_mimit_prices_on_the_squares_without_doubles(
    hass: HomeAssistant, hass_client, aioclient_mock, monkeypatch, osm_on
) -> None:
    hass.config.latitude, hass.config.longitude = VERCELLI
    pumps = [e for e in _fixture("vercelli.json")["elements"] if e["tags"]["amenity"] == "fuel"]
    priced = [
        {
            "id": f"it{n}",
            "name": pump["tags"].get("brand") or "Pompe Bianche",
            "address": "Via Esempio 1, Vercelli",
            "lat": _moved(*_where(pump), 60 + 5 * n, -40)[0],
            "lon": _moved(*_where(pump), 60 + 5 * n, -40)[1],
            "open": None,
            "prices": {"e5": 1.799 + n / 1000, "diesel": 1.699},
            "source": "mimit",
        }
        for n, pump in enumerate(pumps[:12])
    ]

    async def mimit(tracker, lat, lon, radius, force):
        return Answer(priced, "2026-12-06T08:00:00+01:00")

    monkeypatch.setattr(
        sources,
        "PROVIDERS",
        tuple(replace(p, around=mimit) if p.id == "mimit" else p for p in sources.PROVIDERS),
    )
    _github(aioclient_mock)
    entry = await _setup(hass)
    client = await hass_client()
    url = f"/api/car_costs/map?config_entry_id={entry.entry_id}&radius=5&center=home"
    body = await (await client.get(url)).json()
    assert len(body["chargers"]) == 12
    fuel = body["fuel"]
    assert len(fuel) == 19  # 12 with MIMIT's prices, 7 only OpenStreetMap knows: none twice
    assert sum(1 for f in fuel if f["provider"] == "mimit") == 12
    assert not [e for e in body["errors"] if "osm" in e or "failed" in e]
    assert _posts(aioclient_mock) == []


async def test_kept_a_week_and_a_newer_square_in_the_background(
    hass: HomeAssistant, aioclient_mock, freezer, osm_on
) -> None:
    _github(aioclient_mock)
    await sources.around(_tracker(hass), "charger", *VERCELLI, 10)
    await sources.around(_tracker(hass), "charger", *VERCELLI, 25)
    assert len(_gets(aioclient_mock)) == 2  # the second opening: nothing downloaded
    # a week later the index has a new square: the kept one is shown at once, the new one is
    # downloaded in the background
    freezer.tick(timedelta(days=8))
    aioclient_mock.clear_requests()
    data = json.loads(gzip.decompress(SQUARE))
    data["features"] = data["features"][:5]
    newer = gzip.compress(json.dumps(data).encode(), mtime=0)
    index = json.loads(json.dumps(INDEX))
    index["tiles"]["n44_e008"]["sha256"] = hashlib.sha256(newer).hexdigest()
    _github(aioclient_mock, index, newer)
    found, *_ = await osm.state(hass).around(*VERCELLI, 10)
    assert len(found) == 12  # last week's, without waiting
    await hass.async_block_till_done()
    assert osm.DATA_URL + "tiles/n44_e008.geojson.gz" in _gets(aioclient_mock)
    found, *_ = await sources.around(_tracker(hass), "charger", *VERCELLI, 10)
    assert len(found) < 12  # the newer square
    assert _posts(aioclient_mock) == []


async def test_github_down_overpass_is_the_last_resort(
    hass: HomeAssistant, aioclient_mock, osm_on
) -> None:
    aioclient_mock.get(EVERY, status=503)
    aioclient_mock.post(MAIN, json=_fixture("vercelli.json"))
    found, _used, errors, *_ = await sources.around(_tracker(hass), "charger", *VERCELLI, 10)
    assert len(found) == 12 and not errors
    assert len(_posts(aioclient_mock)) == 1


async def test_a_square_not_as_the_index_says_is_not_used(
    hass: HomeAssistant, aioclient_mock, osm_on
) -> None:
    _github(aioclient_mock, square=gzip.compress(b'{"features": []}'))
    aioclient_mock.post(MAIN, json=_fixture("vercelli.json"))
    found, *_ = await sources.around(_tracker(hass), "charger", *VERCELLI, 10)
    assert len(found) == 12 and len(_posts(aioclient_mock)) == 1  # Overpass instead


async def test_a_square_that_failed_in_the_export_is_asked_to_overpass(
    hass: HomeAssistant, aioclient_mock, osm_on
) -> None:
    _github(aioclient_mock)  # n46_e008 is in the index's "failed"
    aioclient_mock.post(MAIN, json={"elements": []})
    await sources.around(_tracker(hass), "charger", 46.5, 8.9, 5)
    assert len(_posts(aioclient_mock)) == 1


async def test_a_square_with_nothing_is_not_downloaded(
    hass: HomeAssistant, aioclient_mock, osm_on
) -> None:
    _github(aioclient_mock)
    found, *_ = await osm.state(hass).around(44.6, 10.6, 5)
    assert found == [] and _gets(aioclient_mock) == [osm.DATA_URL + "index.json"]
    assert _posts(aioclient_mock) == []


async def test_both_down_the_map_says_so_and_asks_again(
    hass: HomeAssistant, aioclient_mock, osm_on
) -> None:
    aioclient_mock.get(EVERY, status=404)
    for url in (MAIN, OTHER):
        aioclient_mock.post(url, status=502)
    found, _used, errors, *_ = await sources.around(_tracker(hass), "charger", 52.5, 21.0, 10)
    assert found == [] and "osm_unavailable" in errors and "chargers_failed" not in errors
    _found, _used, errors, *_ = await sources.around(_tracker(hass), "fuel", 52.5, 21.0, 10)
    assert "osm_fuel_unavailable" in errors


async def test_github_is_not_asked_again_at_once_after_it_failed(
    hass: HomeAssistant, aioclient_mock, freezer, osm_on
) -> None:
    aioclient_mock.get(EVERY, status=500)
    aioclient_mock.post(MAIN, json=_fixture("vercelli.json"))
    here = osm.state(hass)
    await here.around(*VERCELLI, 10)
    await here.tiles.need(["n44_e008"])
    assert len(_gets(aioclient_mock)) == 1
    freezer.tick(timedelta(seconds=osm.INDEX_AFTER_FAILURE + 1))
    assert await here.tiles.need(["n44_e008"]) is None
    assert len(_gets(aioclient_mock)) == 2


def test_a_square_that_is_not_one() -> None:
    with pytest.raises(SourceError):
        osm.elements_of({"type": "nonsense"})
    odd = {"features": [{"id": "node/1"}, {"id": "x", "geometry": {"coordinates": [8, 45]}}]}
    assert osm.elements_of(odd) == []
