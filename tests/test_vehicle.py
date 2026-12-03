"""The car's device: finding its entities, its state and the allowed commands."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from custom_components.car_costs import vehicle

from .fake_car import eid, make_car, record_services
from .test_car_costs import BASE, _setup
from .test_phones import APP, _auth, _link, _send

EXPECTED = {
    "image": eid("image", "render_url_main"),
    "location": eid("device_tracker", "location"),
    "odometer": eid("sensor", "milage"),
    "battery": eid("sensor", "battery_percentage"),
    "charge_state": eid("sensor", "charging_state"),
    "charge_power": eid("sensor", "charging_power"),
    "charge_time": eid("sensor", "remaining_charging_time"),
    "range_electric": eid("sensor", "electric_range"),
    "range_fuel": eid("sensor", "combustion_range"),
    "range_total": eid("sensor", "range"),
    "fuel_level": eid("sensor", "fuel_level"),
    "outside_temperature": eid("sensor", "outside_temperature"),
    "climate": eid("climate", "air_conditioning"),
    "charge_switch": eid("switch", "charging"),
    "window_heating": eid("switch", "window_heating"),
    "charge_limit": eid("number", "charge_limit"),
    "lock": eid("lock", "door_lock"),
    "honk_flash": eid("button", "honk_flash"),
    "flash": eid("button", "flash"),
    "refresh": eid("button", "wakeup"),
    "plug": eid("binary_sensor", "charger_connected"),
    "locked": eid("binary_sensor", "doors_locked"),
}
OPENINGS = sorted(eid("binary_sensor", k) for k in ("doors", "windows", "trunk", "bonnet"))


async def test_discovery(hass: HomeAssistant) -> None:
    found = vehicle.discover(hass, make_car(hass))
    assert sorted(found.pop("openings")) == OPENINGS
    assert found == EXPECTED


async def test_discovery_ignores_the_car_name_and_disabled(hass: HomeAssistant) -> None:
    # "mini", "model" and "plug" in the car's own name must not hide anything
    device = make_car(hass, "Mini Model Plug", "mini_model_plug")
    registry = er.async_get(hass)
    registry.async_update_entity(
        "sensor.mini_model_plug_fuel_level", disabled_by=er.RegistryEntryDisabler.USER
    )
    found = vehicle.discover(hass, device)
    assert found["battery"] == "sensor.mini_model_plug_battery_percentage"
    assert found["charge_switch"] == "switch.mini_model_plug_charging"
    assert found["charge_limit"] == "number.mini_model_plug_charge_limit"
    assert "fuel_level" not in found
    assert vehicle.discover(hass, "no-such-device") == {}


def test_charge_categories() -> None:
    for raw, category in (
        ("charging", "charging"),
        ("connect_cable", "unplugged"),
        ("ready_for_charging", "ready"),
        ("conserving", "ready"),
        ("charging_interrupted", "interrupted"),
        ("Not Charging", "ready"),
        ("disconnected", "unplugged"),
        ("unavailable", None),
    ):
        assert vehicle.charge_category(raw) == category, raw


def test_only_changes_are_stored() -> None:
    found = {"battery": "sensor.a", "flash": "button.f", "openings": ["binary_sensor.d"]}
    chosen = {"battery": "sensor.b", "flash": None, "openings": ["binary_sensor.d"]}
    changed = vehicle.overrides_from(found, chosen)
    assert changed == {"battery": "sensor.b", "flash": ""}
    assert vehicle.apply_overrides(found, changed) == {
        "battery": "sensor.b",
        "openings": ["binary_sensor.d"],
    }


async def test_options_flow_links_the_car(hass: HomeAssistant) -> None:
    entry = await _setup(hass, {**BASE, "odometer_entity": None})
    device = make_car(hass)
    flow = hass.config_entries.options
    r = await flow.async_init(entry.entry_id)
    keys = ("name", "purchase_price", "extra_investment", "start_date", "start_odometer")
    r = await flow.async_configure(r["flow_id"], {k: BASE[k] for k in keys})
    r = await flow.async_configure(r["flow_id"], {"electricity_price": 0.3})
    ref = ("ref_name", "ref_fuel", "ref_consumption", "ref_fuel_price", "old_car_sale_price")
    r = await flow.async_configure(r["flow_id"], {k: BASE[k] for k in ref})
    r = await flow.async_configure(r["flow_id"], {})  # payment
    fixed = ("new_tax", "new_insurance", "new_maintenance", "ref_tax", "ref_insurance")
    r = await flow.async_configure(r["flow_id"], {k: BASE[k] for k in (*fixed, "ref_maintenance")})
    assert r["step_id"] == "vehicle"
    r = await flow.async_configure(r["flow_id"], {"car_device": device, "battery_capacity": 19.7})
    assert r["step_id"] == "roles"
    assert "Battery Percentage" in r["description_placeholders"]["found"]
    # accept what was found, but switch the horn off and pick another battery sensor
    chosen = {k: v for k, v in EXPECTED.items() if k not in ("odometer", "honk_flash")}
    chosen["battery"] = eid("sensor", "target_battery_percentage")
    chosen["openings"] = OPENINGS
    r = await flow.async_configure(
        r["flow_id"], {**chosen, "odometer_entity": EXPECTED["odometer"]}
    )
    assert r["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    tracker = entry.runtime_data
    assert tracker.opt("odometer_entity") == EXPECTED["odometer"]
    assert tracker.opt("car_overrides") == {"battery": chosen["battery"], "honk_flash": ""}
    state = vehicle.vehicle_state(tracker)
    assert state["battery"]["level"] == 80
    assert "honk_flash" not in state["commands"]


async def test_state(hass: HomeAssistant) -> None:
    device = make_car(hass)
    entry = await _setup(hass, {**BASE, "car_device": device})
    state = vehicle.vehicle_state(entry.runtime_data)
    assert state["device"] == "Skoda Kodiaq"
    assert state["battery"]["level"] == 40
    assert state["battery"]["state"] == "ready"
    assert state["battery"]["limit"] == {"value": 80.0, "min": 50, "max": 100, "step": 10}
    assert state["range"]["total"] == {"value": 551.0, "unit": "km"}
    assert state["climate"] == {"on": False, "mode": "off", "target": 21, "current": 12}
    assert state["security"]["locked"] is True
    assert state["security"]["needs_code"] is True
    assert state["security"]["open"] == ["Windows"]
    assert state["location"]["home"] is True
    assert "entity_id" not in str(state) and "sensor." not in str(state)


async def test_no_car(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    assert vehicle.has_car(entry.runtime_data) is False


async def test_panel_commands(hass: HomeAssistant, hass_client, hass_ws_client) -> None:
    device = make_car(hass)
    entry = await _setup(hass, {**BASE, "car_device": device})
    calls = record_services(hass)
    client = await hass_client()
    url = "/api/car_costs/vehicle/command"

    async def send(**body):
        return await client.post(url, json={"config_entry_id": entry.entry_id, **body})

    for command, value, expected in (
        ("charge_start", None, ("switch", "turn_on", {})),
        ("charge_stop", None, ("switch", "turn_off", {})),
        ("charge_limit", 90, ("number", "set_value", {"value": 90})),
        ("climate_on", None, ("climate", "set_hvac_mode", {"hvac_mode": "heat_cool"})),
        ("climate_off", None, ("climate", "set_hvac_mode", {"hvac_mode": "off"})),
        ("window_heating_on", None, ("switch", "turn_on", {})),
        ("lock", None, ("lock", "lock", {})),
        ("honk_flash", None, ("button", "press", {})),
        ("flash", None, ("button", "press", {})),
    ):
        calls.clear()
        res = await send(command=command, value=value)
        assert res.status == 200, (command, await res.text())
        assert (await res.json())["status"] == "ok"
        domain, service, data = expected
        assert (calls[0].domain, calls[0].service) == (domain, service), command
        assert {k: v for k, v in calls[0].data.items() if k != "entity_id"} == data
        assert calls[0].context.user_id

    # the lock's code goes to the lock and nowhere else
    calls.clear()
    res = await send(command="unlock", code="4321")
    assert res.status == 200 and calls[0].data["code"] == "4321"
    tracker = entry.runtime_data
    assert "4321" not in str(tracker.data)
    assert [a["what"] for a in tracker.data["activity"]][-1] == "unlock"

    # nothing but the list, and the limit stays within the entity's range
    for body in (
        {"command": "switch.turn_on"},
        {"command": "homeassistant.restart"},
    ):
        calls.clear()
        res = await send(**body)
        assert res.status == 404 and not calls
    for value in (20, 120, "90", True, None):
        res = await send(command="charge_limit", value=value)
        assert res.status == 422, value
    assert not calls

    state = await (
        await client.get(f"/api/car_costs/vehicle?config_entry_id={entry.entry_id}")
    ).json()
    assert state["can_control"] is True and state["activity"][0]["who"]

    # live: only the car's own entities send an update
    ws = await hass_ws_client(hass)
    await ws.send_json(
        {"id": 1, "type": "car_costs/vehicle_subscribe", "config_entry_id": entry.entry_id}
    )
    assert (await ws.receive_json())["success"]
    assert (await ws.receive_json())["event"]["battery"]["level"] == 40
    hass.states.async_set("sensor.something_else", "1")
    hass.states.async_set(eid("sensor", "battery_percentage"), "41", {"unit_of_measurement": "%"})
    assert (await ws.receive_json())["event"]["battery"]["level"] == 41


async def test_phone_needs_the_car_permission(
    hass: HomeAssistant, hass_ws_client, hass_client_no_auth
) -> None:
    device = make_car(hass)
    entry = await _setup(hass, {**BASE, "car_device": device})
    calls = record_services(hass)
    hass.config.external_url = "https://ha.example.com"
    client = await hass_client_no_auth()
    ws = await hass_ws_client(hass)
    token = await _link(ws, [entry.entry_id], "edit")
    phone = (await (await client.post(f"{APP}/activate", json={"token": token})).json())["token"]
    body = {"config_entry_id": entry.entry_id, "command": "unlock", "code": "4321"}

    # even a phone that may edit everything cannot command the car without that permission
    state = await (await client.get(f"{APP}/vehicle", headers=_auth(phone))).json()
    assert state["can_control"] is False and "activity" not in state
    res = await client.post(f"{APP}/vehicle/command", json=body, headers=_auth(phone))
    assert res.status == 403 and not calls
    me = await (await client.get(f"{APP}/me", headers=_auth(phone))).json()
    assert me["control"] is False

    await _send(ws, {"type": "car_costs/phones"})
    linked = (await ws.receive_json())["result"]["devices"][0]
    assert linked["control"] is False
    await _send(ws, {"type": "car_costs/phone_update", "device_id": linked["id"], "control": True})
    assert (await ws.receive_json())["result"]["devices"][0]["control"] is True

    res = await client.post(f"{APP}/vehicle/command", json=body, headers=_auth(phone))
    assert res.status == 200 and calls[0].service == "unlock"
    assert entry.runtime_data.data["activity"][-1]["who"] == "iPhone Marius"
    for bad in ({"command": "light.turn_on"}, {"command": 5}, {}):
        res = await client.post(
            f"{APP}/vehicle/command",
            json={"config_entry_id": entry.entry_id, **bad},
            headers=_auth(phone),
        )
        assert res.status in (404, 422)
    assert len(calls) == 1
    # without a token nothing at all
    assert (await client.get(f"{APP}/vehicle")).status == 401

    # a failing car: the phone gets a code, never the car's message
    async def broken(_call):
        raise HomeAssistantError("VIN TMB123 refused the S-PIN code 9999")

    hass.services.async_register("lock", "unlock", broken)
    res = await client.post(
        f"{APP}/vehicle/command", json={**body, "code": "9999"}, headers=_auth(phone)
    )
    text = await res.text()
    assert res.status == 422 and "TMB123" not in text and "9999" not in text
    assert (await res.json())["error"] == "wrong_code"
