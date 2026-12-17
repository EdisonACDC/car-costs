"""0.5.4b1: what changes the settings is for administrators (HACS review, point 6)."""

from __future__ import annotations

import pytest
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import Unauthorized

from custom_components.car_costs.const import DOMAIN

from .test_car_costs import _setup

CALLS = (
    ("set_payment_plan", {"pay_count": 12}),
    ("set_charge_qr_options", {"radius_m": 100}),
)


@pytest.mark.parametrize(("service", "data"), CALLS)
async def test_a_user_who_is_not_an_administrator_cannot_change_the_settings(
    hass: HomeAssistant, hass_read_only_user, service: str, data: dict
) -> None:
    entry = await _setup(hass)
    before = dict(entry.options)
    with pytest.raises(Unauthorized):
        await hass.services.async_call(
            DOMAIN, service, data, blocking=True, context=Context(user_id=hass_read_only_user.id)
        )
    assert dict(entry.options) == before


@pytest.mark.parametrize(("service", "data"), CALLS)
async def test_an_administrator_and_the_integration_itself_can(
    hass: HomeAssistant, hass_admin_user, service: str, data: dict
) -> None:
    await _setup(hass)
    # the app of a phone is checked by its own permission, and calls with no user
    await hass.services.async_call(DOMAIN, service, data, blocking=True)
    await hass.services.async_call(
        DOMAIN, service, data, blocking=True, context=Context(user_id=hass_admin_user.id)
    )


async def test_adding_costs_stays_open_to_every_user(
    hass: HomeAssistant, hass_read_only_user
) -> None:
    entry = await _setup(hass)
    await hass.services.async_call(
        DOMAIN,
        "add_refuel",
        {"liters": 10, "total_cost": 17.5},
        blocking=True,
        context=Context(user_id=hass_read_only_user.id),
    )
    assert len(entry.runtime_data.data["log"]) == 1
