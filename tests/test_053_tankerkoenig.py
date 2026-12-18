"""0.5.3: Tankerkönig asked at most once every 5 minutes, its own words in the log and in the
settings, and never with the key of Home Assistant's own Tankerkönig integration."""

from __future__ import annotations

import logging
import re
from types import SimpleNamespace
from typing import Any

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.car_costs import sources
from custom_components.car_costs.const import CONF_TANKERKOENIG_KEY
from custom_components.car_costs.sources import de
from custom_components.car_costs.sources.base import Held

from .test_map import FUEL

KEY = "11111111-2222-3333-4444-555555555555"  # made up
BERLIN = (52.52, 13.40)
PROVIDER = next(p for p in sources.PROVIDERS if p.id == "tankerkoenig")


def _tracker(hass: HomeAssistant, key: str | None = KEY) -> Any:
    options = {CONF_TANKERKOENIG_KEY: key}
    return SimpleNamespace(hass=hass, opt=options.get, entry=SimpleNamespace(entry_id="demo"))


def _state(tracker: Any) -> dict[str, Any]:
    return next(s for s in sources.status(tracker) if s["id"] == "tankerkoenig")


async def test_at_most_one_request_every_five_minutes(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get(re.compile(r".*tankerkoenig.*"), json=FUEL)
    tracker = _tracker(hass)
    first = await sources._ask(tracker, PROVIDER, *BERLIN, 5, False)
    assert first.items and aioclient_mock.call_count == 1
    _method, _url, _data, _headers = aioclient_mock.mock_calls[0]
    assert "rad=25" in str(_url)  # once for 25 km: moving the map asks nothing more
    for lat, force in ((52.53, False), (52.60, True), (53.50, True)):  # even far, even forced
        await sources._ask(tracker, PROVIDER, lat, 13.40, 5, force)
    assert aioclient_mock.call_count == 1
    assert _state(tracker)["state"] == "ok"
    hass.data[de._TK]["last"] -= de.TK_GAP + 1  # five minutes later
    await sources._ask(tracker, PROVIDER, 53.50, 13.40, 5, False)
    assert aioclient_mock.call_count == 2


async def test_a_blocked_key_is_said_with_tankerkoenigs_words(
    hass: HomeAssistant, aioclient_mock, caplog
) -> None:
    """The words are made up; the key, if Tankerkönig repeats it, never gets out."""
    caplog.set_level(logging.INFO, logger="custom_components.car_costs")
    said = f"Rate limit exceeded for apikey {KEY}, try again later"
    aioclient_mock.get(re.compile(r".*tankerkoenig.*"), json={"ok": False, "message": said})
    tracker = _tracker(hass)
    answer = await sources._ask(tracker, PROVIDER, *BERLIN, 5, False)
    assert isinstance(answer, Held)
    assert "Tankerkönig not available: Rate limit exceeded for apikey ***, try again later" in (
        caplog.text
    )
    assert "asked again in 15 minutes" in caplog.text and KEY not in caplog.text
    shown = _state(tracker)
    assert shown["state"] == "blocked" and shown["said"].startswith("Rate limit exceeded")
    assert shown["until"] and KEY not in str(shown)
    # not asked again before then, wherever the map is
    hass.data[de._TK]["last"] -= de.TK_GAP + 1
    await sources._ask(tracker, PROVIDER, 52.60, 13.40, 5, True)
    assert aioclient_mock.call_count == 1
    # then 30 minutes, and once it answers the stations are back
    hass.data[de._TK]["until"] = 0
    await sources._ask(tracker, PROVIDER, *BERLIN, 5, False)
    assert aioclient_mock.call_count == 2 and "asked again in 30 minutes" in caplog.text
    aioclient_mock.clear_requests()
    aioclient_mock.get(re.compile(r".*tankerkoenig.*"), json=FUEL)
    hass.data[de._TK].update(until=0, last=0)
    answer = await sources._ask(tracker, PROVIDER, *BERLIN, 5, False)
    assert answer.items and _state(tracker)["state"] == "ok" and _state(tracker)["said"] is None


async def test_another_refusal_is_not_called_blocked(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get(re.compile(r".*tankerkoenig.*"), json={"ok": False, "message": "apikey"})
    tracker = _tracker(hass)
    await sources._ask(tracker, PROVIDER, *BERLIN, 5, False)
    shown = _state(tracker)
    assert (shown["state"], shown["said"]) == ("refused", "apikey")


async def test_the_key_of_another_integration_is_never_read(
    hass: HomeAssistant, aioclient_mock
) -> None:
    """HACS review, point 5: Home Assistant's own Tankerkönig integration may be there, with a key
    in its entry; Car Costs asks only with the key it was given itself."""
    entry = MockConfigEntry(domain="tankerkoenig", data={"api_key": KEY})
    entry.add_to_hass(hass)
    aioclient_mock.get(re.compile(r".*tankerkoenig.*"), json=FUEL)
    mine = "99999999-8888-7777-6666-555555555555"
    answer = await sources._ask(_tracker(hass, mine), PROVIDER, *BERLIN, 5, False)
    assert answer.items and aioclient_mock.call_count == 1
    assert aioclient_mock.mock_calls[0][1].query["apikey"] == mine
    # no key of its own: nothing is borrowed from the other integration
    tracker = _tracker(hass, "")
    await sources._ask(tracker, PROVIDER, *BERLIN, 5, False)
    assert aioclient_mock.call_count == 1
    assert _state(tracker)["state"] == "needs_key"
