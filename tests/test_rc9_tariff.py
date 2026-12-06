"""0.5.0rc9: the charger's price asked again until it is read.

rc7 kept a price not read for a day, and said why once. Now: a price not read by another version
is asked at once; a price not read is asked again after 5 minutes when the card is opened; each
request goes to the debug log (address, HTTP status, beginning of the answer); the requests carry
a browser's headers from the operator's own site. Made-up answers (tests/fixtures/m8mit)."""

from __future__ import annotations

import logging
from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.car_costs import charge_qr, operator_data

from .test_charges import _car
from .test_rc5 import PILLAR, STATUS, TARIFF, _platform, _scan, pillar_answer


def test_when_the_tariff_is_asked_again() -> None:
    now = dt_util.utcnow()
    at = lambda minutes: (now - timedelta(minutes=minutes)).isoformat()  # noqa: E731
    v = operator_data.TARIFF_VERSION
    assert operator_data.tariff_due({}, now)
    # kept by rc7 (no version), failed a minute ago: asked at once
    assert operator_data.tariff_due({"price": None, "at": at(1), "failed": True}, now)
    # not read: every 5 minutes
    assert not operator_data.tariff_due({"price": None, "at": at(4), "v": v}, now)
    assert operator_data.tariff_due({"price": None, "at": at(5), "v": v}, now)
    # read: once a day, unless the button
    assert not operator_data.tariff_due({"price": 0.35, "at": at(600), "v": v}, now)
    assert operator_data.tariff_due({"price": 0.35, "at": at(600), "v": v}, now, force=True)
    assert operator_data.tariff_due({"price": 0.35, "at": at(24 * 60), "v": v}, now)


async def test_a_price_not_read_is_asked_again_and_logged_each_time(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    caplog,
) -> None:
    caplog.set_level(logging.DEBUG, logger="custom_components.car_costs.operator_data")
    entry = await _car(hass)
    tracker = entry.runtime_data
    aioclient_mock.clear_requests()
    aioclient_mock.get(STATUS, json=pillar_answer())
    aioclient_mock.post(TARIFF, status=503, text="Service temporarily unavailable")
    qr = (await _scan(hass, entry))["qr"]["id"]
    assert operator_data.point(tracker.data, f"{PILLAR}*2")["price"] is None
    assert f"POST {TARIFF} → HTTP 503: Service temporarily unavailable" in caplog.text
    first = caplog.text.count("was not read")
    assert first == 2  # each point

    # the card opened 5 minutes later: asked again, and logged again
    freezer.tick(timedelta(minutes=5))
    _platform(aioclient_mock)
    await charge_qr.live_points(tracker, [qr])
    assert operator_data.point(tracker.data, f"{PILLAR}*2")["price"] == 0.35
    assert operator_data.point(tracker.data, f"{PILLAR}*1")["price"] == 0.49
    assert f"GET {STATUS} → HTTP 200" in caplog.text


async def test_browser_headers_from_the_operators_site(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    entry = await _car(hass)
    _platform(aioclient_mock)
    await _scan(hass, entry)
    assert aioclient_mock.call_count == 3
    for _method, _url, _body, headers in aioclient_mock.mock_calls:
        assert headers["Origin"] == "https://laden.m8mit.de"
        assert headers["Referer"] == "https://laden.m8mit.de/"
        assert headers["Accept"] == "application/json"
        assert headers["User-Agent"].startswith("Mozilla/5.0")


async def test_a_store_of_rc7_is_asked_again_after_the_update(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _car(hass)
    tracker = entry.runtime_data
    _platform(aioclient_mock)
    await _scan(hass, entry)
    for kept in operator_data._all(tracker.data).values():  # as rc7 left it: no version, failed
        for tariff in kept["tariffs"].values():
            tariff.update(price=None, failed=True)
            tariff.pop("v")
    assert operator_data.needs_tariff(tracker.data, f"{PILLAR}*2")
    freezer.tick(timedelta(minutes=1))  # the button: once a minute at most, as the scan
    result = await charge_qr.refresh_all(tracker)
    assert result == {"enabled": True, "points": 1, "prices": 1}
    assert operator_data.point(tracker.data, f"{PILLAR}*2")["price"] == 0.35
    assert not operator_data.needs_tariff(tracker.data, f"{PILLAR}*2")
