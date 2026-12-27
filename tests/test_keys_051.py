"""0.5.1: the keys from the app, the cases seen on a real Home Assistant.

What the app shows of a saved key (``e82f…3097``) was saved as if it were the key; and the same
key could be written for Open Charge Map and Tankerkönig. Pasting over http is in the app
(tools/e2e/keys_051_checks.mjs). All keys here are made up.
"""

from __future__ import annotations

from homeassistant.core import HomeAssistant

from custom_components.car_costs import keys

from .test_car_costs import BASE, _setup
from .test_menu_b4 import FAKE_KEY, OTHER_KEY, SALZBURG, _ask, _ws


def test_the_masked_value_is_never_a_key() -> None:
    assert keys.looks_masked(keys.mask(FAKE_KEY)) and keys.mask(FAKE_KEY) == "e82f…3097"
    assert keys.looks_masked("e82f...3097") and keys.looks_masked(" …97 ")
    assert keys.clean("e82f…3097") is None and keys.clean(FAKE_KEY) == FAKE_KEY
    assert not keys.looks_masked(FAKE_KEY) and not keys.looks_masked(None)


async def test_saving_the_masked_value_changes_nothing(hass: HomeAssistant, hass_ws_client) -> None:
    hass.config.latitude, hass.config.longitude = SALZBURG
    entry = await _setup(hass, {**BASE, "ocm_key": FAKE_KEY})
    client = await _ws(hass, hass_ws_client)
    shown = await _ask(client, {"type": "car_costs/keys", "config_entry_id": entry.entry_id})
    masked = next(k for k in shown["result"]["keys"] if k["id"] == "openchargemap")["masked"]
    for key in (masked, "e82f...3097"):
        for kind in ("car_costs/key_save", "car_costs/key_test"):
            message = {"type": kind, "config_entry_id": entry.entry_id, "source": "openchargemap"}
            reply = await _ask(client, {**message, "key": key})
            assert not reply["success"] and reply["error"]["code"] == "masked"
    await hass.async_block_till_done()
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    assert entry.options.get("ocm_key", entry.data.get("ocm_key")) == FAKE_KEY  # untouched


async def test_the_same_key_for_both_services_is_said(hass: HomeAssistant, hass_ws_client) -> None:
    hass.config.latitude, hass.config.longitude = SALZBURG
    entry = await _setup(hass, {**BASE, "ocm_key": OTHER_KEY})
    client = await _ws(hass, hass_ws_client)
    save = {"type": "car_costs/key_save", "config_entry_id": entry.entry_id}
    reply = await _ask(client, {**save, "source": "tankerkoenig", "key": OTHER_KEY})
    assert reply["error"]["code"] == "same_key"  # 0.5.6b3: twice only when confirmed
    reply = await _ask(
        client, {**save, "source": "tankerkoenig", "key": OTHER_KEY, "confirm": True}
    )
    await hass.async_block_till_done()
    assert reply["success"]  # saved, and said
    shown = {k["id"]: k for k in reply["result"]["keys"]}
    assert shown["tankerkoenig"]["same_as"] == "openchargemap"
    assert shown["openchargemap"]["same_as"] == "tankerkoenig"
    assert OTHER_KEY not in str(reply)
    reply = await _ask(client, {**save, "source": "tankerkoenig", "key": FAKE_KEY})
    await hass.async_block_till_done()
    assert all(k["same_as"] is None for k in reply["result"]["keys"])
