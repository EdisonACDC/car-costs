"""0.5.1: the car's own integration not connected.

When MySkoda could not sign in to Škoda, the Car tab lost its battery and its picture without a
word. Now the state says why ("link"), and the app shows it.
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.car_costs import vehicle

from .fake_car import make_car
from .test_car_costs import BASE, _setup


def _source(hass: HomeAssistant, device_id: str):
    device = dr.async_get(hass).async_get(device_id)
    return hass.config_entries.async_get_entry(next(iter(device.config_entries)))


async def test_connected_says_nothing(hass: HomeAssistant) -> None:
    device = make_car(hass)
    entry = await _setup(hass, {**BASE, "car_device": device})
    assert vehicle.vehicle_state(entry.runtime_data)["link"] is None


async def test_sign_in_failed(hass: HomeAssistant, monkeypatch) -> None:
    device = make_car(hass)
    dr.async_get(hass).async_update_device(device, manufacturer="Škoda")
    entry = await _setup(hass, {**BASE, "car_device": device})
    source = _source(hass, device)
    source.mock_state(hass, ConfigEntryState.SETUP_ERROR)
    monkeypatch.setattr(
        type(source), "async_get_active_flows", lambda self, hass, sources: iter([{"flow": 1}])
    )  # Home Assistant asks to sign in again
    link = vehicle.vehicle_state(entry.runtime_data)["link"]
    assert link == {"integration": "Myskoda", "maker": "Škoda", "reason": "auth"}


async def test_not_answering(hass: HomeAssistant) -> None:
    device = make_car(hass)
    entry = await _setup(hass, {**BASE, "car_device": device})
    _source(hass, device).mock_state(hass, ConfigEntryState.SETUP_RETRY)
    assert vehicle.vehicle_state(entry.runtime_data)["link"]["reason"] == "down"


async def test_every_entity_unavailable(hass: HomeAssistant) -> None:
    device = make_car(hass)
    entry = await _setup(hass, {**BASE, "car_device": device})
    for e in er.async_entries_for_device(er.async_get(hass), device):
        hass.states.async_set(e.entity_id, "unavailable")
    state = vehicle.vehicle_state(entry.runtime_data)
    assert state["link"]["reason"] == "down" and state["battery"]["level"] is None
