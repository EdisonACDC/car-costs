"""0.5.1 b4: the options are a menu of sections; helpers for the tests."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType


def fields(result: Any) -> set[str]:
    return {str(k) for k in result["data_schema"].schema}


async def section(hass: HomeAssistant, entry: ConfigEntry, name: str, *answers: dict) -> Any:
    """Open the options, choose a section, send the answers; the last result is returned."""
    r = await hass.config_entries.options.async_init(entry.entry_id)
    assert r["type"] is FlowResultType.MENU and r["step_id"] == "init"
    r = await hass.config_entries.options.async_configure(r["flow_id"], {"next_step_id": name})
    for answer in answers:
        r = await hass.config_entries.options.async_configure(r["flow_id"], answer)
    if r["type"] is FlowResultType.CREATE_ENTRY:
        await hass.async_block_till_done()
    return r


async def saved(hass: HomeAssistant, entry: ConfigEntry, name: str, *answers: dict) -> ConfigEntry:
    """A section sent and saved: the car as it is now."""
    r = await section(hass, entry, name, *answers)
    assert r["type"] is FlowResultType.CREATE_ENTRY, r
    new = hass.config_entries.async_get_entry(entry.entry_id)
    assert new is not None
    return new
