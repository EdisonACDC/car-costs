"""The first reading of the car's level, asked to Home Assistant's recorder."""

from __future__ import annotations

from datetime import timedelta

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.components.recorder.common import (
    async_wait_recording_done,
)

from custom_components.car_costs import consumption


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations():
    """Not here: the recorder has to be set up before anything else uses hass."""
    yield


async def test_the_recorded_levels(recorder_mock, hass: HomeAssistant) -> None:
    start = dt_util.now() - timedelta(minutes=5)
    for value in ("65", "unavailable", "40", "97"):
        hass.states.async_set("sensor.tank", value)
        await hass.async_block_till_done()
    await async_wait_recording_done(hass)
    found = await consumption.recorded(hass, "sensor.tank", start, dt_util.now())
    assert [value for _when, value in found] == [65, 40, 97]
    assert await consumption.recorded(hass, "sensor.other", start, dt_util.now()) == []
