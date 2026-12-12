"""0.4.0b2: fresh and clear prices, my paid prices, a car created again, better car roles."""

from __future__ import annotations

import re

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from custom_components.car_costs import places, vehicle
from custom_components.car_costs.const import DOMAIN
from custom_components.car_costs.devices import HUB_KEY
from custom_components.car_costs.sources import de

from .fake_car import PREFIX, eid, make_car
from .test_car_costs import BASE, _setup
from .test_map import _at_home, _mock
from .test_phones import APP, _auth, _pair


def _old(**fields):
    """A charge as saved before 0.4.0b1: no mark, no position."""
    return {
        "id": fields.pop("id", "old1"),
        "kind": "charge",
        "kwh": 10.0,
        "total_cost": 4.9,
        "location": "public",
        "date": "2026-12-02",
        "created": "2026-12-02T10:00:00",
        "station": "Muster Handels KG Beispielhausen",
        "source": "receipt",
        **fields,
    }


async def test_prices_paid_before_show(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    tracker = entry.runtime_data
    estimate = 10 * tracker.charge_price("public")
    tracker.data["log"] = [
        _old(),
        _old(id="old2", station="Typed in", source="manual", total_cost=estimate + 1),
        _old(id="old3", station="Only estimated", source="manual", total_cost=estimate),
        _old(id="old4", station="Counted by the car", source="auto", total_cost=9.9),
    ]
    mine = places.my_prices(tracker)
    # without the mark, whatever was entered by hand or read from a receipt counts (0.4.0b3)
    assert sorted(p["name"] for p in mine) == [
        "Muster Handels KG Beispielhausen",
        "Only estimated",
        "Typed in",
    ]  # a typed amount equal to the public price looked like an estimate: it was Muster's
    receipt = next(p for p in mine if p["id"] == "old1")
    assert receipt["price"] == 0.49 and receipt["lat"] is None


def test_a_price_without_a_position_finds_its_station() -> None:
    def charger(name: str, town: str, lat: float):
        return {
            "name": name,
            "operator": name,
            "address": f"Street 1, {town}",
            "lat": lat,
            "lon": 9,
        }

    chargers = [
        charger("Lidl", "Beispielhausen", 49.1),
        charger("Muster Energie", "Beispielhausen", 49.2),
        charger("Stadtwerk Altheim", "Bad Probe", 49.3),
    ]
    paid = [
        {"name": name, "lat": None, "lon": None, "matched": False}
        for name in (
            "Muster Handels KG Beispielhausen",
            "Aldi Beispielhausen",
            "Rewe Bad Probe",
        )
    ]
    places.place_by_name(paid, chargers)
    assert (paid[0]["lat"], paid[0]["matched"]) == (49.2, True)
    assert paid[1]["lat"] is None and paid[2]["lat"] is None


async def test_a_price_is_put_on_the_map(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    tracker = entry.runtime_data
    tracker.data["log"] = [_old(), _old(id="old2", date="2026-11-02", created="2026-11-02T10")]
    await hass.services.async_call(
        DOMAIN,
        "update_entry",
        {"entry_id": "old1", "latitude": 51.6212345678, "longitude": 10.66},
        blocking=True,
    )
    [paid] = places.my_prices(tracker)  # the other charge there is placed by the same name
    assert (paid["lat"], paid["lon"], paid["price"]) == (51.62123, 10.66, 0.49)


async def test_update_time_and_refresh(hass: HomeAssistant, hass_client, aioclient_mock) -> None:
    _at_home(hass)
    entry = await _setup(hass, {**BASE, "tankerkoenig_key": "secret-key"})
    _mock(aioclient_mock)
    client = await hass_client()
    url = f"/api/car_costs/map?config_entry_id={entry.entry_id}&radius=10&center=home"
    first = await (await client.get(url)).json()
    assert first["updated"]["chargers"] and first["updated"]["fuel"]
    asked = len(aioclient_mock.mock_calls)

    # the button asks again, but not more than every half minute
    await client.get(url + "&force=1")
    assert len(aioclient_mock.mock_calls) == asked

    def older(stamp: str | None = None) -> None:
        cache = hass.data[places._CACHE]
        for key, (until, at, kept, value) in list(cache.items()):
            cache[key] = (until, at - places.FORCE_AFTER - 1, stamp or kept, value)
        for area in hass.data[places._AREAS]:
            area["at"] -= places.FORCE_AFTER + 1
            area["stamp"] = stamp or area["stamp"]
        if de._TK in hass.data:  # 0.5.3: Tankerkönig at most once every 5 minutes
            hass.data[de._TK]["last"] -= de.TK_GAP + 1

    older()
    await client.get(url + "&force=1")
    assert len(aioclient_mock.mock_calls) == asked * 2

    # when asking again fails, what is known stays, with its own time
    older("2026-01-01T00:00:00+00:00")
    aioclient_mock.clear_requests()
    aioclient_mock.get(re.compile(r".*"), status=500)
    kept = await (await client.get(url + "&force=1")).json()
    assert kept["chargers"] and kept["fuel"] and kept["errors"] == []
    assert kept["updated"]["chargers"].startswith("2026-01-01")
    assert kept["stale"]["chargers"].startswith("2026-01-01")


async def test_a_car_created_again_keeps_its_phones(
    hass: HomeAssistant, hass_ws_client, hass_client_no_auth
) -> None:
    entry = await _setup(hass)
    client = await hass_client_no_auth()
    token = await _pair(hass, hass_ws_client, client, [entry.entry_id])
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.data[HUB_KEY].gone == {entry.entry_id: entry.title}

    again = await _setup(hass)
    res = await client.get(f"{APP}/cars", headers=_auth(token))
    assert [c["config_entry_id"] for c in await res.json()] == [again.entry_id]


async def test_vehicle_locked_wins_over_doors_locked(hass: HomeAssistant) -> None:
    device = make_car(hass)
    registry = er.async_get(hass)
    source = registry.async_get(eid("binary_sensor", "doors_locked")).config_entry_id
    added = registry.async_get_or_create(
        "binary_sensor",
        "myskoda",
        "vehicle-lock",
        config_entry=hass.config_entries.async_get_entry(source),
        device_id=device,
        suggested_object_id=f"{PREFIX}_veicolo_bloccato",
        original_device_class="lock",
        original_name="Veicolo bloccato",
    )
    assert vehicle.discover(hass, device)["locked"] == added.entity_id


async def test_openings_without_totals_or_unavailable(hass: HomeAssistant) -> None:
    device = make_car(hass)
    registry = er.async_get(hass)
    source = hass.config_entries.async_get_entry(
        registry.async_get(eid("binary_sensor", "doors")).config_entry_id
    )
    single = [
        registry.async_get_or_create(
            "binary_sensor",
            "myskoda",
            key,
            config_entry=source,
            device_id=device,
            suggested_object_id=f"{PREFIX}_{key}",
            original_device_class="door",
        ).entity_id
        for key in ("door_front_left", "door_rear_right")
    ]
    found = vehicle.discover(hass, device)["openings"]
    # each door has its own sensor, so "all doors" goes; "all windows" is the only one there is
    assert set(single) <= set(found) and eid("binary_sensor", "doors") not in found
    assert eid("binary_sensor", "windows") in found

    hass.states.async_set(single[0], "on", {"device_class": "door"})
    hass.states.async_set(single[1], "unavailable", {"device_class": "door"})
    entry = await _setup(hass, {**BASE, "car_device": device})
    state = vehicle.vehicle_state(entry.runtime_data)
    assert len(state["security"]["open"]) == 2  # the left door and the window
    assert state["security"]["openings"] == 4  # not the unavailable door
