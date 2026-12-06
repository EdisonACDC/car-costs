"""0.5.0b2: where the car was parked, since when, and when that is not up to date."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.car_costs import geocode, parking, places, sources, vehicle

from .fake_car import eid, make_car
from .test_car_costs import BASE, _setup

TRACKER = eid("device_tracker", "location")
ODOMETER = eid("sensor", "milage")
LOCK = eid("lock", "door_lock")
HOME = (48.0, 9.0)
NEAR = (48.00018, 9.0)  # 20 m from home
AWAY = (48.03, 9.0)  # 3.3 km


def _at(hass: HomeAssistant, spot, state: str = "not_home", **attributes) -> None:
    hass.states.async_set(TRACKER, state, {"latitude": spot[0], "longitude": spot[1], **attributes})


async def _car(hass: HomeAssistant, spot=AWAY, **options):
    hass.config.latitude, hass.config.longitude = HOME
    device = make_car(hass)
    _at(hass, spot)
    entry = await _setup(hass, {**BASE, "car_device": device, **options})
    return entry.runtime_data


def _where(tracker):
    return vehicle.vehicle_state(tracker)["location"]


async def test_twenty_metres_from_home_is_home(hass: HomeAssistant) -> None:
    tracker = await _car(hass, NEAR)
    found = _where(tracker)
    assert found["home"] is True and found["state"] == "not_home"  # a tiny home zone
    assert found["status"] == "parked" and found["km_home"] == 0.0
    assert found["at"] == hass.states.get(TRACKER).last_updated.isoformat()
    assert found["brand"] == "" and found["stale"] is False


async def test_the_time_of_a_parking_survives_a_restart(hass: HomeAssistant, freezer) -> None:
    tracker = await _car(hass)
    first = _where(tracker)
    assert first["home"] is False and first["km_home"] == 3.3
    freezer.tick(timedelta(hours=2))
    hass.states.async_set(TRACKER, "unavailable")
    await hass.async_block_till_done()
    gone = _where(tracker)  # no position now: the last parking is shown
    assert (gone["status"], gone["lat"], gone["at"]) == ("last", AWAY[0], first["at"])
    _at(hass, AWAY)  # the same position again, as after a restart
    await hass.async_block_till_done()
    assert _where(tracker)["at"] == first["at"]
    freezer.tick(timedelta(minutes=30))
    _at(hass, NEAR)
    await hass.async_block_till_done()
    assert _where(tracker)["at"] > first["at"]


async def test_a_time_said_by_the_tracker_wins(hass: HomeAssistant) -> None:
    tracker = await _car(hass)
    _at(hass, AWAY, car_captured="2026-01-02T17:46:00+00:00")
    await hass.async_block_till_done()
    tracker.data.pop(parking.KEY)
    assert _where(tracker)["at"] == "2026-01-02T17:46:00+00:00"
    _at(hass, AWAY, car_captured="2026-01-03T08:00:00+00:00")  # parked there again
    await hass.async_block_till_done()
    assert _where(tracker)["at"] == "2026-01-03T08:00:00+00:00"


async def test_km_or_lock_change_but_not_the_position(hass: HomeAssistant, freezer) -> None:
    tracker = await _car(hass)
    km = dict(hass.states.get(ODOMETER).attributes)
    lock = dict(hass.states.get(LOCK).attributes)
    # what arrives together with the parking belongs to it
    freezer.tick(timedelta(minutes=3))
    hass.states.async_set(ODOMETER, "12350", km)
    await hass.async_block_till_done()
    assert _where(tracker)["stale"] is False
    # the same lock again later (a restart) is no change
    freezer.tick(timedelta(hours=1))
    hass.states.async_set(LOCK, "unavailable", lock)
    hass.states.async_set(LOCK, "locked", lock)
    await hass.async_block_till_done()
    assert _where(tracker)["stale"] is False
    hass.states.async_set(ODOMETER, "12380", km)
    await hass.async_block_till_done()
    assert _where(tracker)["stale"] is True
    _at(hass, NEAR)  # now the position follows
    await hass.async_block_till_done()
    assert _where(tracker)["stale"] is False
    freezer.tick(timedelta(hours=1))
    hass.states.async_set(LOCK, "unlocked", lock)
    await hass.async_block_till_done()
    assert _where(tracker)["stale"] is True
    freezer.tick(timedelta(hours=3))  # unlocked and nothing else: it may well still be there
    assert _where(tracker)["stale"] is False


def _add(hass: HomeAssistant, domain: str, key: str, state: str, device_class=None, **attrs):
    registry = er.async_get(hass)
    device = registry.async_get(TRACKER).device_id
    entry = registry.async_get_or_create(
        domain,
        "myskoda",
        f"extra_{key}",
        device_id=device,
        suggested_object_id=f"demo_car_{key}",
        translation_key=key,
        original_device_class=device_class,
    )
    hass.states.async_set(entry.entity_id, state, attrs)
    return entry.entity_id


async def test_driving_and_a_newer_trip(hass: HomeAssistant, freezer) -> None:
    hass.config.latitude, hass.config.longitude = HOME
    device = make_car(hass)
    dr.async_get(hass).async_update_device(device, manufacturer="Acme")
    _at(hass, AWAY)
    motion = _add(hass, "binary_sensor", "vehicle_in_motion", "off", "moving")
    trip = _add(hass, "sensor", "last_trip_end", "unknown", "timestamp")
    found = vehicle.discover(hass, device)
    assert (found["motion"], found["last_trip"]) == (motion, trip)
    tracker = (await _setup(hass, {**BASE, "car_device": device})).runtime_data
    assert _where(tracker)["status"] == "parked" and _where(tracker)["brand"] == "Acme"
    hass.states.async_set(motion, "on")
    assert _where(tracker)["status"] == "driving"
    hass.states.async_set(motion, "off")
    freezer.tick(timedelta(hours=1))
    later = (parking.dt_util.utcnow()).isoformat()
    hass.states.async_set(trip, later)
    assert _where(tracker)["status"] == "driving"  # a trip after this parking
    _at(hass, NEAR)
    await hass.async_block_till_done()
    assert _where(tracker)["status"] == "parked"


async def test_the_map_shows_the_same_position(hass: HomeAssistant, monkeypatch) -> None:
    tracker = await _car(hass)

    async def nothing(*args, **kwargs):
        return [], [], [], None, False

    monkeypatch.setattr(sources, "around", nothing)
    hass.states.async_set(TRACKER, "unknown")
    car = (await places.map_data(tracker, 10, "car"))["car"]
    assert (car["lat"], car["status"]) == (AWAY[0], "last") and car["at"]


async def test_the_address_only_when_switched_on(hass: HomeAssistant, monkeypatch) -> None:
    asked: list[dict] = []

    async def answer(hass_, url, params):
        asked.append(params)
        return {"address": {"road": "Via Prova", "house_number": "7", "town": "Borgo Esempio"}}

    monkeypatch.setattr(places, "_get_json", answer)
    tracker = await _car(hass)
    assert _where(tracker)["address"] is None
    await hass.async_block_till_done()
    assert asked == []  # off by default: the position stays at home
    hass.config_entries.async_update_entry(tracker.entry, options={"car_address": True})
    await hass.async_block_till_done()
    tracker = tracker.entry.runtime_data
    drawn: list[int] = []
    tracker.async_add_activity_listener(lambda: drawn.append(1))
    _where(tracker)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert _where(tracker)["address"] == "Via Prova, Borgo Esempio"
    assert len(asked) == 1 and (asked[0]["lat"], asked[0]["lon"]) == ("48.0300", "9.0000")
    assert drawn
    _at(hass, NEAR)  # at home nothing is asked
    await hass.async_block_till_done(wait_background_tasks=True)
    assert _where(tracker)["address"] is None and len(asked) == 1
    assert geocode.short_address({"error": "Unable to geocode"}) == ""
