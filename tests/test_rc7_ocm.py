"""0.5 rc 7: Open Charge Map with no usable key. With an empty key nothing is asked; a key the
service refuses (HTTP 403) is said once in the log, and the source stays off until the restart."""

from __future__ import annotations

import logging
import re

import pytest
from homeassistant.core import HomeAssistant

from .test_car_costs import BASE, _setup

SALZBURG = (47.8, 13.05)  # Austria: no national source, so Open Charge Map stands in


async def _map(hass_client, entry) -> dict:
    client = await hass_client()
    url = f"/api/car_costs/map?config_entry_id={entry.entry_id}&radius=10&center=home"
    return await (await client.get(url)).json()


def _asked(aioclient_mock) -> list:
    return [call for call in aioclient_mock.mock_calls if "openchargemap" in str(call[1])]


@pytest.mark.parametrize("key", ["", "   "])
async def test_no_key_nothing_is_asked(
    hass: HomeAssistant, hass_client, aioclient_mock, key
) -> None:
    hass.config.latitude, hass.config.longitude = SALZBURG
    entry = await _setup(hass, {**BASE, "ocm_key": key})
    aioclient_mock.get(re.compile(r".*openchargemap.*"), status=403)
    await _map(hass_client, entry)
    assert _asked(aioclient_mock) == []


async def test_a_refused_key_is_asked_once_and_said(
    hass: HomeAssistant, hass_client, aioclient_mock, caplog
) -> None:
    caplog.set_level(logging.WARNING, logger="custom_components.car_costs")
    hass.config.latitude, hass.config.longitude = SALZBURG
    entry = await _setup(hass, {**BASE, "ocm_key": "  made-up  "})  # the spaces are not the key
    aioclient_mock.get(re.compile(r".*openchargemap.*"), status=403)
    await _map(hass_client, entry)
    await _map(hass_client, entry)
    assert len(_asked(aioclient_mock)) == 1  # not asked again after the refusal
    assert caplog.text.count("chiave OCM non valida") == 1  # written once
    assert "made-up" not in caplog.text  # the key never reaches the log
