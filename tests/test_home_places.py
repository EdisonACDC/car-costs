"""0.5.5: other places that count as home, each with its own price. Places are invented."""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError

from custom_components.car_costs import homeplaces
from custom_components.car_costs.const import DOMAIN

from .test_auto_charge import _set
from .test_charges import AWAY, _car, _charge

FAR = (AWAY[0] + 0.01, AWAY[1])  # about 1.1 km from there


async def _place(hass: HomeAssistant, service: str = "set_home_place", **data):
    answer = await hass.services.async_call(
        DOMAIN, service, data, blocking=True, return_response=service == "set_home_place"
    )
    return answer["place"] if answer else None


async def test_a_charge_seen_there_is_a_home_charge_at_that_price(hass: HomeAssistant) -> None:
    entry = await _car(hass, away_price=0.6)
    await _place(hass, name="Casa mamma", price=0.21, latitude=AWAY[0], longitude=AWAY[1])
    await _charge(hass, "64", "75")
    [item] = entry.runtime_data.data["log"]
    assert item["location"] == "home" and item["place"] == "Casa mamma"
    assert item["price_source"] == "place" and item["price"] == 0.21
    assert item["total_cost"] == round(2.41 * 0.21, 2)
    assert not item.get("unpriced") and not item.get("confirm")
    assert "latitude" not in item and not item.get("station")


async def test_away_from_it_the_charge_is_as_before(hass: HomeAssistant) -> None:
    entry = await _car(hass)
    await _place(hass, name="Casa mamma", price=0.21, latitude=FAR[0], longitude=FAR[1])
    await _charge(hass, "64", "75")
    [item] = entry.runtime_data.data["log"]
    assert item["location"] == "public" and item["unpriced"] and "place" not in item


async def test_the_nearest_of_two_places(hass: HomeAssistant) -> None:
    data: dict = {}
    homeplaces.save(data, None, "A", 0.1, (AWAY[0] + 0.001, AWAY[1]))
    homeplaces.save(data, None, "B", 0.2, (AWAY[0] + 0.0002, AWAY[1]))
    assert homeplaces.near(data, *AWAY)["name"] == "B"
    assert homeplaces.near(data, *FAR) is None


async def test_where_the_car_is_and_the_app_never_sees_the_position(
    hass: HomeAssistant, hass_client
) -> None:
    entry = await _car(hass)
    _set(hass, "device_tracker", "location", "not_home", latitude=AWAY[0], longitude=AWAY[1])
    await hass.async_block_till_done()
    made = await _place(hass, name="  Casa   di prova ", price=0.3, from_car=True)
    assert made == {"id": made["id"], "name": "Casa di prova", "price": 0.3}
    [kept] = entry.runtime_data.data[homeplaces.KEY]
    assert (kept["lat"], kept["lon"]) == AWAY

    client = await hass_client()
    res = await client.get("/api/car_costs/overview", params={"config_entry_id": entry.entry_id})
    body = await res.json()
    assert body["home_places"] == [made]

    # a change without a position keeps it
    changed = await _place(hass, place_id=made["id"], name="Casa di prova", price=0.25)
    assert changed["price"] == 0.25
    assert entry.runtime_data.data[homeplaces.KEY][0]["lat"] == AWAY[0]
    await _place(hass, "delete_home_place", place_id=made["id"])
    assert not entry.runtime_data.data[homeplaces.KEY]


async def test_a_zone_of_home_assistant_gives_the_position(hass: HomeAssistant) -> None:
    entry = await _car(hass)
    hass.states.async_set("zone.nonna", "0", {"latitude": FAR[0], "longitude": FAR[1]})
    await _place(hass, name="Nonna", price=0.19, zone="zone.nonna")
    assert entry.runtime_data.data[homeplaces.KEY][0]["lat"] == FAR[0]


@pytest.mark.parametrize(
    "data",
    [
        {"name": "Senza posto", "price": 0.2},
        {"name": "  ", "price": 0.2, "latitude": 1.0, "longitude": 2.0},
        {"name": "X", "price": 0.2, "zone": "zone.not_there"},
        {"name": "X", "price": 0.2, "place_id": "nope", "latitude": 1.0, "longitude": 2.0},
    ],
)
async def test_what_cannot_be_saved(hass: HomeAssistant, data: dict) -> None:
    entry = await _car(hass)
    with pytest.raises(ServiceValidationError):
        await _place(hass, **data)
    assert not entry.runtime_data.data.get(homeplaces.KEY)
