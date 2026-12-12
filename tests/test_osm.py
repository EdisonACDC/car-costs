"""0.5.1 b1: OpenStreetMap (Overpass) as the base of the map, everywhere and without any key.

The answers in fixtures/overpass are recorded from overpass-api.de (public places, cut to the
tags read here); the prices of MIMIT and the stations of MobiData are made up around them.
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.car_costs import sources
from custom_components.car_costs.sources import osm
from custom_components.car_costs.sources.base import Answer, SourceError, km
from custom_components.car_costs.sources.countries import RINGS, country_of

from .conftest import ALL_PROVIDERS
from .test_car_costs import BASE, _setup

FIXTURES = Path(__file__).parent / "fixtures" / "overpass"
VERCELLI = (45.32, 8.42)
STUTTGART = (48.78, 9.18)
SALZBURG = (47.8, 13.05)
MAIN, OTHER = osm.INSTANCES


def _fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text("utf-8"))


def _where(element: dict) -> tuple[float, float]:
    centre = element.get("center") or element
    return centre["lat"], centre["lon"]


def _moved(lat: float, lon: float, metres_north: float, metres_east: float) -> tuple[float, float]:
    return (
        lat + metres_north / 111195,
        lon + metres_east / (111195 * math.cos(math.radians(lat))),
    )


@pytest.fixture
def with_osm(monkeypatch, aioclient_mock):
    """The sources as they are, OpenStreetMap included (the German register is a download).
    The squares of GitHub (0.5.1b3) are not there: these tests are about Overpass."""
    aioclient_mock.get(re.compile(re.escape(osm.DATA_URL) + ".*"), status=404)
    monkeypatch.setattr(osm, "BUSY_WAIT", 0)
    monkeypatch.setattr(
        sources, "PROVIDERS", tuple(p for p in ALL_PROVIDERS if p.id != "ladesaeulenregister")
    )


def _replace(monkeypatch, **arounds) -> None:
    """Some sources answer as the test says."""
    monkeypatch.setattr(
        sources,
        "PROVIDERS",
        tuple(
            replace(p, around=arounds[p.id]) if p.id in arounds else p for p in sources.PROVIDERS
        ),
    )


def _tracker(hass: HomeAssistant, **options) -> SimpleNamespace:
    return SimpleNamespace(hass=hass, opt=options.get)


def _posts(aioclient_mock) -> list:
    return [c for c in aioclient_mock.mock_calls if "interpreter" in str(c[1])]


# ------------------------------------------------------------------------ reading
def test_vercelli_is_read() -> None:
    chargers, fuel = osm.parse(_fixture("vercelli.json")["elements"])
    assert len(fuel) == 19
    assert len(chargers) == 12  # the e-bike station is not one for the car
    assert not any("Bike" in (c["name"] or "") for c in chargers)
    becharge = next(c for c in chargers if (c["operator"] or "").startswith("Be Charge"))
    assert becharge["plugs"] == [{"type": "Type 2", "kw": 22, "dc": False, "count": 2}]
    assert becharge["ac_kw"] == 22 and becharge["total"] == 4
    assert becharge["country"] == "IT" and becharge["source"] == "openstreetmap"
    assert becharge["credit"] == "© OpenStreetMap contributors, ODbL"
    irengo = next(c for c in chargers if c["hours"] == "24/7")
    assert irengo["plugs"][0]["type"] == "Type 2" and irengo["plugs"][0]["kw"] is None
    tamoil = next(f for f in fuel if f["name"] == "Tamoil" and "lpg" in f["grades"])
    assert tamoil["prices"] == {} and set(tamoil["grades"]) == {"e5", "diesel", "lpg"}
    assert "Tangenziale Sud" in tamoil["address"]


def test_germany_sockets_access_and_power() -> None:
    chargers, _fuel = osm.parse(_fixture("germany.json")["elements"])
    fast = [c for c in chargers if c["dc_kw"] == 300]
    assert fast and all(c["customers"] for c in fast)  # access=customers: kept, and said
    triple = next(c for c in chargers if c["dc_kw"] == 50)
    kinds = {p["type"] for p in triple["plugs"]}
    assert kinds == {"CCS", "CHAdeMO", "Type 2"} and triple["ac_kw"] == 43


@pytest.mark.parametrize(
    ("said", "kw"),
    [("22 kW", 22), ("22", 22), ("50kW;150 kW", 150), ("11000 W", 11), ("3,7 kW", 3.7), ("", 0)],
)
def test_power_as_mappers_write_it(said, kw) -> None:
    assert osm._kw(said) == kw


def test_private_stations_are_left_out() -> None:
    node = {"type": "node", "id": 1, "lat": 45.0, "lon": 8.0}
    for access in ("private", "no", "employees"):
        tags = {"amenity": "charging_station", "access": access, "socket:type2": "2"}
        assert osm.parse_charger({**node, "tags": tags}) is None
    tags = {"amenity": "charging_station", "socket:type2": "1", "motorcar": "no"}
    assert osm.parse_charger({**node, "tags": tags}) is None


def test_one_query_at_most_25_km() -> None:
    assert osm.cells_around(*VERCELLI, 50) == osm.cells_around(*VERCELLI, 25)
    body, covered = osm.query(osm.cells_around(*VERCELLI, 25))
    assert body.startswith("[out:json][timeout:8];")
    assert '"amenity"="charging_station"' in body and '"amenity"="fuel"' in body
    assert body.count("(45.0,8.1,45.6,8.8)") == 2 and len(covered) == 6 * 7


# --------------------------------------------------------- Vercelli: no key anywhere
async def test_vercelli_chargers_and_mimit_prices(
    hass: HomeAssistant, hass_client, aioclient_mock, monkeypatch, with_osm
) -> None:
    hass.config.latitude, hass.config.longitude = VERCELLI
    elements = _fixture("vercelli.json")["elements"]
    pumps = [e for e in elements if e["tags"]["amenity"] == "fuel"][:12]
    priced = []
    for n, pump in enumerate(pumps):  # MIMIT's positions are a little off OpenStreetMap's
        lat, lon = _moved(*_where(pump), 60 + 5 * n, -40)
        priced.append(
            {
                "id": f"it{n}",
                "name": pump["tags"].get("brand") or "Pompe Bianche",
                "address": "Via Esempio 1, Vercelli",
                "lat": lat,
                "lon": lon,
                "open": None,
                "prices": {"e5": 1.799 + n / 1000, "diesel": 1.699},
                "source": "mimit",
            }
        )

    async def mimit(tracker, lat, lon, radius, force):
        return Answer(priced, "2026-12-06T08:00:00+01:00")

    _replace(monkeypatch, mimit=mimit)
    aioclient_mock.post(MAIN, json=_fixture("vercelli.json"))
    entry = await _setup(hass)  # no key of any kind
    client = await hass_client()
    url = f"/api/car_costs/map?config_entry_id={entry.entry_id}&radius=5&center=home"
    body = await (await client.get(url)).json()

    chargers = body["chargers"]
    assert len(chargers) == 12 and {c["provider"] for c in chargers} == {"openstreetmap"}
    becharge = next(c for c in chargers if c["ac_kw"] == 22)
    assert becharge["plugs"][0]["type"] == "Type 2" and becharge["fit"] is True
    assert becharge["kw_car"] == 11  # the car takes 11 kW AC
    assert "chargers_need_key" not in body["errors"]
    fuel = body["fuel"]
    assert len(fuel) == 19  # 12 with MIMIT's prices, 7 only OpenStreetMap knows
    assert sum(1 for f in fuel if f["provider"] == "mimit") == 12
    assert all(f["prices"]["e5"] for f in fuel if f["provider"] == "mimit")
    assert {"mimit", "openstreetmap", "openstreetmap_fuel"} <= set(body["sources"])
    assert body["updated"]["fuel"] == "2026-12-06T08:00:00+01:00"  # MIMIT's, not Overpass's
    assert len(_posts(aioclient_mock)) == 1  # one query for both kinds
    italy = next(row for row in body["coverage"] if row["country"] == "IT")
    assert [s["id"] for s in italy["fuel_prices"]] == ["mimit"]
    assert italy["charger_prices"] == []


async def test_politely(hass: HomeAssistant, aioclient_mock, with_osm) -> None:
    aioclient_mock.post(MAIN, json=_fixture("vercelli.json"))
    await sources.around(_tracker(hass), "charger", *VERCELLI, 10)
    (_method, url, data, headers) = _posts(aioclient_mock)[0]
    assert url.human_repr() == MAIN
    assert (
        headers["User-Agent"].startswith("CarCosts/")
        and "github.com/EdisonACDC" in (headers["User-Agent"])
    )
    assert "[timeout:8]" in data["data"]


# ---------------------------------------------------------- the same station twice
async def test_germany_no_doubles(
    hass: HomeAssistant, aioclient_mock, monkeypatch, with_osm
) -> None:
    elements = _fixture("germany.json")["elements"]
    chargers, _fuel = osm.parse(elements)
    own = []
    for n, station in enumerate(chargers[:10]):  # MobiData has them, 20 m off, without plugs
        lat, lon = _moved(station["lat"], station["lon"], 20, 0)
        own.append(
            {
                "id": f"mb{n}",
                "name": "EnBW",
                "operator": "EnBW mobility+ AG & Co. KG",
                "address": "",
                "lat": lat,
                "lon": lon,
                "total": None,
                "free": 1,
                "price": 0.59,
                "extra_fees": False,
                "price_text": None,
                "ac_kw": None,
                "dc_kw": None,
                "plugs": [],
                "source": "mobidata",
            }
        )
    # and another company's station right next to one of them: two stations
    lat, lon = _moved(chargers[0]["lat"], chargers[0]["lon"], 0, 25)
    own.append({**own[0], "id": "tesla", "name": "Tesla", "operator": "Tesla Germany GmbH",
                "lat": lat, "lon": lon})  # fmt: skip

    async def mobidata(tracker, lat, lon, radius, force):
        return Answer(own, "2026-12-06T10:00:00+01:00")

    _replace(monkeypatch, mobidata=mobidata)
    aioclient_mock.post(MAIN, json=_fixture("germany.json"))
    found, used, errors, *_ = await sources.around(_tracker(hass), "charger", *STUTTGART, 5)
    assert used == ["mobidata", "openstreetmap"] and not errors
    for a in found:  # nothing twice: no two stations of one company within 40 m
        for b in found:
            if a is not b and a["provider"] != b["provider"]:
                close = km((a["lat"], a["lon"]), b["lat"], b["lon"]) <= 0.04
                assert not (close and "enbw" in str(a["operator"]).lower() and
                            "enbw" in str(b["operator"]).lower()), (a["id"], b["id"])  # fmt: skip
    first = next(c for c in found if c["id"] == "mb0")
    assert first["price"] == 0.59 and first["plugs"]  # the price of MobiData, the plugs of OSM
    assert first["total"] == chargers[0]["total"]
    assert any(c["id"] == "tesla" for c in found)
    assert not any(c["id"] == chargers[0]["id"] for c in found)


# ----------------------------------------------------- every country, without keys
CAPITALS = {
    "DE": (52.52, 13.40),
    "IT": (41.90, 12.50),
    "FR": (48.86, 2.35),
    "ES": (40.42, -3.70),
    "PT": (38.72, -9.14),
    "NL": (52.37, 4.90),
    "BE": (50.85, 4.35),
    "LU": (49.61, 6.13),
    "CH": (46.95, 7.45),
    "AT": (48.21, 16.37),
    "CZ": (50.08, 14.43),
    "PL": (52.23, 21.01),
    "DK": (55.68, 12.57),
    "SI": (46.05, 14.51),
    "FI": (60.17, 24.94),
}


async def test_every_country_has_chargers_without_keys(
    hass: HomeAssistant, monkeypatch, with_osm
) -> None:
    assert set(CAPITALS) == set(RINGS)

    async def unreachable(tracker, lat, lon, radius, force):
        raise SourceError("down")

    _replace(monkeypatch, **{p.id: unreachable for p in sources.PROVIDERS if p.countries})

    here: list[tuple[float, float]] = []

    async def fetch(self, body):
        point = {"amenity": "charging_station", "socket:type2": "2", "socket:type2:output": "22"}
        lat, lon = _moved(*here[-1], 300, 300)
        return [{"type": "node", "id": len(here), "lat": lat, "lon": lon, "tags": point}], False

    monkeypatch.setattr(osm._Osm, "fetch", fetch)
    for country, (lat, lon) in CAPITALS.items():
        assert country_of(lat, lon) == country
        here.append((lat, lon))
        found, used, errors, *_ = await sources.around(_tracker(hass), "charger", lat, lon, 25)
        assert found and "openstreetmap" in used, country
        assert "chargers_need_key" not in errors and "chargers_off" not in errors, country


# ------------------------------------------------------------------- the cache
async def test_second_time_from_the_cache(
    hass: HomeAssistant, aioclient_mock, hass_storage, freezer, with_osm
) -> None:
    aioclient_mock.post(MAIN, json=_fixture("vercelli.json"))
    first, *_ = await sources.around(_tracker(hass), "charger", *VERCELLI, 10)
    again, *_ = await sources.around(_tracker(hass), "fuel", *VERCELLI, 10)
    third, *_ = await sources.around(_tracker(hass), "charger", *VERCELLI, 5)
    assert first and again and third
    assert len(_posts(aioclient_mock)) == 1  # the second opening: 0 queries
    freezer.tick(timedelta(seconds=osm.SAVE_DELAY + 1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass_storage[osm.STORE_KEY]["data"]["cells"]  # for every phone, and the restart
    hass.data.pop(osm._STATE)  # Home Assistant restarted
    after, *_ = await sources.around(_tracker(hass), "charger", *VERCELLI, 10)
    assert len(after) == len(first) and len(_posts(aioclient_mock)) == 1
    freezer.tick(timedelta(days=8))  # a week later it is asked again
    await sources.around(_tracker(hass), "charger", *VERCELLI, 10)
    assert len(_posts(aioclient_mock)) == 2


async def test_at_most_30_queries_an_hour(hass: HomeAssistant, monkeypatch, freezer) -> None:
    asked = []

    async def fetch(self, body):
        self.asked.append(osm.time.time())  # what _post counts
        asked.append(body)
        return [], False

    monkeypatch.setattr(osm._Osm, "fetch", fetch)
    here = osm.state(hass)
    for n in range(osm.PER_HOUR):
        await here.around(40.0 + n, 10.0, 5)
    with pytest.raises(SourceError):  # nothing kept there, and no more asking this hour
        await here.around(40.0, 20.0, 5)
    assert len(asked) == osm.PER_HOUR
    freezer.tick(timedelta(hours=1, seconds=1))
    await here.around(40.0, 20.0, 5)
    assert len(asked) == osm.PER_HOUR + 1


# ------------------------------------------------------------- a busy Overpass
async def test_busy_then_the_other_instance(hass: HomeAssistant, aioclient_mock, with_osm) -> None:
    busy = (FIXTURES / "busy_429.html").read_text("utf-8")
    aioclient_mock.post(MAIN, status=429, text=busy)
    aioclient_mock.post(OTHER, json=_fixture("vercelli.json"))
    found, used, errors, *_ = await sources.around(_tracker(hass), "charger", *VERCELLI, 10)
    assert found and not errors
    assert [c[1].human_repr() for c in _posts(aioclient_mock)] == [MAIN, OTHER]
    assert osm.state(hass).preferred == 1  # the one that answered is asked first next time


async def test_an_error_page_with_200_is_not_the_data(
    hass: HomeAssistant, aioclient_mock, with_osm
) -> None:
    aioclient_mock.post(MAIN, text=(FIXTURES / "busy_429.html").read_text("utf-8"))
    aioclient_mock.post(OTHER, json=_fixture("vercelli.json"))
    found, *_ = await sources.around(_tracker(hass), "charger", *VERCELLI, 10)
    assert found and len(_posts(aioclient_mock)) == 2


async def test_both_busy_the_old_cache_stands_in(
    hass: HomeAssistant, aioclient_mock, freezer, with_osm
) -> None:
    aioclient_mock.post(MAIN, json=_fixture("vercelli.json"))
    kept, *_ = await sources.around(_tracker(hass), "charger", *VERCELLI, 10)
    freezer.tick(timedelta(days=8))
    aioclient_mock.clear_requests()
    aioclient_mock.post(MAIN, status=429)
    aioclient_mock.post(OTHER, status=504)
    found, used, errors, *_ = await sources.around(_tracker(hass), "charger", *VERCELLI, 10)
    assert len(found) == len(kept) and not errors  # last week's places, not an empty map
    assert len(_posts(aioclient_mock)) == osm.TRIES
    await sources.around(_tracker(hass), "charger", *VERCELLI, 10)
    assert len(_posts(aioclient_mock)) == osm.TRIES  # not asked again a moment after it failed


async def test_both_busy_nothing_kept(hass: HomeAssistant, aioclient_mock, with_osm) -> None:
    aioclient_mock.post(MAIN, status=429)
    aioclient_mock.post(OTHER, status=429)
    found, _used, errors, *_ = await sources.around(_tracker(hass), "charger", *SALZBURG, 10)
    assert found == [] and "chargers_failed" in errors


# 0.5.1 b2: on the real system overpass-api.de answered 502 "at capacity" all evening, and the
# other instance was never asked: any failure now passes to the next instance.
@pytest.mark.parametrize("status", [500, 502, 503, 504, 429, 403])
async def test_any_error_then_the_other_instance(
    hass: HomeAssistant, aioclient_mock, with_osm, caplog, status
) -> None:
    aioclient_mock.post(MAIN, status=status, text="<html>at capacity</html>")
    aioclient_mock.post(OTHER, json=_fixture("vercelli.json"))
    with caplog.at_level("INFO", logger=osm.__name__):
        found, _used, errors, *_ = await sources.around(_tracker(hass), "charger", *VERCELLI, 10)
    assert found and not errors
    assert [c[1].human_repr() for c in _posts(aioclient_mock)] == [MAIN, OTHER]
    assert osm.state(hass).preferred == 1
    assert f"overpass.private.coffee answered (overpass-api.de: HTTP {status})" in caplog.text


async def test_502_then_200_from_the_second_and_it_is_asked_first_next_time(
    hass: HomeAssistant, aioclient_mock, freezer, with_osm
) -> None:
    aioclient_mock.post(MAIN, status=502)
    aioclient_mock.post(OTHER, json=_fixture("vercelli.json"))
    await sources.around(_tracker(hass), "charger", *VERCELLI, 10)
    freezer.tick(timedelta(days=8))
    aioclient_mock.clear_requests()
    aioclient_mock.post(OTHER, json=_fixture("vercelli.json"))
    found, *_ = await sources.around(_tracker(hass), "charger", *VERCELLI, 10)
    assert found and [c[1].human_repr() for c in _posts(aioclient_mock)] == [OTHER]


async def test_timeout_and_not_json_pass_to_the_next(
    hass: HomeAssistant, aioclient_mock, with_osm
) -> None:
    aioclient_mock.post(MAIN, exc=TimeoutError())
    aioclient_mock.post(OTHER, text="not json at all")
    found, _used, errors, *_ = await sources.around(_tracker(hass), "charger", *SALZBURG, 10)
    assert found == [] and "chargers_failed" in errors
    assert len(_posts(aioclient_mock)) == osm.TRIES  # the first, the other, the first again


async def test_the_log_says_which_instance_and_what(
    hass: HomeAssistant, aioclient_mock, with_osm, caplog
) -> None:
    aioclient_mock.post(MAIN, status=502)
    aioclient_mock.post(OTHER, exc=TimeoutError())
    await sources.around(_tracker(hass), "charger", *SALZBURG, 10)
    assert "overpass-api.de: HTTP 502; overpass.private.coffee: timeout" in caplog.text


async def test_a_cut_short_answer_is_kept_for_an_hour(
    hass: HomeAssistant, aioclient_mock, freezer, with_osm
) -> None:
    cut = dict(_fixture("vercelli.json"), remark="runtime error: Query timed out")
    aioclient_mock.post(MAIN, json=cut)
    aioclient_mock.post(OTHER, status=504)
    found, _used, errors, *_ = await sources.around(_tracker(hass), "charger", *VERCELLI, 10)
    assert found and not errors  # what came is shown, not an empty map
    asked = len(_posts(aioclient_mock))
    await sources.around(_tracker(hass), "charger", *VERCELLI, 10)
    assert len(_posts(aioclient_mock)) == asked  # kept: not asked again at once
    freezer.tick(timedelta(seconds=osm.KEEP_PARTIAL + 1))
    await sources.around(_tracker(hass), "charger", *VERCELLI, 10)
    assert len(_posts(aioclient_mock)) > asked  # an hour later, asked for the whole answer


# ---------------------------------------- Open Charge Map refuses the key: a full map
async def test_ocm_refused_the_map_is_full(
    hass: HomeAssistant, hass_client, aioclient_mock, with_osm
) -> None:
    hass.config.latitude, hass.config.longitude = SALZBURG
    entry = await _setup(hass, {**BASE, "ocm_key": "made-up"})
    aioclient_mock.get(re.compile(r".*openchargemap.*"), status=403)
    vercelli = _fixture("vercelli.json")
    moved = [  # Vercelli's stations, carried to Salzburg
        {**e, "lat": _where(e)[0] + 2.48, "lon": _where(e)[1] + 4.63, "center": None}
        for e in vercelli["elements"]
    ]
    aioclient_mock.post(MAIN, json={**vercelli, "elements": moved})
    client = await hass_client()
    url = f"/api/car_costs/map?config_entry_id={entry.entry_id}&radius=10&center=home"
    body = await (await client.get(url)).json()
    assert len(body["chargers"]) == 12 and len(body["fuel"]) == 19
    assert "ocm_bad_key" in body["errors"] and "chargers_need_key" not in body["errors"]
    ocm = next(p for p in body["providers"] if p["id"] == "openchargemap")
    assert ocm["state"] == "bad_key"


# --------------------------------------------------------------- what the settings say
async def test_coverage(hass: HomeAssistant, with_osm) -> None:
    rows = {r["country"]: r for r in sources.coverage(_tracker(hass))}
    germany = rows["DE"]
    assert [(s["id"], s["key"], s["has_key"]) for s in germany["fuel_prices"]] == [
        ("tankerkoenig", True, False)
    ]
    assert [s["id"] for s in germany["charger_prices"]] == ["mobidata"]
    assert [s["id"] for s in germany["charger_live"]] == ["mobidata"]
    assert rows["AT"]["fuel_prices"] == [] and rows["AT"]["charger_places"] == []
    assert [s["id"] for s in rows["*"]["everywhere"]] == [
        "openchargemap",
        "openchargemap_data",
        "openstreetmap",
        "openstreetmap_fuel",
    ]
    keyed = {r["country"]: r for r in sources.coverage(_tracker(hass, tankerkoenig_key="k"))}
    assert keyed["DE"]["fuel_prices"][0]["has_key"] is True
