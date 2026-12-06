"""0.5.0b4: looking for a place, and the map around it instead of the car."""

from __future__ import annotations

import logging
import re
from dataclasses import replace

import pytest
from homeassistant.core import HomeAssistant

from custom_components.car_costs import search, sources
from custom_components.car_costs.sources.base import Answer

from .test_car_costs import BASE, _setup
from .test_map import _at_home
from .test_phones import APP, _auth, _pair

PHOTON = re.compile(r"https://photon\.komoot\.io/api/.*")
# made-up places in the shape of Photon's answer
FOUND = {
    "type": "FeatureCollection",
    "features": [
        {
            "geometry": {"type": "Point", "coordinates": [8.9, 44.9]},
            "properties": {
                "name": "Borgo Esempio",
                "city": "Borgo Esempio",
                "postcode": "00001",
                "state": "Regione Prova",
                "country": "Italia",
                "countrycode": "IT",
            },
        },
        {
            "geometry": {"type": "Point", "coordinates": [8.91, 44.91]},
            "properties": {
                "street": "Via Inventata",
                "housenumber": "3",
                "city": "Borgo Esempio",
                "country": "Italia",
                "countrycode": "IT",
            },
        },
        {"geometry": {"coordinates": [999, 999]}, "properties": {"name": "nowhere"}},
        {"geometry": {"coordinates": [8.9, 44.9]}, "properties": {}},
    ],
}


@pytest.fixture(autouse=True)
def no_waiting_for_photon(monkeypatch):
    monkeypatch.setattr(search, "SPACING", 0)


def _asked(aioclient_mock) -> list:
    return [call for call in aioclient_mock.mock_calls if "photon" in str(call[1])]


async def _search(client, query) -> dict:
    response = await client.post("/api/car_costs/places", json={"q": query})
    assert response.status == 200
    return await response.json()


async def test_suggestions_and_only_what_was_typed_is_sent(
    hass: HomeAssistant, hass_client, aioclient_mock, caplog
) -> None:
    _at_home(hass)
    hass.config.language = "de"
    entry = await _setup(hass)
    aioclient_mock.get(PHOTON, json=FOUND)
    client = await hass_client()
    assert _asked(aioclient_mock) == []  # nothing is asked while nobody types
    for short in ("", "  ", "bo", None, 7):
        assert (await _search(client, short)) == {"places": []}
    assert _asked(aioclient_mock) == []
    caplog.set_level(logging.DEBUG, logger="custom_components.car_costs")
    found = (await _search(client, "  borgo   esem "))["places"]
    assert [(p["name"], p["lat"], p["lon"], p["country"]) for p in found] == [
        ("Borgo Esempio", 44.9, 8.9, "IT"),
        ("Via Inventata 3", 44.91, 8.91, "IT"),
    ]
    assert found[0]["detail"] == "00001, Regione Prova, Italia"
    assert found[1]["detail"] == "Borgo Esempio, Italia"
    ((_method, url, _data, headers),) = _asked(aioclient_mock)
    assert dict(url.query) == {"q": "borgo esem", "limit": "10", "lang": "de"}  # no position
    assert "github.com/EdisonACDC/car-costs" in headers["User-Agent"]
    await _search(client, "Borgo ESEM")  # kept: not asked again
    assert len(_asked(aioclient_mock)) == 1
    assert "borgo" not in caplog.text.casefold()
    assert "borgo" not in str(entry.runtime_data.data).casefold()  # no history


async def test_a_language_photon_does_not_speak_and_a_search_that_fails(
    hass: HomeAssistant, hass_client, aioclient_mock
) -> None:
    hass.config.language = "it"
    await _setup(hass)
    aioclient_mock.get(PHOTON, status=500)
    client = await hass_client()
    assert await _search(client, "borgo") == {"places": [], "failed": True}
    assert _asked(aioclient_mock)[0][1].query["lang"] == "default"
    aioclient_mock.clear_requests()
    aioclient_mock.get(PHOTON, json=FOUND)  # a failure is not kept
    assert len((await _search(client, "borgo"))["places"]) == 2
    assert (await client.post("/api/car_costs/places", data="nonsense")).status == 422


async def test_at_most_one_request_a_second(
    hass: HomeAssistant, aioclient_mock, monkeypatch
) -> None:
    waited: list[float] = []

    async def sleep(seconds: float) -> None:
        waited.append(seconds)

    monkeypatch.setattr(search, "SPACING", 1.0)
    monkeypatch.setattr(search.asyncio, "sleep", sleep)
    aioclient_mock.get(PHOTON, json=FOUND)
    await search.find(hass, "primo posto")
    await search.find(hass, "secondo posto")
    assert len(waited) == 1 and 0.5 < waited[0] <= 1.0


async def test_the_map_around_a_place_asks_the_sources_of_its_country(
    hass: HomeAssistant, hass_client, monkeypatch
) -> None:
    _at_home(hass)
    hass.config.latitude, hass.config.longitude = 48.0, 9.0  # at home in Germany
    entry = await _setup(hass, {**BASE, "ocm_key": "made-up"})
    asked: list[tuple[str, float, float]] = []

    def stand_in(provider):
        async def around(tracker, lat, lon, radius, force):
            asked.append((provider.id, lat, lon))
            if provider.kind != "charger":
                return Answer([])
            station = {"id": f"{provider.id}-1", "name": "Colonnina Prova", "plugs": []}
            return Answer([{**station, "lat": 44.91, "lon": 8.9, "price": 0.5}])

        return replace(provider, around=around, key=None, key_required=False)

    monkeypatch.setattr(sources, "PROVIDERS", tuple(map(stand_in, sources.PROVIDERS)))
    monkeypatch.setattr(sources, "BY_ID", {p.id: p for p in sources.PROVIDERS})
    client = await hass_client()
    url = f"/api/car_costs/map?config_entry_id={entry.entry_id}&radius=5"
    body = await (await client.get(url + "&center=place&lat=44.90123&lon=8.90456")).json()
    assert body["center"] == {"lat": 44.90123, "lon": 8.90456, "kind": "place"}
    assert body["country"] == "IT"
    ids = {name for name, _lat, _lon in asked}
    assert {"mimit", "openchargemap"} <= ids
    assert not ids & {"tankerkoenig", "mobidata", "prix_carburants"}
    assert {(lat, lon) for _name, lat, lon in asked} == {(44.9, 8.9)}  # about a kilometre
    assert body["chargers"][0]["km"] < 2  # from the place, not from home
    asked.clear()
    body = await (await client.get(url + "&center=place&lat=45.76&lon=4.84")).json()
    assert body["country"] == "FR"
    assert "mimit" not in {name for name, _lat, _lon in asked}
    assert any(sources.BY_ID[name].countries == ("FR",) for name, _lat, _lon in asked)
    for wrong in ("", "&lat=91&lon=8", "&lat=nan&lon=8", "&lat=x&lon=y"):
        body = await (await client.get(url + "&center=place" + wrong)).json()
        assert body["center"]["kind"] in ("car", "home")


async def test_a_phone_searches_with_its_own_key(
    hass: HomeAssistant, hass_ws_client, hass_client_no_auth, aioclient_mock
) -> None:
    entry = await _setup(hass)
    hass.config.external_url = "https://ha.example.com"
    aioclient_mock.get(PHOTON, json=FOUND)
    client = await hass_client_no_auth()
    assert (await client.post(f"{APP}/places", json={"q": "borgo"})).status in (401, 404)
    assert (await client.post("/api/car_costs/places", json={"q": "borgo"})).status == 401
    assert _asked(aioclient_mock) == []
    phone = await _pair(hass, hass_ws_client, client, [entry.entry_id], "view")
    response = await client.post(f"{APP}/places", json={"q": "borgo"}, headers=_auth(phone))
    assert response.status == 200 and len((await response.json())["places"]) == 2


# ------------------------------------------- 0.5.1 b2: the town before its province
def _feature(name: str, lon: float, lat: float, kind: str, **more) -> dict:
    about = {"name": name, "type": kind, "country": "Italia", "countrycode": "IT", **more}
    return {"geometry": {"type": "Point", "coordinates": [lon, lat]}, "properties": about}


# the province's centre is far from the town, near another one: the map went there
PROVINCE = _feature("Vercelli", 8.30, 45.55, "county", state="Piemonte")
TOWN = _feature(
    "Vercelli", 8.4187, 45.3206, "city", osm_key="place", osm_value="city", city="Vercelli"
)
STREET = _feature("Corso Vercelli", 7.68, 45.08, "street", city="Torino")


async def test_the_town_comes_before_the_province(
    hass: HomeAssistant, hass_client, aioclient_mock
) -> None:
    await _setup(hass)
    aioclient_mock.get(PHOTON, json={"features": [PROVINCE, STREET, TOWN]})
    found = (await _search(await hass_client(), "Vercelli"))["places"]
    assert [(p["name"], p["kind"]) for p in found] == [
        ("Vercelli", "city"),
        ("Corso Vercelli", "street"),
    ]  # the province of the same name is the town: not shown twice
    assert (found[0]["lat"], found[0]["lon"]) == (45.3206, 8.4187)
    assert len(_asked(aioclient_mock)) == 1


async def test_a_province_alone_gives_its_chief_town(
    hass: HomeAssistant, hass_client, aioclient_mock
) -> None:
    await _setup(hass)
    aioclient_mock.get(PHOTON, json={"features": [PROVINCE]})
    found = (await _search(await hass_client(), "Provincia di Vercelli"))["places"]
    assert found == [
        {
            "kind": "province",
            "name": "Vercelli",
            "detail": "Piemonte, Italia",
            "lat": 45.55,
            "lon": 8.3,
            "country": "IT",
        }
    ]
    asked = _asked(aioclient_mock)
    assert dict(asked[1][1].query) == {
        "q": "Vercelli",
        "limit": "10",
        "lang": "en",
        "layer": "city",
    }


async def test_a_province_then_the_town_from_the_second_request(
    hass: HomeAssistant, hass_client, monkeypatch
) -> None:
    await _setup(hass)
    asked = []

    async def get_json(hass, url, params):
        asked.append(params)
        return {"features": [TOWN] if params.get("layer") == "city" else [PROVINCE, STREET]}

    monkeypatch.setattr(search, "get_json", get_json)
    found = (await _search(await hass_client(), "Vercelli"))["places"]
    assert [(p["name"], p["kind"]) for p in found] == [
        ("Vercelli", "city"),
        ("Corso Vercelli", "street"),
    ]
    assert [p.get("layer") for p in asked] == [None, "city"]


def test_the_kinds() -> None:
    village = _feature("Lenta", 8.38, 45.51, "other", osm_key="place", osm_value="village")
    region = _feature("Piemonte", 7.9, 45.06, "state")
    shop = _feature("Bar Esempio", 8.42, 45.32, "house", city="Vercelli")
    found = search.places_of({"features": [region, shop, village]})
    assert [(p["name"], p["kind"]) for p in found] == [
        ("Lenta", "village"),
        ("Bar Esempio", "address"),
        ("Piemonte", "region"),
    ]
