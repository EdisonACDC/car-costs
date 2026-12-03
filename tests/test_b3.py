"""0.4.0b3: my paid prices and their places, the real cost of the km driven."""

from __future__ import annotations

import re

from homeassistant.core import HomeAssistant

from custom_components.car_costs import geocode, places
from custom_components.car_costs.const import DOMAIN

from .fake_car import eid, make_car
from .test_car_costs import BASE, _setup

STATION = "Muster Handels KG, Tauberbischofsheim"


async def test_a_typed_price_equal_to_the_public_price_is_still_mine(hass: HomeAssistant) -> None:
    """16.75 kWh for 8.21 € with a public price of 0.49: saved before 0.4.0b1."""
    entry = await _setup(hass, {**BASE, "away_price": 0.49})
    tracker = entry.runtime_data
    tracker.data["log"] = [_log("d1", "charge", station=STATION, source="manual")]
    assert [(p["price"], p["kind"], p["lat"]) for p in places.my_prices(tracker)] == [
        (0.49, "charge", None)
    ]


def _log(item_id: str, kind: str, **fields):
    amount = (
        {"liters": 27.04, "total_cost": 50.54}
        if kind == "refuel"
        else {"kwh": 16.75, "total_cost": 8.21, "location": "public"}
    )
    return {
        "id": item_id,
        "kind": kind,
        "date": "2026-12-02",
        "created": f"2026-12-02T10:{item_id}",
        "source": "manual",
        **amount,
        **fields,
    }


# ----------------------------------------------------------------- places
def test_what_is_asked_about_a_station() -> None:
    assert geocode.queries(STATION) == [STATION, "Muster, Tauberbischofsheim"]
    home = (49.62, 9.66)

    def answer(name, lat=49.62, category="amenity", kind="fuel"):
        return {
            "lat": str(lat),
            "lon": "9.66",
            "category": category,
            "type": kind,
            "display_name": name,
        }

    town = answer("Tauberbischofsheim, Deutschland", category="boundary", kind="administrative")
    shop = answer("Muster, Hauptstrasse 1, Tauberbischofsheim", lat=49.63)
    other = answer("Aldi, Tauberbischofsheim")
    assert geocode.pick([town, other, shop], STATION, home) == (49.63, 9.66)
    assert geocode.pick([town, other], STATION, home) is None
    far = answer("Muster, Hamburg", lat=53.5)
    assert geocode.pick([far], "Muster Handels KG", home) is None  # no town written: only nearby
    assert geocode.pick([far], "Muster, Hamburg", home) == (53.5, 9.66)


async def test_a_place_is_looked_up_once_and_asked_about(
    hass: HomeAssistant, aioclient_mock, monkeypatch
) -> None:
    monkeypatch.setattr(geocode, "SPACING", 0)
    entry = await _setup(hass)
    tracker = entry.runtime_data
    aioclient_mock.get(
        re.compile(r"https://nominatim\.openstreetmap\.org/.*"),
        json=[
            {
                "lat": str(hass.config.latitude),
                "lon": str(hass.config.longitude),
                "category": "shop",
                "type": "fuel",
                "display_name": "Muster, Tauberbischofsheim",
            }
        ],
    )
    tracker.data["log"] = [
        _log("d1", "charge", station=STATION),
        _log("d2", "refuel", station="Nowhere At All"),
    ]
    assert await geocode.locate(tracker) == 1
    charge = next(e for e in tracker.data["log"] if e["id"] == "d1")
    assert charge["place_guess"] and charge["latitude"] == round(hass.config.latitude, 5)
    [_, url, _, headers] = aioclient_mock.mock_calls[-1]
    assert "CarCosts/" in headers["User-Agent"]
    assert set(url.query) == {"q", "format", "limit"}  # only the station's name leaves
    asked = len(aioclient_mock.mock_calls)
    assert await geocode.locate(tracker) == 0 and len(aioclient_mock.mock_calls) == asked

    # "no, not that one": forgotten, and not looked up again
    await hass.services.async_call(
        DOMAIN,
        "update_entry",
        {"entry_id": "d1", "latitude": None, "longitude": None},
        blocking=True,
    )
    assert "latitude" not in charge and charge["place_rejected"]
    assert await geocode.locate(tracker) == 0 and len(aioclient_mock.mock_calls) == asked
    # put on the map by hand
    await hass.services.async_call(
        DOMAIN,
        "update_entry",
        {"entry_id": "d1", "latitude": 49.6, "longitude": 9.6},
        blocking=True,
    )
    assert (
        charge["latitude"] == 49.6
        and "place_rejected" not in charge
        and "place_guess" not in charge
    )


async def test_when_nominatim_does_not_answer_it_is_asked_again(
    hass: HomeAssistant, aioclient_mock, monkeypatch
) -> None:
    monkeypatch.setattr(geocode, "SPACING", 0)
    entry = await _setup(hass)
    tracker = entry.runtime_data
    aioclient_mock.get(re.compile(r".*"), status=429)
    tracker.data["log"] = [_log("d1", "charge", station=STATION)]
    assert await geocode.locate(tracker) == 0
    assert tracker.data["geocache"] == {}


async def test_new_entries_take_the_cars_or_the_phones_position(hass: HomeAssistant) -> None:
    device = make_car(hass)
    entry = await _setup(hass, {**BASE, "car_device": device})
    tracker = entry.runtime_data
    tracker_id = eid("device_tracker", "location")

    async def add(**data):
        await hass.services.async_call(
            DOMAIN, "add_refuel", {"liters": 10, "total_cost": 18, **data}, blocking=True
        )
        item = max(tracker.data["log"], key=lambda e: e["created"])
        return item.get("latitude")

    hass.states.async_set(tracker_id, "not_home", {"latitude": 49.7, "longitude": 9.7})
    assert await add() == 49.7  # also without a station's name
    assert await add(date="2026-01-01") is None  # the car is not there any more
    assert await add(latitude=48.0, longitude=9.0) == 48.0
    hass.states.async_set(tracker_id, "unavailable")
    assert await add(phone_latitude=49.8, phone_longitude=9.8) == 49.8
    near = {"phone_latitude": hass.config.latitude, "phone_longitude": hass.config.longitude}
    assert await add(**near) is None  # typed in at home
