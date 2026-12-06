"""Charging stations when MobiData BW does not answer, and which station a payment belongs to."""

import re

from homeassistant.core import HomeAssistant

from custom_components.car_costs import geocode, places
from custom_components.car_costs.const import DOMAIN

from .test_car_costs import BASE, _setup
from .test_map import LOCATIONS, TARIFFS, _at_home, _mock


def _age(hass: HomeAssistant, seconds: float) -> None:
    """As if that long had passed for what is kept and for the failures."""
    for area in hass.data.get(places._AREAS, []):
        area["at"] -= seconds
    failed = hass.data.get(places._FAILED, {})
    for key in failed:
        failed[key] -= seconds


async def _map(hass, hass_client, radius: int, extra: str = ""):
    entry = hass.config_entries.async_entries("car_costs")[0]
    client = await hass_client()
    url = f"/api/car_costs/map?config_entry_id={entry.entry_id}&radius={radius}&center=home"
    return await (await client.get(url + extra)).json()


def _asked(aioclient_mock, part: str) -> int:
    return sum(part in str(c[1]) for c in aioclient_mock.mock_calls)


async def test_a_smaller_radius_is_not_downloaded_again(
    hass: HomeAssistant, hass_client, aioclient_mock
) -> None:
    _at_home(hass)
    await _setup(hass)
    _mock(aioclient_mock)
    wide = await _map(hass, hass_client, 25)
    asked = _asked(aioclient_mock, "/locations")
    narrow = await _map(hass, hass_client, 5)
    assert _asked(aioclient_mock, "/locations") == asked
    assert 0 < len(narrow["chargers"]) <= len(wide["chargers"])
    assert all(c["km"] <= 5 for c in narrow["chargers"])


async def test_three_attempts_then_one_message_and_nothing_empty_is_kept(
    hass: HomeAssistant, hass_client, aioclient_mock
) -> None:
    _at_home(hass)
    await _setup(hass, {**BASE, "ocm_key": "made-up"})
    aioclient_mock.get(re.compile(r".*"), status=500)
    data = await _map(hass, hass_client, 5)
    assert data["errors"].count("chargers_failed") == 1 and data["chargers"] == []
    assert _asked(aioclient_mock, "/locations") == 3
    assert not hass.data.get(places._AREAS)
    await _map(hass, hass_client, 5)  # at once again: the source is left alone
    assert _asked(aioclient_mock, "/locations") == 3

    aioclient_mock.clear_requests()
    aioclient_mock.get(re.compile(r".*openchargemap.*"), json=[])  # in Germany a third source
    _mock(aioclient_mock)
    _age(hass, 61)  # the automatic attempt after a minute
    data = await _map(hass, hass_client, 5)
    assert "chargers_failed" not in data["errors"] and data["chargers"]


async def test_the_refresh_button_asks_at_once(
    hass: HomeAssistant, hass_client, aioclient_mock
) -> None:
    _at_home(hass)
    await _setup(hass)
    aioclient_mock.get(re.compile(r".*"), status=500)
    await _map(hass, hass_client, 5)
    aioclient_mock.clear_requests()
    _mock(aioclient_mock)
    assert (await _map(hass, hass_client, 5, "&force=1"))["chargers"]


async def test_old_data_of_a_larger_radius_stand_in(
    hass: HomeAssistant, hass_client, aioclient_mock
) -> None:
    _at_home(hass)
    await _setup(hass)
    _mock(aioclient_mock)
    wide = await _map(hass, hass_client, 25)
    _age(hass, places.CHARGER_TTL + 1)
    aioclient_mock.clear_requests()
    aioclient_mock.get(re.compile(r".*"), status=500)
    data = await _map(hass, hass_client, 5)
    assert data["chargers"] and "chargers_failed" not in data["errors"]
    assert data["stale"]["chargers"] == wide["updated"]["chargers"]


async def test_prices_that_fail_are_asked_again_soon(
    hass: HomeAssistant, hass_client, aioclient_mock
) -> None:
    _at_home(hass)
    await _setup(hass)
    aioclient_mock.get(re.compile(r".*/ocpi/3\.0/locations.*"), json={"items": LOCATIONS})
    aioclient_mock.get(re.compile(r".*/ocpi/3\.0/tariffs.*"), status=500)
    first = await _map(hass, hass_client, 5)
    assert first["chargers"] and first["chargers"][0]["price"] is None
    aioclient_mock.clear_requests()
    aioclient_mock.get(re.compile(r".*/ocpi/3\.0/locations.*"), json={"items": LOCATIONS})
    aioclient_mock.get(re.compile(r".*/ocpi/3\.0/tariffs.*"), json={"items": TARIFFS})
    _age(hass, 61)
    assert (await _map(hass, hass_client, 5))["chargers"][0]["price"] == 0.595


SOLAR = {"id": "solar", "name": "Muster-Solar-Ladestation_2", "operator": "Solar Muster",
         "address": "Weg 2, Neustadt", "lat": 48.79, "lon": 9.2}  # fmt: skip
SHOP = {"id": "shop", "name": "Muster Handels KG", "operator": "Muster Handels KG",
        "address": "Weg 1, Neustadt", "lat": 48.782, "lon": 9.182}  # fmt: skip
OTHER = {**SHOP, "id": "other", "address": "Weg 9, Altdorf", "lat": 49.4, "lon": 9.9}


def test_the_station_of_that_name_wins() -> None:
    for written in ("Muster Handels KG, Neustadt", "MUSTER GmbH, Neustadt", "Muster Neustadt"):
        assert places.match_station(written, [SOLAR, OTHER, SHOP])["id"] == "shop", written
    assert places.match_station("Muster Handels KG", [SOLAR, SHOP])["id"] == "shop"
    assert places.match_station("Aldi, Neustadt", [SOLAR, SHOP]) is None
    assert places.match_station("Muster, Neustadt", [OTHER]) is None  # another town


def test_a_wrong_guess_or_a_near_position_moves_a_set_one_stays() -> None:
    def paid(**more):
        return {"name": "Muster Handels KG, Neustadt", "lat": 48.79, "lon": 9.2, **more}

    guess, near, nowhere = paid(guess=True), paid(), paid(lat=None, lon=None)
    far = paid(lat=49.0, lon=9.5)
    places.place_by_name([guess, near, nowhere, far], [SOLAR, SHOP])
    assert [p.get("at") for p in (guess, near, nowhere, far)] == ["shop", "shop", "shop", None]
    assert (far["lat"], guess["lat"]) == (49.0, 48.782)


async def test_my_price_goes_on_the_station_of_that_name(
    hass: HomeAssistant, hass_client, aioclient_mock
) -> None:
    _at_home(hass)
    entry = await _setup(hass)
    await hass.services.async_call(
        DOMAIN,
        "add_charge",
        {"kwh": 10, "total_cost": 4.9, "station": "Operator 2, Stuttgart"},
        blocking=True,
    )
    tracker = entry.runtime_data
    item = tracker.data["log"][-1]
    tracker.set_guessed_place(item, 48.781, 9.181)  # a guess next to Operator 1
    _mock(aioclient_mock)
    data = await _map(hass, hass_client, 5)
    mine = {c["name"]: c["mine"] for c in data["chargers"]}
    assert mine["Operator 2"]["price"] == 0.49 and mine["Operator 1"] is None
    assert (item["latitude"], item["longitude"], item["place_guess"]) == (48.79, 9.2, True)


async def test_the_maps_stations_are_asked_before_nominatim(
    hass: HomeAssistant, aioclient_mock
) -> None:
    _at_home(hass)
    entry = await _setup(hass)
    await hass.services.async_call(
        DOMAIN,
        "add_charge",
        {"kwh": 10, "total_cost": 4.9, "station": "Operator 4, Stuttgart", "date": "2026-11-30"},
        blocking=True,
    )
    _mock(aioclient_mock)
    assert await geocode.locate(entry.runtime_data) == 1
    item = entry.runtime_data.data["log"][-1]
    assert (item["latitude"], item["longitude"]) == (48.8, 9.15)
    assert _asked(aioclient_mock, "nominatim") == 0
