"""0.5.0rc2: PDF receipts by hand (read, never kept, already registered), the receipt's own number
never a card's, a QR that replaced the old one, and the operator's page asked after "Start and
pay". Operators, charge points, receipt numbers and amounts are made up."""

from __future__ import annotations

import aiohttp
import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.car_costs import charge_qr, receipt
from custom_components.car_costs.const import DOMAIN

from .test_charge_qr import LINK, STATION
from .test_charges import _car
from .test_receipt_retry import _ai

EVSE = "DE*ZZZ*E0004242CS0002*01"
READ = {
    "kind": "charge",
    "kwh": 13.56,
    "total_cost": 6.64,
    "date": "2026-12-03",
    "station": "Ladepark Erfunden",
    "time_start": "16:42",
    "time_end": "17:30",
    "evse_id": EVSE,
    "receipt_number": "ZZ-2026-004242",
}


def _pdf() -> aiohttp.FormData:
    form = aiohttp.FormData()
    form.add_field("file", b"%PDF-1.4 invented", filename="r.pdf", content_type="application/pdf")
    return form


@pytest.mark.parametrize(
    ("value", "kept"),
    [
        ("ZZ-2026-004242", "ZZ-2026-004242"),
        (" r 2026/77 ", "R2026/77"),
        ("4111 1111 1111 1111", None),  # a card number (it passes the cards' check)
        ("4111111111111111", None),
        ("**** **** **** 1234", None),  # masked
        ("XXXX1234", None),
        ("DE89 3704 0044 0532 0130 00", None),  # an IBAN
        ("", None),
        (None, None),
        ("ab", None),  # too short to be a number
    ],
)
def test_the_receipt_number_is_never_a_card(value, kept) -> None:
    assert receipt.receipt_number(value) == kept


def test_the_ai_answer_keeps_the_receipt_number_only() -> None:
    read = receipt.normalise({**READ, "card_number": "4111 1111 1111 1111"}, "x")
    assert read["receipt_no"] == "ZZ-2026-004242"
    assert "4111" not in str(read)
    masked = receipt.normalise({**READ, "receipt_number": "**** 1234"}, "x")
    assert "receipt_no" not in masked


async def test_a_pdf_receipt_is_read_once_and_known_the_second_time(
    hass: HomeAssistant, hass_client, tmp_path
) -> None:
    hass.config.media_dirs = {"local": str(tmp_path)}
    entry = await _car(hass)
    tracker = entry.runtime_data
    _ai(hass, READ)
    client = await hass_client()
    url = f"/api/car_costs/receipt/{entry.entry_id}"
    r = await client.post(url, params={"once": "1"}, data=_pdf())
    body = await r.json()
    result = body["result"]
    assert r.status == 200 and result["image"] is None and "duplicate" not in result
    assert result["receipt_read"] == "pdf" and result["receipt_no"] == "ZZ-2026-004242"
    assert (result["time_start"], result["time_end"]) == ("16:42", "17:30")
    assert not list((tmp_path / "car_costs").glob("*"))  # the file is gone
    await hass.services.async_call(
        DOMAIN,
        "add_charge",
        {
            "kwh": result["kwh"],
            "total_cost": result["total_cost"],
            "date": result["date"],
            "station": result["station"],
            **{k: result[k] for k in ("time_start", "time_end", "receipt_no", "receipt_read")},
        },
        blocking=True,
        return_response=True,
    )
    saved = next(e for e in tracker.data["log"] if e.get("receipt_no"))
    assert saved["receipt_read"] == "pdf" and not saved.get("image")
    # the same PDF again: "This receipt is already registered", nothing added
    count = len(tracker.data["log"])
    r = await client.post(url, params={"once": "1", "auto_add": "1"}, data=_pdf())
    again = (await r.json())["result"]
    assert again["duplicate"]["id"] == saved["id"]
    assert again["duplicate"]["time_start"] == "16:42"
    assert len(tracker.data["log"]) == count
    # and the service says so too
    with pytest.raises(ServiceValidationError) as err:
        await hass.services.async_call(
            DOMAIN,
            "add_charge",
            {"kwh": 13.56, "total_cost": 6.64, "receipt_no": "zz-2026-004242"},
            blocking=True,
            return_response=True,
        )
    assert err.value.translation_key == "receipt_known"


async def test_a_receipt_without_number_is_known_by_its_time_and_amounts(
    hass: HomeAssistant,
) -> None:
    entry = await _car(hass)
    tracker = entry.runtime_data
    tracker.add_charge(
        13.56,
        6.64,
        day="2026-12-03",
        separate=True,
        session={"time_start": "16:42", "time_end": "17:30"},
    )
    read = {"kind": "charge", "date": "2026-12-03", "time_start": "16:42", "kwh": 13.56}
    assert tracker.known_receipt({**read, "total_cost": 6.64}) is not None
    assert tracker.known_receipt({**read, "total_cost": 7.10}) is None
    assert tracker.known_receipt({**read, "time_start": "18:00", "total_cost": 6.64}) is None
    assert tracker.known_receipt({"kind": "charge", "receipt_no": "ZZ-1"}) is None


async def test_attaching_a_pdf_updates_the_entry_with_its_number(hass: HomeAssistant) -> None:
    entry = await _car(hass)
    tracker = entry.runtime_data
    item = tracker.add_charge(18, 9, day="2026-11-28", separate=True)
    await hass.services.async_call(
        DOMAIN,
        "update_entry",
        {
            "entry_id": item["id"],
            "kwh": 18.21,
            "total_cost": 8.92,
            "time_start": "09:10",
            "receipt_no": "ZZ-2026-004300",
            "receipt_read": "pdf",
        },
        blocking=True,
    )
    after = next(e for e in tracker.data["log"] if e["id"] == item["id"])
    assert (after["kwh"], after["total_cost"], after["receipt_no"]) == (
        18.21,
        8.92,
        "ZZ-2026-004300",
    )
    assert after["receipt_read"] == "pdf"
    assert tracker.known_receipt({"kind": "charge", "receipt_no": "ZZ-2026-004300"}) == after


def test_a_new_qr_for_the_same_point_says_it_replaced_the_old_one() -> None:
    data: dict = {}
    first = charge_qr.save(data, STATION, LINK)
    assert first["status"] == "saved" and first["replaced"] is False
    again = charge_qr.save(data, STATION, LINK)
    assert again["already"] is True and "replaced" not in again
    other = charge_qr.save(data, STATION, LINK.replace("/start/", "/s/"))
    assert other["replaced"] is True and other["qr"]["id"] == first["qr"]["id"]
    assert other["qr"]["short"] == first["qr"]["short"]
    assert len(charge_qr.saved(data)) == 1


@pytest.mark.parametrize(("status", "gone"), [(404, True), (410, True), (200, False), (500, False)])
async def test_the_operators_page_is_asked_after_start_and_pay(
    hass: HomeAssistant, hass_client, aioclient_mock: AiohttpClientMocker, status, gone
) -> None:
    entry = await _car(hass)
    data = entry.runtime_data.data
    data[charge_qr.KEY] = [
        {"id": "q1", "url": "https://laden.example.test/start/A1", "domain": "laden.example.test"},
        {"id": "q2", "url": "https://192.168.1.9/start", "domain": "192.168.1.9"},
    ]
    aioclient_mock.get("https://laden.example.test/start/A1", status=status)
    client = await hass_client()
    r = await client.get(
        "/api/car_costs/qr_check", params={"config_entry_id": entry.entry_id, "qr": "q1"}
    )
    assert r.status == 200
    assert await r.json() == {"known": True, "status": status, "gone": gone, "suggest": None}
    # never an address of the network, never an unknown QR
    assert (await charge_qr.probe(hass, data, "q2"))["status"] is None
    assert (await charge_qr.probe(hass, data, "nope"))["known"] is False
    assert aioclient_mock.call_count == 1


async def test_a_page_that_does_not_answer_is_not_called_gone(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    entry = await _car(hass)
    data = entry.runtime_data.data
    data[charge_qr.KEY] = [{"id": "q1", "url": "https://laden.example.test/x", "domain": "x"}]
    aioclient_mock.get("https://laden.example.test/x", exc=aiohttp.ClientError())
    assert await charge_qr.probe(hass, data, "q1") == {"known": True, "status": None, "gone": False}
