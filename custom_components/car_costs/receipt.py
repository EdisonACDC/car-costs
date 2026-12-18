"""Read a fuel or charging receipt from a photo with Home Assistant AI Task."""

from __future__ import annotations

import asyncio
import logging
import re
import uuid
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import unquote

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .const import (
    DEFAULT_CURRENCY,
    KIND_CHARGE,
    KIND_REFUEL,
    LOCATION_PUBLIC,
    MEDIA_SUBDIR,
)
from .lang import text
from .sources.base import evse_key

if TYPE_CHECKING:
    from .tracker import CarCostTracker

_LOGGER = logging.getLogger(__name__)

INSTRUCTIONS = """You read a receipt photographed by a car owner.
It is either a FUEL receipt (petrol station: Super, Super E10, Super Plus,
Benzin, Diesel, litres/Liter/l) or an EV CHARGING receipt (kWh).
Receipts are usually German, Italian, Czech or English. Extract:
- kind: "refuel" for fuel, "charge" for electric charging
- liters: litres of fuel (fuel receipts only)
- kwh: energy charged in kWh (charging receipts only)
- total_cost: the total amount paid in {currency} for fuel/energy only
  (exclude shop items such as coffee, car wash or snacks)
- price_per_unit: price per litre or per kWh in {currency}
- date: purchase date as YYYY-MM-DD
- station: station or operator name and town, short
- fuel: product name (e.g. "Super E10", "Diesel")
- time_start, time_end: begin and end of the charging session as HH:MM (charging receipts)
- evse_id: the ID of the charge point (EVSE ID, like "DE*ABC*E1234567*1"), if printed
- receipt_number: the receipt's own number (Beleg-Nr., Rechnungsnummer, Transaktions-ID,
  numero scontrino), if printed; never a card or account number
Never report card numbers, expiry dates, account numbers, names of the payer or any other
payment data, in no field.
Use a dot as decimal separator. If a value is not readable, leave it out.
Never invent values."""

# Highest total and price per unit the AI may answer, per currency.
_LIMITS = {"EUR": (2000, 10), "GBP": (2000, 10), "CZK": (50000, 250)}


# A service that is busy is asked again after these pauses (seconds).
RETRY_WAITS: tuple[float, ...] = (2.0, 5.0, 12.0)
ATTEMPT_TIMEOUT = 60.0

PENDING = "pending_receipts"  # photos that could not be read yet
PENDING_KEPT = 5

# What an AI integration's error says. The order matters: the first that matches counts.
_KEY = re.compile(
    r"api[ _-]?key|\b40[13]\b|permission_denied|unauthenticated|unauthori[sz]ed|authentication",
    re.IGNORECASE,
)
_QUOTA_GONE = re.compile(
    r"insufficient_quota|per ?day|daily (limit|quota)|billing_hard|credit balance", re.IGNORECASE
)
_BUSY = re.compile(
    r"\b(429|500|502|503|504|529)\b|unavailable|resource_exhausted|deadline_exceeded|overloaded|"
    r"high demand|rate.?limit|too many requests|try again later|timed? ?out",
    re.IGNORECASE,
)
_SECRET = re.compile(
    r"((?:api_?)?key|token)=[^&\s\"']+|AIza[\w-]{20,}|sk-[\w-]{16,}", re.IGNORECASE
)


class AiError(HomeAssistantError):
    """The photo could not be read. ``code`` says why; the message is safe to show."""

    def __init__(self, message: str, code: str = "ai_failed", provider: str = "") -> None:
        super().__init__(message)
        self.code = code
        self.provider = provider

    @property
    def retry(self) -> bool:
        """Asking again in a moment may help."""
        return self.code == "ai_busy"


class AiMissing(AiError):
    """There is no AI Task to read the photo with."""

    def __init__(self, message: str) -> None:
        super().__init__(message, "no_ai")


def classify(error: BaseException) -> str:
    """ "ai_key", "ai_quota", "ai_busy" or "ai_failed"."""
    if isinstance(error, TimeoutError):
        return "ai_busy"
    message = str(error)
    if _KEY.search(message):
        return "ai_key"
    if _QUOTA_GONE.search(message):
        return "ai_quota"
    return "ai_busy" if _BUSY.search(message) else "ai_failed"


def provider_of(hass: HomeAssistant, entity_id: str | None) -> str:
    """The name of the company behind an AI Task entity, if it is one that is known."""
    entry = er.async_get(hass).async_get(entity_id) if entity_id else None
    platform = entry.platform if entry else ""
    names = {"google": "Google", "openai": "OpenAI", "anthropic": "Anthropic", "ollama": "Ollama"}
    return next((name for key, name in names.items() if key in platform), "")


def structure(currency: str) -> dict[str, Any]:
    """The answer the AI has to give, for amounts in ``currency``."""
    total, unit = _LIMITS.get(currency, _LIMITS[DEFAULT_CURRENCY])

    def number(description: str, maximum: float, step: float) -> dict[str, Any]:
        selector = {"number": {"min": 0, "max": maximum, "step": step, "mode": "box"}}
        return {"description": description, "selector": selector}

    return {
        "kind": {
            "description": "refuel or charge",
            "required": True,
            "selector": {"select": {"options": [KIND_REFUEL, KIND_CHARGE]}},
        },
        "liters": number("Litres of fuel", 500, 0.01),
        "kwh": number("kWh charged", 500, 0.001),
        "total_cost": number(f"Total paid for fuel/energy in {currency}", total, 0.01),
        "price_per_unit": number(f"{currency} per litre or per kWh", unit, 0.001),
        "date": {"description": "Date YYYY-MM-DD", "selector": {"text": {}}},
        "station": {"description": "Station name and town", "selector": {"text": {}}},
        "fuel": {"description": "Fuel product name", "selector": {"text": {}}},
        "time_start": {"description": "Charging began, HH:MM", "selector": {"text": {}}},
        "time_end": {"description": "Charging ended, HH:MM", "selector": {"text": {}}},
        "evse_id": {"description": "EVSE ID of the charge point", "selector": {"text": {}}},
        "receipt_number": {
            "description": "The receipt's own number, never a card number",
            "selector": {"text": {}},
        },
    }


_SAFE = re.compile(r"[^A-Za-z0-9_.-]")


def media_dir(hass: HomeAssistant) -> tuple[str, Path]:
    """Return (media source key, folder) where receipts are stored."""
    dirs = hass.config.media_dirs or {"local": hass.config.path("media")}
    key = "local" if "local" in dirs else next(iter(dirs))
    return key, Path(dirs[key]) / MEDIA_SUBDIR


MEDIA_PREFIX = "media-source://media_source/"
PDF = "application/pdf"
MIME_BY_SUFFIX = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".heic": "image/heic",
    ".pdf": "application/pdf",
}


def image_path(hass: HomeAssistant, media_id: Any) -> Path | None:
    """Local file of a stored receipt photo, only if inside <media>/car_costs."""
    if not isinstance(media_id, str) or not media_id.startswith(MEDIA_PREFIX):
        return None
    key, _, rel = media_id[len(MEDIA_PREFIX) :].partition("/")
    dirs = hass.config.media_dirs or {"local": hass.config.path("media")}
    if key not in dirs or not rel:
        return None
    folder = (Path(dirs[key]) / MEDIA_SUBDIR).resolve()
    candidate = (Path(dirs[key]) / unquote(rel)).resolve()
    if candidate.parent != folder:
        return None
    return candidate


async def async_image_path(hass: HomeAssistant, media_id: Any) -> Path | None:
    """image_path() touches the disk (resolve): never on the event loop."""
    return await hass.async_add_executor_job(image_path, hass, media_id)


def _read_image(hass: HomeAssistant, media_id: Any) -> tuple[bytes, str] | None:
    path = image_path(hass, media_id)
    if path is None:
        return None
    try:
        return path.read_bytes(), MIME_BY_SUFFIX.get(path.suffix.lower(), "image/jpeg")
    except OSError:
        return None


async def async_read_image(hass: HomeAssistant, media_id: Any) -> tuple[bytes, str] | None:
    """A stored receipt photo and its type: the path and the reading in one job."""
    return await hass.async_add_executor_job(_read_image, hass, media_id)


async def async_save_image(
    hass: HomeAssistant, content: bytes, filename: str, entry_id: str
) -> tuple[str, str]:
    """Store the photo in the media folder; return (media id, mime type)."""
    key, folder = media_dir(hass)
    suffix = Path(filename or "receipt.jpg").suffix.lower() or ".jpg"
    if suffix not in (".jpg", ".jpeg", ".png", ".webp", ".heic", ".pdf"):
        suffix = ".jpg"
    name = _SAFE.sub(
        "_",
        f"{dt_util.now().strftime('%Y%m%d_%H%M%S')}_{entry_id[:6]}_{uuid.uuid4().hex[:6]}{suffix}",
    )

    def _write() -> None:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(content)

    await hass.async_add_executor_job(_write)
    mime = {
        ".png": "image/png",
        ".webp": "image/webp",
        ".heic": "image/heic",
        ".pdf": "application/pdf",
    }.get(suffix, "image/jpeg")
    return f"media-source://media_source/{key}/{MEDIA_SUBDIR}/{name}", mime


async def _ask(
    hass: HomeAssistant, media_content_id: str, mime: str, entity: str | None, currency: str
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "task_name": "Car Costs receipt",
        "instructions": INSTRUCTIONS.format(currency=currency),
        "structure": structure(currency),
        "attachments": [{"media_content_id": media_content_id, "media_content_type": mime}],
    }
    if entity:
        payload["entity_id"] = entity
    async with asyncio.timeout(ATTEMPT_TIMEOUT):
        response = await hass.services.async_call(
            "ai_task", "generate_data", payload, blocking=True, return_response=True
        )
    data = (response or {}).get("data") or {}
    if not isinstance(data, dict):
        raise HomeAssistantError(text(hass, "ai_no_data"))
    return data


async def async_read_receipt(
    hass: HomeAssistant,
    media_content_id: str,
    mime: str = "image/jpeg",
    ai_task_entity: str | None = None,
    currency: str = DEFAULT_CURRENCY,
    backup: str | None = None,
    waits: tuple[float, ...] | None = None,
) -> dict[str, Any]:
    """Ask the AI Task entity to extract the receipt data. Raises AiError.

    While the service is busy it is asked again after each of ``waits``; the backup AI Task, if
    one is chosen, is asked right after the first one was busy.
    """
    if not hass.services.has_service("ai_task", "generate_data"):
        raise AiMissing(text(hass, "ai_missing"))
    waits = RETRY_WAITS if waits is None else waits
    entities = [ai_task_entity]
    if backup and backup != ai_task_entity:
        entities.append(backup)
    last = ""
    for attempt in range(len(waits) + 1):
        for number, entity in enumerate(entities):
            try:
                data = await _ask(hass, media_content_id, mime, entity, currency)
            except Exception as err:  # noqa: BLE001 - another integration's failure, of any kind
                code = classify(err)
                detail = _SECRET.sub("•••", str(err) or type(err).__name__)[:500]
                _LOGGER.warning("The receipt could not be read (%s): %s", code, detail)
                if number:  # the backup's own trouble changes nothing about the first one
                    continue
                if code != "ai_busy":
                    raise AiError(
                        text(hass, code), code, provider_of(hass, ai_task_entity)
                    ) from None
                last = detail
            else:
                # a PDF often carries payment data: it is never kept with an entry
                return normalise(data, None if mime == PDF else media_content_id)
        if attempt < len(waits):
            await asyncio.sleep(waits[attempt])
    # busy to the end; if it spoke of a quota, that may be the reason
    code = "ai_busy"
    message = text(hass, "ai_busy")
    if "quota" in last.lower():
        message = f"{message} {text(hass, 'ai_quota_maybe')}"
    raise AiError(message, code, provider_of(hass, ai_task_entity))


# ---------------------------------------------------------- photos not read yet
def pending_receipts(tracker: CarCostTracker) -> list[dict[str, Any]]:
    """Photos that could not be read and that no entry has taken, oldest first."""
    used = {e.get("image") for e in tracker.data["log"]}
    return [p for p in tracker.data.get(PENDING, []) if p["image"] not in used]


def pending_receipt(tracker: CarCostTracker, image: str) -> dict[str, Any] | None:
    return next((p for p in pending_receipts(tracker) if p["image"] == image), None)


async def async_keep_pending(tracker: CarCostTracker, image: str, mime: str) -> None:
    """Remember the photo until it is saved with an entry or thrown away."""
    kept = [p for p in pending_receipts(tracker) if p["image"] != image]
    kept.append({"image": image, "mime": mime, "at": dt_util.utcnow().isoformat()})
    tracker.data[PENDING] = kept[-PENDING_KEPT:]
    tracker.save()
    for old in kept[:-PENDING_KEPT]:
        await async_delete_file(tracker.hass, old["image"])


async def async_discard_pending(tracker: CarCostTracker, image: str) -> bool:
    """Throw away a photo that is waiting. False if it is not one of those."""
    if pending_receipt(tracker, image) is None:
        return False
    tracker.data[PENDING] = [p for p in tracker.data[PENDING] if p["image"] != image]
    tracker.save()
    await async_delete_file(tracker.hass, image)
    return True


async def async_delete_file(hass: HomeAssistant, image: str) -> None:
    def _unlink() -> None:
        if path := image_path(hass, image):
            path.unlink(missing_ok=True)

    await hass.async_add_executor_job(_unlink)


def _num(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return round(float(str(value).replace(",", ".")), 3)
    except (TypeError, ValueError):
        return None


# card numbers (also half hidden), IBANs and other long runs of digits
_PAYMENT = re.compile(
    r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}\b|(?:[*xX•#]{2,}[ -]*)+\d{2,6}|\d(?:[ -]?\d){7,}"
)
# not a date: "03.02.2026" has no time in it
_TIME = re.compile(r"(?<![\d.])([01]?\d|2[0-3])[:.]([0-5]\d)(?![\d.])")


def _words(value: Any) -> str | None:
    """A name from the receipt, without anything that could be payment data."""
    clean = " ".join(_PAYMENT.sub(" ", str(value or "")).split()).strip(" ,;-")
    return clean[:80] or None


def _luhn(digits: str) -> bool:
    total = 0
    for n, d in enumerate(reversed(digits)):
        k = int(d) * (2 if n % 2 else 1)
        total += k - 9 if k > 9 else k
    return total % 10 == 0


def receipt_number(value: Any) -> str | None:
    """The receipt's own number ("R-2026-004711"), or None: never what may be a card or an account
    (masked digits, an IBAN, 13 to 19 digits that pass the cards' check)."""
    raw = str(value or "").strip().upper()
    iban = re.search(r"\b[A-Z]{2}\d{2}[A-Z0-9 ]{10,}", raw)
    if not raw or re.search(r"[*•#]|XX", raw) or iban:
        return None
    plain = re.sub(r"[\s]", "", raw)
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9/._-]{2,31}", plain):
        return None
    digits = re.sub(r"\D", "", plain)
    if digits == plain.replace("-", "") and 13 <= len(digits) <= 19 and _luhn(digits):
        return None
    return plain


def _clock(value: Any) -> str | None:
    found = _TIME.search(str(value or ""))
    return f"{int(found[1]):02d}:{found[2]}" if found else None


def normalise(raw: dict[str, Any], media_content_id: str | None = None) -> dict[str, Any]:
    """Clean the AI answer and fill gaps that can be computed."""
    kind = raw.get("kind")
    liters = _num(raw.get("liters"))
    kwh = _num(raw.get("kwh"))
    if kind not in (KIND_REFUEL, KIND_CHARGE):
        kind = KIND_CHARGE if kwh and not liters else KIND_REFUEL
    total = _num(raw.get("total_cost"))
    unit = _num(raw.get("price_per_unit"))
    qty = liters if kind == KIND_REFUEL else kwh
    if total is None and qty and unit:
        total = round(qty * unit, 2)
    if qty is None and total and unit:
        qty = round(total / unit, 2)
    parsed = dt_util.parse_date(str(raw.get("date") or "")[:10])
    result: dict[str, Any] = {
        "kind": kind,
        "total_cost": None if total is None else round(total, 2),
        "price_per_unit": unit,
        "date": parsed.isoformat() if parsed else dt_util.now().date().isoformat(),
        "station": _words(raw.get("station")),
        "fuel": _words(raw.get("fuel")),
        "image": media_content_id,
    }
    if number := receipt_number(raw.get("receipt_number")):
        result["receipt_no"] = number
    if kind == KIND_REFUEL:
        result["liters"] = qty
    else:
        result["kwh"] = qty
        result["location"] = LOCATION_PUBLIC
        for key in ("time_start", "time_end"):
            if when := _clock(raw.get(key)):
                result[key] = when
        written = str(raw.get("evse_id") or "").strip().upper()[:48]
        if evse_key(written):
            result["evse_id"] = written.replace(" ", "")
    result["complete"] = bool(qty) and result["total_cost"] is not None
    return result
