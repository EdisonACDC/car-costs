"""Charging cards. Names and prices are made up."""

from datetime import date

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from custom_components.car_costs import cards
from custom_components.car_costs.const import DOMAIN

from .test_car_costs import BASE, _setup
from .test_map import _at_home, _mock

CARD = {
    "name": "Muster Card", "network": "Muster pulse, Beta pulse", "monthly_fee": 0,
    "price_ac": 0.50, "price_dc": 0.60, "roaming_ac": 0.70, "roaming_dc": 0.80,
}  # fmt: skip


async def _call(hass: HomeAssistant, service: str, data: dict, response: bool = True):
    return await hass.services.async_call(
        DOMAIN, service, data, blocking=True, return_response=response
    )


async def _card(hass: HomeAssistant, **more) -> str:
    return (await _call(hass, "set_charge_card", {**CARD, **more}))["card"]["id"]


def test_own_network_prices_and_blocking_fee() -> None:
    assert cards.is_own(CARD, "Muster pulse GmbH") and cards.is_own(CARD, None, "BETA-Pulse 3")
    assert not cards.is_own(CARD, "Muster Energie") and not cards.is_own({}, "Muster")
    assert cards.price(CARD, "own", "dc") == 0.60 and cards.price(CARD, "roaming", "ac") == 0.70
    assert cards.price({"price_dc": 0.4}, "own", "ac") == 0.4
    assert cards.penalty(0.2, 60, 90) == 6 and cards.penalty(0.2, 60, 40) == 0
    assert cards.penalty(0, 0, 500) == 0
    card = {"penalty_ac": 0.1, "grace_ac": 240}
    assert cards.penalty_terms(card, "ac") == (0.1, 240)
    assert cards.penalty_terms(card, "ac", {"per_min": 0.3, "grace_min": None}) == (0.3, 240)
    assert cards.penalty_terms({}, "dc") == (0, 0)


def test_the_fee_counts_for_every_month_started() -> None:
    card = {"id": "c", "monthly_fee": 5, "since": "2026-11-20"}
    assert cards.fees_by_month(card, date(2026, 12, 19)) == {"2026-11": 5}
    assert cards.fees({"cards": [card]}, date(2026, 11, 1), date(2027, 1, 20)) == 15
    card["ended"] = "2026-12-25"
    assert cards.fees({"cards": [card]}, date(2026, 11, 1), date(2027, 6, 1)) == 10


async def test_a_charge_costs_what_the_card_says(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    card = await _card(hass)
    base = {"kwh": 10, "card": card}
    own = (await _call(hass, "add_charge", {**base, "station": "Muster pulse Nord"}))["entry"]
    assert (own["card_network"], own["current"], own["total_cost"]) == ("own", "ac", 5.0)
    away = (await _call(hass, "add_charge", {**base, "station": "Other", "current": "dc"}))["entry"]
    assert (away["card_network"], away["total_cost"], away["priced"]) == ("roaming", 8.0, True)
    late = {**base, "duration_min": 90, "penalty_per_min": 0.1, "grace_min": 60}
    fined = (await _call(hass, "add_charge", late))["entry"]
    assert (fined["penalty"], fined["total_cost"]) == (3.0, 10.0)
    # written by hand it stays, also when something else changes later
    typed = (await _call(hass, "add_charge", {**base, "total_cost": 3.33}))["entry"]
    assert typed["total_cost"] == 3.33 and "card_cost" not in typed
    changed = (await _call(hass, "update_entry", {"entry_id": own["id"], "kwh": 20}))["entry"]
    assert changed["total_cost"] == 10.0
    changed = (await _call(hass, "update_entry", {"entry_id": own["id"], "current": "dc"}))["entry"]
    assert changed["total_cost"] == 12.0
    tracker = entry.runtime_data
    tracker.data["log"][0]["image"] = "media-source://x"  # a receipt: its amount wins
    kept = tracker.update(tracker.data["log"][0]["id"], {"current": "ac"})
    assert kept["total_cost"] == tracker.data["log"][0]["total_cost"]
    with pytest.raises(ServiceValidationError):
        await _call(hass, "add_charge", {"kwh": 1, "card": "nope"})


async def test_the_penalty_of_a_station(hass: HomeAssistant) -> None:
    await _setup(hass)
    card = await _card(hass)
    await _call(
        hass, "set_station_penalty",
        {"station": "Other Station", "penalty_per_min": 0.2, "grace_min": 30}, False,
    )  # fmt: skip
    data = {"kwh": 10, "card": card, "station": "other station", "duration_min": 40}
    assert (await _call(hass, "add_charge", data))["entry"]["total_cost"] == 9.0


async def test_fees_statistics_and_deleting(hass: HomeAssistant, hass_ws_client) -> None:
    entry = await _setup(hass, {**BASE, "start_date": "2026-01-01"})
    before = entry.runtime_data.summary().total_savings
    today = dt_util.now().date().isoformat()
    card = await _card(hass, monthly_fee=4, since=today)
    await _call(hass, "add_charge", {"kwh": 10, "card": card, "station": "Muster pulse"})
    s = entry.runtime_data.summary()
    assert s.card_fees == 4
    history = entry.runtime_data.history()
    [row] = history["cards"]
    assert (row["kwh"], row["cost"], row["fee"]) == (10, 5.0, 4)
    assert history["months"][-1]["card_fee"] == 4
    await _call(hass, "delete_charge_card", {"card_id": card}, False)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "car_costs/entries"})
    result = (await client.receive_json())["result"]
    assert result["cards"] == [] and entry.runtime_data.summary().card_fees == 4
    assert before is not None


async def test_the_map_shows_what_each_card_would_ask(
    hass: HomeAssistant, hass_client, aioclient_mock
) -> None:
    _at_home(hass)
    entry = await _setup(hass)
    await _card(hass, network="Operator 2", price_ac=0.30, price_dc=0.35)
    _mock(aioclient_mock)
    client = await hass_client()
    url = f"/api/car_costs/map?config_entry_id={entry.entry_id}&radius=10&center=home"
    data = await (await client.get(url)).json()
    found = {c["name"]: c for c in data["chargers"]}
    offer = found["Operator 2"]["cards"][0]
    assert (offer["network"], offer["ac"], offer["dc"]) == ("own", 0.30, 0.35)
    assert found["Operator 2"]["best_price"] == 0.30
    assert found["Operator 1"]["cards"][0]["network"] == "roaming"
    assert found["Operator 1"]["best_price"] == 0.595  # the public price is the cheaper one
