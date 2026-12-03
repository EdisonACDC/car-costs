"""0.5.0b3: cards switched off, no card as the default of a recognised charge, what was paid
wins, and the comparison with the cards. Names, prices and places are made up."""

from __future__ import annotations

from datetime import date

from homeassistant.core import HomeAssistant

from custom_components.car_costs import cards, places

from .test_auto_charge import _car, _charge, _settle
from .test_b5_cards import _call, _card
from .test_car_costs import _setup


def test_a_card_switched_off_costs_no_fee() -> None:
    data: dict = {"cards": []}
    card = cards.save(data, {"name": "Muster", "monthly_fee": 5, "default": True}, date(2027, 1, 5))
    cards.save(data, {"card_id": card["id"], "active": False}, date(2027, 2, 10))
    assert cards.active(data) == [] and cards.held(data) == [card] and cards.usual(data) is None
    assert list(cards.fees_by_month(card, date(2027, 6, 1))) == ["2027-01", "2027-02"]
    cards.save(data, {"card_id": card["id"], "active": True}, date(2027, 5, 1))
    months = list(cards.fees_by_month(card, date(2027, 6, 1)))
    assert months == ["2027-01", "2027-02", "2027-05"]
    assert cards.offers(data, {"name": "x"}) == []  # no price entered: nothing to offer


async def test_switched_off_it_is_nowhere(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    card = await _card(hass)
    data = entry.runtime_data.data
    station = {"name": "Other", "ac_kw": 22, "dc_kw": None}
    assert cards.offers(data, station) and cards.usual(data)
    await _call(hass, "set_charge_card", {"card_id": card, "active": False})
    assert cards.offers(data, station) == [] and cards.usual(data) is None
    item = (await _call(hass, "add_charge", {"kwh": 10, "total_cost": 4.0}))["entry"]
    assert cards.compare(data, item) is None
    await _call(hass, "set_charge_card", {"card_id": card, "active": True})
    assert cards.compare(data, item) == {"name": "Muster Card", "total": 7.0, "diff": 3.0}


async def test_a_recognised_charge_has_no_card_and_what_was_paid_wins(hass: HomeAssistant) -> None:
    entry = await _car(hass, battery_capacity=20)
    card = await _card(hass, default=True)
    await _charge(hass, 20, 70, "not_home")
    await _settle(hass)
    tracker = entry.runtime_data
    [item] = tracker.data["log"]
    assert "card" not in item  # not the usual one: none until I say so
    assert cards.compare(tracker.data, item) is None  # nothing paid is known yet
    paid = tracker.update(item["id"], {"total_cost": 4.6})
    assert paid and cards.compare(tracker.data, paid) == {
        "name": "Muster Card",
        "total": 7.0,
        "diff": 2.4,
    }
    # choosing a card afterwards does not take the place of what was paid
    kept = tracker.update(item["id"], {"card": card})
    assert kept and kept["total_cost"] == 4.6 and "card_cost" not in kept


async def test_a_card_on_an_estimate_works_it_out(hass: HomeAssistant) -> None:
    entry = await _car(hass, battery_capacity=20)
    card = await _card(hass)
    await _charge(hass, 20, 70, "not_home")
    await _settle(hass)
    tracker = entry.runtime_data
    done = tracker.update(tracker.data["log"][0]["id"], {"card": card})
    assert done and done["total_cost"] == 7.0 and done["card_cost"]


def _way(public, mine, card) -> dict:
    charger = {"price": public, "mine": mine, "cards": [{"best": card}] if card else []}
    places._best_way(charger)
    return charger


def test_the_best_way_to_charge_there() -> None:
    cheaper = _way(None, {"price": 0.46, "card": False}, 0.75)
    assert (cheaper["best_price"], cheaper["direct_wins"]) == (0.46, True)
    card = _way(0.9, None, 0.55)
    assert (card["best_price"], card["direct_wins"]) == (0.55, False)
    with_card = _way(None, {"price": 0.5, "card": True}, 0.75)  # paid with a card: not direct
    assert (with_card["best_price"], with_card["direct_wins"]) == (0.5, False)
    assert _way(0.4, None, None)["direct_wins"] is False
