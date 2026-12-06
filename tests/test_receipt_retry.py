"""0.5.0b2: a busy AI service, the backup AI Task and photos that wait to be read."""

from __future__ import annotations

import os

import aiohttp
import pytest
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError

from custom_components.car_costs import receipt
from custom_components.car_costs.const import DOMAIN

from .test_car_costs import BASE, _setup
from .test_phones import APP, _auth, _pair

BUSY = (
    "Sorry, I had a problem getting a response from Google Generative AI.: "
    '{"error": {"code": 503, "message": "This model is currently experiencing high demand. '
    'Please try again later.", "status": "UNAVAILABLE"}}'
)
READ = {"kind": "refuel", "liters": 40.0, "total_cost": 70.0, "station": "Pompa Prova"}


@pytest.fixture
def waits(monkeypatch):
    """The pauses between two attempts, remembered instead of waited."""
    slept: list[float] = []
    real = receipt.asyncio.sleep

    async def sleep(seconds: float, *args) -> None:
        if seconds >= 1:  # Home Assistant itself yields with sleep(0)
            slept.append(seconds)
            seconds = 0
        await real(seconds, *args)

    monkeypatch.setattr(receipt.asyncio, "sleep", sleep)
    return slept


def _ai(hass: HomeAssistant, *answers):
    """An AI Task that answers in turn: a string is an error, a dict is what was read."""
    calls: list[str | None] = []
    queue = list(answers)

    async def handler(call: ServiceCall):
        calls.append(call.data.get("entity_id"))
        answer = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(answer, str):
            raise HomeAssistantError(answer)
        return {"conversation_id": "x", "data": answer}

    hass.services.async_register(
        "ai_task", "generate_data", handler, supports_response=SupportsResponse.ONLY
    )
    return calls


def _form():
    form = aiohttp.FormData()
    form.add_field("file", b"\xff\xd8fake", filename="s.jpg", content_type="image/jpeg")
    return form


async def _car(hass: HomeAssistant, tmp_path, **data):
    hass.config.media_dirs = {"local": str(tmp_path)}
    return await _setup(hass, {**BASE, **data})


@pytest.mark.parametrize(
    ("message", "code"),
    [
        (BUSY, "ai_busy"),
        ("429 RESOURCE_EXHAUSTED: Quota exceeded for requests per minute", "ai_busy"),
        ("Request timed out", "ai_busy"),
        ("429 RESOURCE_EXHAUSTED quotaId: GenerateRequestsPerDayPerProject", "ai_quota"),
        ("Error code: 429 - {'code': 'insufficient_quota'}", "ai_quota"),
        ("400 INVALID_ARGUMENT. API key not valid. Please pass a valid API key.", "ai_key"),
        ("403 PERMISSION_DENIED", "ai_key"),
        ("Attachments are not supported by this model", "ai_failed"),
    ],
)
def test_what_an_error_means(message: str, code: str) -> None:
    assert receipt.classify(HomeAssistantError(message)) == code


async def test_busy_twice_then_read(hass: HomeAssistant, hass_client, tmp_path, waits) -> None:
    entry = await _car(hass, tmp_path)
    calls = _ai(hass, BUSY, BUSY, READ)
    client = await hass_client()
    r = await client.post(f"/api/car_costs/receipt/{entry.entry_id}", data=_form())
    assert r.status == 200
    assert (await r.json())["result"]["liters"] == 40.0
    assert len(calls) == 3 and waits == [2.0, 5.0]
    assert receipt.pending_receipts(entry.runtime_data) == []


async def test_busy_to_the_end_and_try_again(
    hass: HomeAssistant, hass_client, tmp_path, waits
) -> None:
    hass.config.language = "it"
    entry = await _car(hass, tmp_path)
    calls = _ai(hass, BUSY, BUSY, BUSY, BUSY, READ)
    client = await hass_client()
    url = f"/api/car_costs/receipt/{entry.entry_id}"
    r = await client.post(url, data=_form())
    body = await r.json()
    assert r.status == 422 and body["code"] == "ai_busy" and body["retry"] is True
    assert len(calls) == 4 and waits == [2.0, 5.0, 12.0]
    assert body["error"].startswith("Il servizio che legge gli scontrini è occupato")
    assert "{" not in body["error"] and "503" not in body["error"]

    # the photo waits, also for a sheet that was closed and opened again
    overview = await (await client.get("/api/car_costs/overview")).json()
    assert [p["image"] for p in overview["pending_receipts"]] == [body["image"]]
    photo = receipt.image_path(hass, body["image"])
    assert photo is not None and photo.is_file()

    r = await client.post(url, params={"again": body["image"], "once": "1"})
    assert r.status == 200 and (await r.json())["result"]["image"] == body["image"]
    assert len(list(photo.parent.iterdir())) == 1  # the same photo, not a second one

    # saved with an entry: it no longer waits, and stays
    await hass.services.async_call(
        DOMAIN,
        "add_refuel",
        {"liters": 40, "total_cost": 70, "image": body["image"]},
        blocking=True,
    )
    assert receipt.pending_receipts(entry.runtime_data) == []
    r = await client.post(url, params={"discard": body["image"]})
    assert r.status == 404 and photo.is_file()


async def test_once_leaves_the_retrying_to_the_app(
    hass: HomeAssistant, hass_client, tmp_path, waits
) -> None:
    entry = await _car(hass, tmp_path)
    calls = _ai(hass, BUSY)
    client = await hass_client()
    url = f"/api/car_costs/receipt/{entry.entry_id}"
    r = await client.post(url, params={"once": "1"}, data=_form())
    body = await r.json()
    assert r.status == 422 and body["retry"] and len(calls) == 1 and waits == []
    photo = receipt.image_path(hass, body["image"])

    r = await client.post(url, params={"discard": body["image"]})
    assert r.status == 200 and not photo.is_file()
    r = await client.post(url, params={"again": body["image"]})
    assert r.status == 404
    # only a photo that is waiting can be read or thrown away
    r = await client.post(url, params={"again": "media-source://media_source/local/x.jpg"})
    assert r.status == 404 and len(calls) == 1


async def test_a_wrong_key_is_not_asked_again(
    hass: HomeAssistant, hass_client, tmp_path, waits
) -> None:
    entry = await _car(hass, tmp_path, ai_task_entity="ai_task.first", ai_task_backup="ai_task.b")
    calls = _ai(hass, "400 API key not valid. key=AIzaSyFAKEFAKEFAKEFAKEFAKEFAKE")
    client = await hass_client()
    r = await client.post(f"/api/car_costs/receipt/{entry.entry_id}", data=_form())
    body = await r.json()
    assert body["code"] == "ai_key" and body["retry"] is False
    assert calls == ["ai_task.first"] and waits == []
    assert "AIza" not in body["error"]


async def test_the_log_never_shows_a_key(hass: HomeAssistant, tmp_path, waits, caplog) -> None:
    await _car(hass, tmp_path)
    _ai(hass, "403 for https://example.org/?key=AIzaSyFAKEFAKEFAKEFAKEFAKEFAKE")
    with pytest.raises(receipt.AiError):
        await receipt.async_read_receipt(hass, "media-source://media_source/local/a.jpg")
    assert "AIzaSy" not in "".join(
        r.getMessage() for r in caplog.records if r.name.endswith("car_costs.receipt")
    )


async def test_the_backup_reads_while_the_first_is_busy(
    hass: HomeAssistant, hass_client, tmp_path, waits
) -> None:
    entry = await _car(hass, tmp_path, ai_task_entity="ai_task.first", ai_task_backup="ai_task.b")
    calls = _ai(hass, BUSY, READ)
    client = await hass_client()
    r = await client.post(f"/api/car_costs/receipt/{entry.entry_id}", data=_form())
    assert r.status == 200
    assert calls == ["ai_task.first", "ai_task.b"] and waits == []


async def test_a_broken_backup_changes_nothing(hass: HomeAssistant, tmp_path, waits) -> None:
    await _car(hass, tmp_path)
    calls = _ai(hass, BUSY, "API key not valid", READ)
    result = await receipt.async_read_receipt(
        hass,
        "media-source://media_source/local/a.jpg",
        ai_task_entity="ai_task.a",
        backup="ai_task.b",
    )
    assert result["liters"] == 40.0
    assert calls == ["ai_task.a", "ai_task.b", "ai_task.a"] and waits == [2.0]


async def test_the_service_also_waits_and_speaks_plainly(
    hass: HomeAssistant, tmp_path, waits
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    await _car(hass, tmp_path)
    calls = _ai(hass, BUSY)
    photo = tmp_path / "foto.jpg"
    photo.write_bytes(b"\xff\xd8fake")
    with pytest.raises(HomeAssistantError, match="busy") as error:
        await hass.services.async_call(
            DOMAIN, "scan_receipt", {"image": str(photo)}, blocking=True, return_response=True
        )
    assert "{" not in str(error.value) and len(calls) == 4


async def test_a_linked_phone_can_try_again(
    hass: HomeAssistant, hass_ws_client, hass_client_no_auth, tmp_path, waits
) -> None:
    entry = await _car(hass, tmp_path)
    _ai(hass, BUSY, READ)
    client = await hass_client_no_auth()
    token = await _pair(hass, hass_ws_client, client, [entry.entry_id])
    url = f"{APP}/receipt/{entry.entry_id}"
    r = await client.post(url, params={"once": "1"}, data=_form(), headers=_auth(token))
    body = await r.json()
    assert r.status == 422 and body["retry"]
    r = await client.post(url, params={"again": body["image"], "once": "1"}, headers=_auth(token))
    assert r.status == 200


async def test_a_waiting_photo_is_not_cleaned_away(hass: HomeAssistant, tmp_path, waits) -> None:
    entry = await _car(hass, tmp_path)
    tracker = entry.runtime_data
    image, _mime = await receipt.async_save_image(hass, b"x", "a.jpg", entry.entry_id)
    await receipt.async_keep_pending(tracker, image, "image/jpeg")
    photo = receipt.image_path(hass, image)
    old = photo.stat().st_mtime - 3 * 86400
    os.utime(photo, (old, old))
    await tracker.async_clean_orphan_images()
    assert photo.is_file()
    await receipt.async_discard_pending(tracker, image)
    assert not photo.is_file()


async def test_only_the_last_five_wait(hass: HomeAssistant, tmp_path, waits) -> None:
    entry = await _car(hass, tmp_path)
    images = []
    for number in range(6):
        image, mime = await receipt.async_save_image(hass, b"x", f"{number}.jpg", entry.entry_id)
        await receipt.async_keep_pending(entry.runtime_data, image, mime)
        images.append(image)
    assert [p["image"] for p in receipt.pending_receipts(entry.runtime_data)] == images[1:]
    assert not receipt.image_path(hass, images[0]).is_file()
