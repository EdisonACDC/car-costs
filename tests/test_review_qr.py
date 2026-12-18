"""0.5.4b1: Home Assistant asks only the pages of known operators (HACS review, point 2)."""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.car_costs import charge_qr

from .test_rc2 import _car

KNOWN = "https://pay.ionity.eu/start/A1"


async def _probe(hass: HomeAssistant, url: str) -> dict:
    entry = await _car(hass)
    data = entry.runtime_data.data
    data[charge_qr.KEY] = [{"id": "q1", "url": url, "domain": "x"}]
    return await charge_qr.probe(hass, data, "q1")


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost/start",
        "https://localhost/start",
        "https://192.168.1.9/start",
        "https://[::1]/start",
        "https://homeassistant.local/start",
        "https://laden.example.test/start",
        "http://pay.ionity.eu/start",  # not https
        "https://pay.ionity.eu:8123/start",  # not the usual port
        "https://user:pw@pay.ionity.eu/start",
        "https://notionity.eu/start",  # ends the same, is not a subdomain
        "https://pay.ionity.eu.evil.example.test/start",
        "https://bit.ly/abc",
    ],
)
async def test_an_address_that_is_not_a_known_operator_is_never_asked(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, url: str
) -> None:
    found = await _probe(hass, url)
    assert found == {"known": True, "status": None, "gone": False, "unchecked": True}
    assert aioclient_mock.call_count == 0


async def test_a_redirect_out_of_the_list_stops_there(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(KNOWN, status=302, headers={"Location": "https://127.0.0.1/admin"})
    found = await _probe(hass, KNOWN)
    assert found["unchecked"] is True and found["status"] is None
    assert aioclient_mock.call_count == 1  # the first page only, never the address it points to


@pytest.mark.parametrize("where", ["http://localhost/x", "//10.0.0.5/x", "https://[::1]/x"])
async def test_redirects_to_the_local_network_are_not_followed(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, where: str
) -> None:
    aioclient_mock.get(KNOWN, status=301, headers={"Location": where})
    found = await _probe(hass, KNOWN)
    assert found["unchecked"] is True
    assert aioclient_mock.call_count == 1


async def test_a_redirect_between_known_operators_is_followed_a_few_times(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(KNOWN, status=302, headers={"Location": "/moved"})
    aioclient_mock.get("https://pay.ionity.eu/moved", status=404)
    found = await _probe(hass, KNOWN)
    assert found == {"known": True, "status": 404, "gone": True}
    assert aioclient_mock.call_count == 2


async def test_a_loop_of_redirects_ends(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(KNOWN, status=302, headers={"Location": KNOWN})
    found = await _probe(hass, KNOWN)
    assert found["unchecked"] is True
    assert aioclient_mock.call_count == charge_qr.MAX_HOPS + 1
