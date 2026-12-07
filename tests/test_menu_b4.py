"""0.5.1 b4: the options are a menu of sections, and the map's keys can be set from the app.

Made-up keys and cars only."""

from __future__ import annotations

import logging
import re
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.car_costs import keys, sources
from custom_components.car_costs.config_flow import SECTIONS
from custom_components.car_costs.sources import ocm

from .fake_car import make_car
from .flows import fields, saved, section
from .test_car_costs import BASE, _setup

SALZBURG = (47.8, 13.05)  # Austria: no national source, so Open Charge Map stands in
FAKE_KEY = "e82f0000-demo-0000-0000-00000000" + "3097"
OTHER_KEY = "a1b2c3d4-demo-key0-0000-0000beef"
FULL = {
    **BASE,
    "compare": "old_car",
    "vehicle_type": "phev",
    "currency": "EUR",
    "ocm_key": "old-demo-key-0000",
    "tankerkoenig_key": "tk-demo-key-1111",
    "sources_off": ["mimit"],
    "battery_capacity": 25.0,
    "charge_efficiency": 88,
    "car_ac_kw": 7.4,
    "car_dc_kw": 0,
    "tank_capacity": 50.0,
    "car_address": True,
    "show_panel": True,
    "show_tco": True,
    "own_years": 9,
    "pay_down": 5000,
    "pay_count": 36,
    "pay_amount": 400,
    "pay_balloon": 12600,
    "pay_first": "2026-01-05",
    "new_tax_due": "2027-03-01",
    "ref_repairs": 300,
    "new_depreciation": 1500,
    "away_price": 0.59,
    "ev_consumption": 21.5,
}


def _all(entry) -> dict[str, Any]:
    """What the car uses: the options over the first data; empty values count as none."""
    return {k: v for k, v in {**entry.data, **entry.options}.items() if v not in (None, "")}


def _as_shown(result) -> dict[str, Any]:
    """What the form shows already filled in: sending it back changes nothing."""
    answer = {}
    for key in result["data_schema"].schema:
        if key.description and "suggested_value" in key.description:
            answer[str(key)] = key.description["suggested_value"]
        elif callable(key.default):  # voluptuous keeps a default as a function
            answer[str(key)] = key.default()
    return answer


async def test_the_options_open_on_a_menu(hass: HomeAssistant) -> None:
    entry = await _setup(hass, FULL)
    r = await hass.config_entries.options.async_init(entry.entry_id)
    assert r["type"] is FlowResultType.MENU
    assert r["menu_options"] == list(SECTIONS)  # no car device: no "what was found"
    assert SECTIONS == ("car", "compare", "purchase", "fixed", "energy", "keys", "map", "app")
    entry = await saved(hass, entry, "map", {"car_address": False})  # one step and saved
    assert entry.options["car_address"] is False


async def test_the_menu_has_the_car_found_with_a_device(hass: HomeAssistant) -> None:
    device = make_car(hass)
    entry = await _setup(hass, {**FULL, "car_device": device})
    r = await hass.config_entries.options.async_init(entry.entry_id)
    assert r["menu_options"][:2] == ["car", "roles"]


async def test_only_the_ocm_key_in_one_step_the_rest_untouched(hass: HomeAssistant) -> None:
    entry = await _setup(hass, FULL)
    before = _all(entry)
    r = await section(hass, entry, "keys")
    assert fields(r) == {"ocm_key", "tankerkoenig_key", "sources_on"}
    assert "get a free key" in str(r.get("description_placeholders")) or r[
        "description_placeholders"
    ]["ocm_link"].startswith("https://openchargemap.org/")
    shown = _as_shown(r)
    r = await hass.config_entries.options.async_configure(
        r["flow_id"], {**shown, "ocm_key": f"  {FAKE_KEY} "}
    )
    assert r["type"] is FlowResultType.CREATE_ENTRY  # one "Submit"
    await hass.async_block_till_done()
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    after = _all(entry)
    assert after.pop("ocm_key") == FAKE_KEY  # without the spaces
    before.pop("ocm_key")
    assert after == before


@pytest.mark.parametrize("name", [*SECTIONS, "roles"])
async def test_each_section_sent_as_shown_changes_nothing(hass: HomeAssistant, name: str) -> None:
    """Regression on every field: a section opened and sent again leaves all values as they were."""
    device = make_car(hass)
    entry = await _setup(hass, {**FULL, "car_device": device, "car_overrides": {}})
    before = _all(entry)
    r = await section(hass, entry, name)
    answers = 0
    while r["type"] is FlowResultType.FORM and answers < 3:  # compare: then the other car
        r = await hass.config_entries.options.async_configure(r["flow_id"], _as_shown(r))
        answers += 1
    assert r["type"] is FlowResultType.CREATE_ENTRY, r
    await hass.async_block_till_done()
    after = _all(hass.config_entries.async_get_entry(entry.entry_id))
    if name == "roles":  # what was found is written down as such: nothing changed by hand
        after.pop("car_overrides", None)
        before.pop("car_overrides", None)
        if "odometer_entity" not in before:
            after.pop("odometer_entity", None)
    assert after == before


def test_a_key_is_shown_masked() -> None:
    assert keys.mask(FAKE_KEY) == "e82f…3097"
    assert keys.mask("") == ""
    assert keys.mask("abc12") == "…12"
    assert keys.clean("  x-1  ") == "x-1"
    assert keys.clean("two words") is None and keys.clean("") is None


async def _ws(hass, hass_ws_client, token=None):
    return await (hass_ws_client(hass, token) if token else hass_ws_client(hass))


async def _ask(client, message: dict) -> dict:
    await client.send_json_auto_id(message)
    return await client.receive_json()


async def test_keys_from_the_app_test_save_and_remove(
    hass: HomeAssistant, hass_ws_client, hass_client, aioclient_mock, caplog
) -> None:
    caplog.set_level(logging.DEBUG, logger="custom_components.car_costs")
    hass.config.latitude, hass.config.longitude = SALZBURG
    entry = await _setup(hass, {**BASE, "ocm_key": OTHER_KEY})
    # the key in use was refused: the source is off until the restart (as in 0.5 rc 7)
    hass.data.setdefault(ocm.BAD_KEYS, {})["openchargemap"] = OTHER_KEY
    client = await _ws(hass, hass_ws_client)
    reply = await _ask(client, {"type": "car_costs/keys", "config_entry_id": entry.entry_id})
    shown = {k["id"]: k for k in reply["result"]["keys"]}
    assert shown["openchargemap"]["masked"] == "a1b2…beef"
    assert shown["openchargemap"]["state"] == "bad_key"
    assert shown["tankerkoenig"]["has_key"] is False
    assert OTHER_KEY not in str(reply)  # never whole

    aioclient_mock.get(
        re.compile(r".*openchargemap.*key=" + FAKE_KEY + ".*"), json=[{"ID": 1}], status=200
    )
    aioclient_mock.get(re.compile(r".*openchargemap.*"), status=403)
    test = {"type": "car_costs/key_test", "config_entry_id": entry.entry_id}
    reply = await _ask(client, {**test, "source": "openchargemap", "key": "wrong-demo-key"})
    assert reply["result"] == {"ok": False, "status": 403}
    reply = await _ask(client, {**test, "source": "openchargemap", "key": FAKE_KEY})
    assert reply["result"] == {"ok": True}

    save = {"type": "car_costs/key_save", "config_entry_id": entry.entry_id}
    reply = await _ask(client, {**save, "source": "openchargemap", "key": f" {FAKE_KEY} "})
    await hass.async_block_till_done()
    assert reply["success"], reply
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    assert entry.options["ocm_key"] == FAKE_KEY
    assert "openchargemap" not in hass.data.get(ocm.BAD_KEYS, {})
    state = next(s for s in sources.status(entry.runtime_data) if s["id"] == "openchargemap")
    assert state["state"] not in ("bad_key", "needs_key")
    assert FAKE_KEY not in str(reply)
    # the source is used at once, without restarting
    http = await hass_client()
    url = f"/api/car_costs/map?config_entry_id={entry.entry_id}&radius=10&center=home"
    await http.get(url)
    asked = [str(c[1]) for c in aioclient_mock.mock_calls if "openchargemap" in str(c[1])]
    assert any(FAKE_KEY in a for a in asked[2:])  # after the two tests

    reply = await _ask(client, {**save, "source": "openchargemap", "key": None})  # removed
    await hass.async_block_till_done()
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    assert entry.options["ocm_key"] is None
    assert {k["id"]: k for k in reply["result"]["keys"]}["openchargemap"]["has_key"] is False
    ours = " ".join(r.getMessage() for r in caplog.records if "car_costs" in r.name)
    assert FAKE_KEY not in ours and OTHER_KEY not in ours  # never in the log


async def test_tankerkoenig_refuses_with_ok_false(
    hass: HomeAssistant, hass_ws_client, aioclient_mock
) -> None:
    entry = await _setup(hass)
    aioclient_mock.get(re.compile(r".*tankerkoenig.*"), json={"ok": False, "message": "apikey"})
    client = await _ws(hass, hass_ws_client)
    reply = await _ask(
        client,
        {
            "type": "car_costs/key_test",
            "config_entry_id": entry.entry_id,
            "source": "tankerkoenig",
            "key": OTHER_KEY,
        },
    )
    assert reply["result"] == {"ok": False, "status": 200}


async def test_keys_only_for_administrators(
    hass: HomeAssistant, hass_ws_client, hass_read_only_access_token
) -> None:
    entry = await _setup(hass, {**BASE, "ocm_key": OTHER_KEY})
    client = await _ws(hass, hass_ws_client, hass_read_only_access_token)
    for message in (
        {"type": "car_costs/keys"},
        {"type": "car_costs/key_test", "source": "openchargemap", "key": "x"},
        {"type": "car_costs/key_save", "source": "openchargemap", "key": "x"},
    ):
        reply = await _ask(client, {**message, "config_entry_id": entry.entry_id})
        assert reply["error"]["code"] == "unauthorized"
    assert entry.options.get("ocm_key") is None and entry.data["ocm_key"] == OTHER_KEY
