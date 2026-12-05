"""0.5.0b9: how the app looked for a QR, in Home Assistant's log ("no QR" is not "unreadable")."""

from __future__ import annotations

import logging

import pytest
import voluptuous as vol
from homeassistant.core import HomeAssistant

from custom_components.car_costs import charge_qr
from custom_components.car_costs.const import DOMAIN
from custom_components.car_costs.phone_api import SERVICES

from .test_car_costs import _setup


def test_the_note_says_what_happened_without_the_picture() -> None:
    level, line = charge_qr.read_note(
        {
            "result": "no_qr",
            "source": "photo",
            "type": "image/jpeg",
            "size_kb": 2810,
            "width": 4032,
            "height": 3024,
            "tries": 30,
            "ms": 3012,
            "time_up": True,
        }
    )
    assert level == logging.WARNING
    assert line == (
        "Lettura del QR: nessun QR trovato (foto), image/jpeg, 2810 kB, 4032×3024 px, "
        "30 tentativi, 3012 ms, tempo scaduto"
    )
    level, line = charge_qr.read_note(
        {"result": "unreadable", "type": "image/heic", "size_kb": 1900, "error": "EncodingError"}
    )
    assert level == logging.WARNING
    assert "immagine non leggibile (foto)" in line
    assert "image/heic" in line and "EncodingError" in line
    level, line = charge_qr.read_note({"result": "read", "source": "camera", "tries": 3, "ms": 420})
    assert level == logging.INFO
    assert line.startswith("Lettura del QR: QR letto (fotocamera)")


async def test_the_service_writes_the_log(
    hass: HomeAssistant, caplog: pytest.LogCaptureFixture
) -> None:
    await _setup(hass)
    with caplog.at_level(logging.INFO, logger="custom_components.car_costs"):
        await hass.services.async_call(
            DOMAIN,
            "report_qr_read",
            {"result": "unreadable", "type": "image/heic", "size_kb": 1900, "error": "decode"},
            blocking=True,
        )
        await hass.services.async_call(
            DOMAIN, "report_qr_read", {"result": "read", "tries": 4, "ms": 610}, blocking=True
        )
    lines = [r.getMessage() for r in caplog.records if r.getMessage().startswith("Lettura del QR")]
    assert lines[0].startswith("Lettura del QR: immagine non leggibile (foto), image/heic, 1900 kB")
    assert lines[1] == "Lettura del QR: QR letto (foto), 4 tentativi, 610 ms"
    assert "https://" not in caplog.text  # never a link, never a picture
    with pytest.raises(vol.Invalid):
        await hass.services.async_call(DOMAIN, "report_qr_read", {"result": "photo"}, blocking=True)
    assert "report_qr_read" in SERVICES  # the phone may report too
