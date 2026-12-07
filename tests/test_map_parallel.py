"""0.5.1b5: the map no longer waits for a slow Overpass.

In Vercelli, with a valid Open Charge Map key, the chargers came after about a minute: Open
Charge Map was asked only once OpenStreetMap had answered, and OpenStreetMap waited for GitHub
and then for three Overpass tries of 25 s each (that day 502 and "not JSON"). Now every source
is asked at once, the map takes what came within a few seconds, and the rest comes at the next
ask; Overpass has 8 s in all.
"""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

import pytest
from homeassistant.core import HomeAssistant

from custom_components.car_costs import sources
from custom_components.car_costs.const import CONF_OCM_KEY
from custom_components.car_costs.sources import osm
from custom_components.car_costs.sources.base import Answer, SourceError

from .conftest import ALL_PROVIDERS

VERCELLI = (45.32, 8.42)
DEMO_KEY = "demo0000000000000000000000000000key"


def _tracker(hass: HomeAssistant, key: str | None = DEMO_KEY) -> Any:
    options = {CONF_OCM_KEY: key}
    return SimpleNamespace(hass=hass, opt=options.get, entry=SimpleNamespace(entry_id="demo-entry"))


def _charger(name: str, lat: float, lon: float) -> dict[str, Any]:
    return {"id": name, "name": name, "lat": lat, "lon": lon, "plugs": [], "price": None}


class Sources:
    """Open Charge Map answers at once; OpenStreetMap only when let go."""

    def __init__(self) -> None:
        self.osm_go = asyncio.Event()
        self.asked: list[str] = []
        self.ocm_while_osm_asking = False

    async def ask(self, tracker, provider, lat, lon, radius, force):
        self.asked.append(provider.id)
        if provider.id == "openchargemap":
            self.ocm_while_osm_asking = "openstreetmap" in self.asked and not self.osm_go.is_set()
            item = _charger("OCM Corso", lat + 0.01, lon)
        elif provider.id == "openstreetmap":
            await self.osm_go.wait()
            item = _charger("OSM Piazza", lat - 0.02, lon)
        else:
            return Answer([])
        return Answer([{**item, "provider": provider.id}], "2026-12-07T08:00:00+00:00")


@pytest.fixture
def slow_osm(monkeypatch) -> Sources:
    fake = Sources()
    _with_osm(monkeypatch)
    monkeypatch.setattr(sources, "_ask", fake.ask)
    return fake


def _with_osm(monkeypatch) -> None:
    """OpenStreetMap is let in (conftest leaves it out); nothing reaches the network here."""
    kept = tuple(p for p in ALL_PROVIDERS if p.id != "ladesaeulenregister")
    monkeypatch.setattr(sources, "PROVIDERS", kept)


async def test_open_charge_map_is_shown_without_waiting_for_overpass(
    hass: HomeAssistant, slow_osm: Sources
) -> None:
    tracker = _tracker(hass)
    started = asyncio.get_running_loop().time()
    found, used, errors, _at, _old, pending = await sources.collect(
        tracker, "charger", *VERCELLI, 10, wait=0.2
    )
    assert asyncio.get_running_loop().time() - started < 1
    assert [c["name"] for c in found] == ["OCM Corso"]
    assert used == ["openchargemap"] and pending == ["openstreetmap"]
    assert "chargers_need_key" not in errors  # OpenStreetMap is still asking: nothing to say yet
    assert slow_osm.ocm_while_osm_asking  # asked together, not one after the other

    # a second ask while Overpass is still busy: the same task, not a second question
    *_, pending = await sources.collect(tracker, "charger", *VERCELLI, 10, wait=0.05)
    assert pending == ["openstreetmap"] and slow_osm.asked.count("openstreetmap") == 1

    slow_osm.osm_go.set()
    await hass.async_block_till_done()
    found, used, errors, *_rest, pending = await sources.collect(
        tracker, "charger", *VERCELLI, 10, wait=0.2
    )
    assert sorted(c["name"] for c in found) == ["OCM Corso", "OSM Piazza"]
    assert pending == [] and set(used) == {"openchargemap", "openstreetmap"}


async def test_without_wait_every_source_is_waited_for(
    hass: HomeAssistant, slow_osm: Sources
) -> None:
    """The alerts and the place of a charge run by themselves: they want every answer."""
    tracker = _tracker(hass)
    hass.loop.call_later(0.3, slow_osm.osm_go.set)
    found, used, *_rest = await sources.around(tracker, "charger", *VERCELLI, 10)
    assert sorted(c["name"] for c in found) == ["OCM Corso", "OSM Piazza"]
    assert len(_rest) == 3  # the same five things as before


async def test_nothing_yet_is_said_as_loading_not_as_none(
    hass: HomeAssistant, slow_osm: Sources
) -> None:
    tracker = _tracker(hass, key=None)  # no key: only OpenStreetMap, still asking
    found, _used, errors, *_rest, pending = await sources.collect(
        tracker, "charger", *VERCELLI, 10, wait=0.1
    )
    assert found == [] and pending == ["openstreetmap"]
    assert "chargers_need_key" not in errors
    slow_osm.osm_go.set()
    await hass.async_block_till_done()


async def test_a_failing_source_is_said_when_it_has_failed(
    hass: HomeAssistant, monkeypatch
) -> None:
    async def ask(tracker, provider, lat, lon, radius, force):
        if provider.id == "openstreetmap":
            return SourceError("Overpass not available")
        return Answer([_charger("OCM Corso", lat, lon) | {"provider": provider.id}])

    _with_osm(monkeypatch)
    monkeypatch.setattr(sources, "_ask", ask)
    *_rest, errors, _at, _old, pending = await sources.collect(
        _tracker(hass), "charger", *VERCELLI, 10, wait=1
    )
    assert pending == [] and "osm_unavailable" in errors


async def test_overpass_has_eight_seconds_for_all_its_tries(
    hass: HomeAssistant, monkeypatch, caplog
) -> None:
    clock = [1000.0]
    waits: list[float] = []

    async def post(url: str, body: str, patience: float = osm.QUERY_TIMEOUT):
        waits.append(patience)
        clock[0] += patience  # it never answers
        raise osm.Busy("timeout")

    state = osm.state(hass)
    monkeypatch.setattr(state, "_post", post)
    monkeypatch.setattr(osm.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(osm, "BUSY_WAIT", 0)
    with pytest.raises(SourceError):
        await state.fetch("[out:json];")
    assert osm.QUERY_TIMEOUT == 8 and osm.OVERPASS_BUDGET == 8
    assert waits == [8]  # one try used the 8 s: no second and third of 25 s each
    assert "no answer within 8 s" in caplog.text


async def test_a_fast_error_leaves_time_for_the_other_instance(
    hass: HomeAssistant, monkeypatch
) -> None:
    clock = [1000.0]
    waits: list[float] = []

    async def post(url: str, body: str, patience: float = osm.QUERY_TIMEOUT):
        waits.append(patience)
        clock[0] += 0.5 if len(waits) == 1 else 6  # 502 at once, then a slow one
        raise osm.Busy("HTTP 502")

    state = osm.state(hass)
    monkeypatch.setattr(state, "_post", post)
    monkeypatch.setattr(osm.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(osm, "BUSY_WAIT", 0)
    with pytest.raises(SourceError):
        await state.fetch("[out:json];")
    assert waits == [8, 7.5, 1.5]  # each try gets what is left of the 8 s
