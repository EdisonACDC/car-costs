"""Fuel prices with a Tankerkönig key: what is shown, and that the key never gets out."""

import logging
import re

import aiohttp
import pytest
from homeassistant.core import HomeAssistant

from custom_components.car_costs import places

from .test_car_costs import BASE, _setup
from .test_map import FUEL, _at_home

KEY = "11111111-2222-3333-4444-555555555555"  # made up


def _forget(hass: HomeAssistant) -> None:
    hass.data.pop(places._CACHE, None)


async def test_prices_with_a_key(
    hass: HomeAssistant, hass_client, hass_ws_client, aioclient_mock, caplog
) -> None:
    caplog.set_level(logging.DEBUG, logger="custom_components.car_costs")
    _at_home(hass)
    entry = await _setup(hass, {**BASE, "tankerkoenig_key": KEY})
    aioclient_mock.get(re.compile(r".*tankerkoenig.*"), json=FUEL)
    aioclient_mock.get(re.compile(r".*/ocpi/3\.0/.*"), json={"items": []})
    client = await hass_client()
    res = await client.get(f"/api/car_costs/map?config_entry_id={entry.entry_id}&radius=5")
    body = await res.text()
    data = await res.json()
    aral, jet = data["fuel"]
    assert aral["prices"] == {"e10": 1.689, "e5": 1.749, "diesel": 1.599}
    assert jet["prices"] == {"e10": None, "e5": None, "diesel": 1.579}
    assert all(s["km"] <= 5 for s in data["fuel"])
    assert "tankerkoenig" in data["sources"] and data["updated"]["fuel"]
    ws = await hass_ws_client(hass)
    await ws.send_json_auto_id({"type": "car_costs/entries"})
    overview = str(await ws.receive_json())
    states = str([s.as_dict() for s in hass.states.async_all()])
    assert all(KEY not in text for text in (body, overview, states, caplog.text))


@pytest.mark.parametrize(
    "answer",
    [
        {"status": 401},
        {"json": {"ok": False, "message": f"apikey {KEY} unknown"}},
        {"exc": aiohttp.ClientError(f"https://example.invalid/list.php?apikey={KEY}")},
        {"text": f"<html>{KEY}</html>"},
    ],
)
async def test_a_failing_request_never_shows_the_key(
    hass: HomeAssistant, hass_client, aioclient_mock, caplog, answer
) -> None:
    caplog.set_level(logging.DEBUG, logger="custom_components.car_costs")
    _at_home(hass)
    entry = await _setup(hass, {**BASE, "tankerkoenig_key": KEY})
    _forget(hass)
    aioclient_mock.get(re.compile(r".*tankerkoenig.*"), **answer)
    aioclient_mock.get(re.compile(r".*/ocpi/3\.0/.*"), json={"items": []})
    client = await hass_client()
    res = await client.get(f"/api/car_costs/map?config_entry_id={entry.entry_id}&radius=5")
    body = await res.text()
    assert "fuel_failed" in body
    assert KEY not in body and KEY not in caplog.text
    assert "Tankerkönig not available" in caplog.text
