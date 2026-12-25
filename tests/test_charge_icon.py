"""0.5.5: an icon chosen for a charge (mum's, friends'...). Data is invented."""

from __future__ import annotations

import pytest
import voluptuous as vol
from homeassistant.core import HomeAssistant

from custom_components.car_costs.const import DOMAIN

from .test_charges import _car


async def _call(hass: HomeAssistant, service: str, **data):
    answer = await hass.services.async_call(
        DOMAIN, service, data, blocking=True, return_response=True
    )
    return answer["entry"]


async def test_the_icon_is_kept_changed_and_removed(hass: HomeAssistant) -> None:
    entry = await _car(hass)
    made = await _call(hass, "add_charge", kwh=10, total_cost=3, location="home", icon="mum")
    assert made["icon"] == "mum"
    assert (await _call(hass, "update_entry", entry_id=made["id"], icon="friends"))[
        "icon"
    ] == "friends"
    # a change that says nothing about it keeps it
    assert (await _call(hass, "update_entry", entry_id=made["id"], kwh=11))["icon"] == "friends"
    await _call(hass, "update_entry", entry_id=made["id"], icon=None)
    assert "icon" not in entry.runtime_data.data["log"][0]


async def test_without_a_choice_there_is_none_and_unknown_ones_are_refused(
    hass: HomeAssistant,
) -> None:
    await _car(hass)
    assert "icon" not in await _call(hass, "add_charge", kwh=10, location="public", total_cost=5)
    with pytest.raises(vol.Invalid):
        await _call(hass, "add_charge", kwh=10, location="home", icon="<img>")
