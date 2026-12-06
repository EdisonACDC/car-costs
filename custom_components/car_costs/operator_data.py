"""What the operator's own page says about a charge point (0.5.0rc5): plug, power, price, state.

The QR of many stations opens a page of the m8mit / has·to·be platform
("https://www.m8mit.de/qrpayment?evseid=…", which goes on to
"https://<operator>.m8mit.de/station/<operator>/<point>"). That page asks the platform's public
API about the point, without a login: its plug (chargerType), its power, AC or DC, its state and
since when, the tariff. Car Costs asks the same, and only:

* for the QR codes the user scanned, of operators on that platform (m8mit.de);
* when the user acts: the scan, opening a station's sheet, the "Start and pay" buttons shown
  (and once after an update, for the QR codes saved before);
* at most once every 5 minutes for a pillar (its tariffs once a day); the answers are kept in Home
  Assistant. Only before "Start and pay", if the car was plugged in after the last answer, the
  state is asked again after a minute already: which point the car is at is what is asked then;
* nothing is sent but the IDs of the point, as on its sticker.

The platform does not answer, or answers otherwise than expected: nothing is said, what was kept
is used. It can be turned off (Settings → QR codes of charging stations).
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from datetime import datetime, timedelta
from typing import Any
from urllib.parse import parse_qs, quote, unquote, urlsplit

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .sources.evse import point_id, short_code, written

_LOGGER = logging.getLogger(__name__)

KEY = "operator_data"
OPTION = "operator_data"
PLATFORM = "m8mit.de"
EVERY = timedelta(minutes=5)  # a pillar is asked at most this often
PLUGGED_AFTER = timedelta(minutes=1)  # before "Start and pay", once the car was plugged in since
TARIFF_EVERY = timedelta(hours=24)  # a price that was read is asked again after a day
# The tariffs kept by another version are asked again (0.5.0rc9: rc7 kept its failures for a day)
TARIFF_VERSION = 2
# The platform answers as it answers the operator's own page: the same headers as a browser
BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)
SHOWN_FOR = timedelta(minutes=10)  # a state older than this does not propose another point
TIMEOUT = aiohttp.ClientTimeout(total=6)
BUDGET_S = 10.0  # all the requests of one refresh together
MAX_CONNECTORS = 6
MAX_PILLARS = 300
# The platform's own short names of some operators (the name in the address → the one its API
# takes); the others are the same.
ALIASES = {
    "sae": "sne",
    "edeka": "edk",
    "comfortcharge": "cch",
    "cc2": "cch",
    "netto": "nto",
    "geo": "goe",
    "hhm": "snh",
    "nnx": "phl",
}
_SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,30}$")

# The states of a point (OCPP), as the app shows them: free, charging, busy, down.
STATES = {
    "available": "free",
    "free": "free",
    "charging": "charging",
    "suspendedev": "charging",
    "suspendedevse": "charging",
    "preparing": "busy",
    "occupied": "busy",
    "finishing": "busy",
    "reserved": "busy",
    "blocked": "busy",
    "faulted": "down",
    "unavailable": "down",
    "outoforder": "down",
    "inoperative": "down",
    "offline": "down",
    "error": "down",
}
# A car plugged in there, not (yet) charging, or charging: where my car may be.
CAR_THERE = frozenset({"preparing", "occupied", "suspendedev", "suspendedevse"})
# the app's own states of a point, as before (points.py sorts and shows these)
AS_POINT = {"free": "free", "charging": "busy", "busy": "busy", "down": "down"}

LOCKS = f"{DOMAIN}_operator_locks"


# ------------------------------------------------------------------ options
def enabled(data: dict[str, Any]) -> bool:
    from . import charge_qr  # noqa: PLC0415 - charge_qr uses points, which uses this

    return bool(charge_qr.options(data).get(OPTION, True))


# ------------------------------------------------------------------ a QR of the platform
def on_platform(url: Any) -> bool:
    host = (urlsplit(str(url or "")).hostname or "").lower()
    return str(url or "").lower().startswith("https://") and (
        host == PLATFORM or host.endswith("." + PLATFORM)
    )


def slug_of(url: Any) -> str | None:
    """The operator's name in an address of the platform: "<op>.m8mit.de" or "/station/<op>/";
    None for "www.m8mit.de/qrpayment" (it says it only where it goes on to)."""
    if not on_platform(url):
        return None
    parts = urlsplit(str(url))
    path = [p for p in parts.path.split("/") if p]
    if len(path) >= 2 and path[0].lower() == "station" and _SLUG.match(path[1].lower()):
        return path[1].lower()
    host = (parts.hostname or "").lower()
    first = host[: -len(PLATFORM) - 1] if host.endswith("." + PLATFORM) else ""
    if first and "." not in first and first != "www" and _SLUG.match(first):
        return first
    return None


def operator_code(slug: str) -> str:
    return ALIASES.get(slug, slug)


def split_point(evse: Any) -> tuple[str, int] | None:
    """("DE*XYZ*E0009999CS0002", 1) of "DE*XYZ*E0009999CS0002*01": the pillar and the point's
    number, as the platform takes them."""
    found = written(evse)
    if not found or "*" not in found:
        return None
    pillar, number = found.rsplit("*", 1)
    if not number.isdigit() or not pillar or not 0 < int(number) < 100:
        return None
    return pillar, int(number)


def evse_in(url: Any) -> str | None:
    """The point's ID in an address of the platform (?evseid= or the last part of the path)."""
    parts = urlsplit(str(url or ""))
    asked = parse_qs(parts.query).get("evseid") or parse_qs(parts.query).get("evseId")
    if asked:
        return written(asked[0])
    path = [p for p in parts.path.split("/") if p]
    return written(unquote(path[-1])) if path else None


def pay_url(evse: str) -> str:
    """The address the QR on a point of the platform has."""
    return f"https://www.{PLATFORM}/qrpayment?evseid={quote(evse, safe='*')}"


def _key(pillar: str) -> str:
    return point_id(pillar) or pillar


# ------------------------------------------------------------------ the answers
def _lower(value: Any) -> dict[str, Any]:
    return {str(k).lower(): v for k, v in value.items()} if isinstance(value, dict) else {}


def _first(d: dict[str, Any], *names: str) -> Any:
    for name in names:
        if d.get(name) not in (None, ""):
            return d[name]
    return None


def _number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    found = re.search(r"\d+(?:[.,]\d+)?", str(value or ""))
    return float(found.group().replace(",", ".")) if found else None


def plug_of(kind: Any, dc: bool | None) -> str | None:
    """The plug in the app's words; a public AC point without a name: Type 2."""
    text = re.sub(r"[\s_\-]", "", str(kind or "")).upper()
    if "CHADEMO" in text:
        return "CHAdeMO"
    if "CCS" in text or "COMBO" in text:
        return "CCS"
    if "T2" in text or "TYPE2" in text or "TYP2" in text or "MENNEKES" in text:
        return "Type 2"
    if dc is False or text == "AC":
        return "Type 2"
    return None


def _state(value: Any) -> str | None:
    if isinstance(value, dict):
        d = _lower(value)
        value = _first(d, "status", "state", "name", "case")
    if isinstance(value, list) and value:
        value = value[0]
    raw = re.sub(r"[\s_\-]", "", str(value or "")).lower()
    return raw or None


def _when(value: Any) -> str | None:
    if not isinstance(value, str) or not value:
        return None
    found = dt_util.parse_datetime(value)
    if found is None:
        return None
    if found.tzinfo is None:
        found = found.replace(tzinfo=dt_util.UTC)
    return found.isoformat()


def _address(value: Any) -> str | None:
    if isinstance(value, str):
        return value.strip()[:120] or None
    d = _lower(value)
    if not d:
        return None
    street = " ".join(
        str(x) for x in (_first(d, "street", "streetname"), _first(d, "housenumber")) if x
    )
    town = " ".join(
        str(x) for x in (_first(d, "zip", "zipcode", "postalcode"), _first(d, "city", "town")) if x
    )
    return ", ".join(p for p in (street, town) if p)[:120] or None


def _spot(value: Any) -> tuple[float, float] | None:
    d = _lower(value)
    lat = _number(_first(d, "lat", "latitude"))
    lon = _number(_first(d, "lng", "lon", "longitude"))
    if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    return lat, lon


def connector(raw: Any) -> dict[str, Any] | None:
    """One point as the platform describes it, in the app's words; None: not a point."""
    d = _lower(raw)
    number = _number(_first(d, "connectorid", "connectornumber", "connector"))
    if number is None or not 0 < number < 100:
        return None
    dc_raw = d.get("isdc")
    dc = dc_raw if isinstance(dc_raw, bool) else None
    kw = _number(_first(d, "chargerpower", "power", "maxpower"))
    if kw is not None and kw > 1000:  # watts
        kw /= 1000
    kind = _first(d, "chargertype", "plugtype", "connectortype", "type")
    plug = plug_of(kind, dc)
    if dc is None and plug:
        dc = plug != "Type 2"
    raw_state = _state(_first(d, "connectorstatus", "status", "state"))
    if plug is None and dc is None and kw is None and raw_state not in STATES:
        return None  # nothing it says is known: not taken for a point
    spot = _spot(_first(d, "location", "coordinates", "geolocation"))
    return {
        "n": int(number),
        "plug": plug,
        "kw": round(kw, 1) if kw and 0 < kw <= 1000 else None,
        "dc": dc,
        "raw": raw_state,
        "state": STATES.get(raw_state or ""),
        "since": _when(_first(d, "laststatuschange", "statuschanged", "lastchange")),
        "address": _address(d.get("address")),
        "lat": spot[0] if spot else None,
        "lon": spot[1] if spot else None,
    }


def connectors(body: Any) -> list[dict[str, Any]]:
    """The points in an answer: wherever they are in it (a list, a pillar with its points)."""
    found: dict[int, dict[str, Any]] = {}

    def walk(value: Any, depth: int) -> None:
        if depth > 6:
            return
        if isinstance(value, dict):
            one = connector(value)
            if one is not None:
                found.setdefault(one["n"], one)
                return
            for inner in value.values():
                walk(inner, depth + 1)
        elif isinstance(value, list):
            for inner in value[:50]:
                walk(inner, depth + 1)

    walk(body, 0)
    return [found[n] for n in sorted(found)][:MAX_CONNECTORS]


_PER_KWH = re.compile(r"(\d+(?:[.,]\d+)?)\s*(€|eur|euro|ct|cent)\w*\s*(?:/|pro|per)\s*kwh", re.I)


def _euro(amount: float, unit: str = "€") -> float | None:
    value = amount / 100 if unit.lower().startswith(("ct", "cent")) else amount
    if value > 5:  # a number without its unit, in cents
        value /= 100
    return round(value, 4) if 0.03 <= value <= 3 else None


def price_of(body: Any) -> float | None:
    """The price per kWh in a tariff's answer: a text "0,49 €/kWh" or "49 ct/kWh" first, else the
    number next to a text about kWh (or without any text). None: no tariff, or not per kWh."""
    texts: list[str] = []
    numbers: list[float] = []

    def walk(value: Any, depth: int) -> None:
        if depth > 6:
            return
        if isinstance(value, str):
            texts.append(value)
        elif isinstance(value, dict):
            d = _lower(value)
            info = " ".join(str(v) for k, v in d.items() if "info" in k and isinstance(v, str))
            amount = d.get("price")
            per_kwh = not info or ("kwh" in info.lower() and "min" not in info.lower())
            if isinstance(amount, (int, float)) and not isinstance(amount, bool) and per_kwh:
                numbers.append(float(amount))
            for inner in value.values():
                walk(inner, depth + 1)
        elif isinstance(value, list):
            for inner in value[:50]:
                walk(inner, depth + 1)

    walk(body, 0)
    for text in texts:
        if found := _PER_KWH.search(text):
            value = _euro(float(found.group(1).replace(",", ".")), found.group(2))
            if value is not None:
                return value
    for amount in numbers:
        if (value := _euro(amount)) is not None:
            return value
    return None


# ------------------------------------------------------------------ kept
def _all(data: dict[str, Any]) -> dict[str, Any]:
    kept = data.get(KEY)
    if not isinstance(kept, dict):
        kept = data[KEY] = {}
    return kept


def pillar(data: dict[str, Any], evse: Any) -> dict[str, Any] | None:
    split = split_point(evse)
    if not split:
        return None
    found = (data.get(KEY) or {}).get(_key(split[0]))
    return found if isinstance(found, dict) else None


def point(data: dict[str, Any], evse: Any) -> dict[str, Any] | None:
    """What the operator said of this point, with its price and when it was asked; None: nothing
    known (or turned off)."""
    split = split_point(evse)
    kept = pillar(data, evse)
    if not split or not kept or not enabled(data):
        return None
    found = (kept.get("connectors") or {}).get(str(split[1]))
    if not isinstance(found, dict):
        return None
    tariff = (kept.get("tariffs") or {}).get(str(split[1])) or {}
    return {
        **found,
        "price": tariff.get("price"),
        "checked": kept.get("ok_at"),
        "first": kept.get("first_ok"),
    }


def station_points(data: dict[str, Any], codes: list[dict[str, Any]]) -> list[tuple[str, bool]]:
    """The points the operator named on the pillars of these QR codes: (ID, DC)."""
    if not enabled(data):
        return []
    found: list[tuple[str, bool]] = []
    for key, item in wanted(data, codes).items():
        kept = (data.get(KEY) or {}).get(key) or {}
        for c in (kept.get("connectors") or {}).values():
            if isinstance(c, dict) and c.get("n") and c.get("dc") is not None:
                found.append((f"{item['pillar']}*{c['n']}", bool(c["dc"])))
    return found


def _age(value: Any, now: datetime) -> timedelta | None:
    found = dt_util.parse_datetime(str(value or ""))
    return None if found is None else now - found


def tariff_due(old: dict[str, Any], now: datetime, force: bool = False) -> bool:
    """A point's tariff is asked again: kept by another version, a price not read (after EVERY,
    so at most every 5 minutes), a price read a day ago, or the scan / the button (force)."""
    if force or old.get("v") != TARIFF_VERSION:
        return True
    age = _age(old.get("at"), now)
    if age is None:
        return True
    return age >= (EVERY if old.get("price") is None else TARIFF_EVERY)


def needs_tariff(data: dict[str, Any], evse: Any) -> bool:
    """A point of a QR code whose price is not known (or kept by another version)."""
    split = split_point(evse)
    kept = pillar(data, evse)
    if not split or not kept:
        return True
    old = (kept.get("tariffs") or {}).get(str(split[1])) or {}
    return old.get("price") is None or old.get("v") != TARIFF_VERSION


# ------------------------------------------------------------------ asking
def _headers(site: str, accept: str = "application/json") -> dict[str, str]:
    """As the operator's page sends them (0.5.0rc9): a browser's, from the operator's site."""
    return {"User-Agent": BROWSER_UA, "Accept": accept, "Origin": site, "Referer": f"{site}/"}


async def _json(
    session: aiohttp.ClientSession, method: str, url: str, body: Any = None, site: str = ""
) -> Any:
    """The platform's answer (JSON), or None. Each request goes to the debug log: its address,
    the HTTP status and the beginning of the answer. Redirects are followed on the platform only."""
    site = site or f"https://{urlsplit(url).hostname}"
    async with session.request(
        method, url, json=body, headers=_headers(site), timeout=TIMEOUT, allow_redirects=True
    ) as response:
        text = await response.text(errors="replace")
        _LOGGER.debug(
            "%s %s → HTTP %s: %s", method, url, response.status, " ".join(text[:200].split())
        )
        if response.status != 200 or not on_platform(str(response.url)):
            return None
        try:
            return json.loads(text)
        except ValueError:
            return None


async def _resolve(hass: HomeAssistant, url: str) -> str | None:
    """The operator's name of a "www.m8mit.de/qrpayment" QR: where its page goes on to
    (www.m8mit.de → <operator>.m8mit.de), following the redirects as a browser does."""
    site = f"https://www.{PLATFORM}"
    async with async_get_clientsession(hass).get(
        url, headers=_headers(site, "text/html"), timeout=TIMEOUT, allow_redirects=True
    ) as response:
        _LOGGER.debug("GET %s → HTTP %s at %s", url, response.status, response.url)
        for step in [*response.history, response]:
            if found := slug_of(str(step.url)) or slug_of(step.headers.get("Location", "")):
                return found
    return None


def wanted(data: dict[str, Any], codes: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """The pillars to ask for, from the QR codes of the platform: {key: {pillar, url, numbers}}."""
    found: dict[str, dict[str, Any]] = {}
    for q in codes:
        if not isinstance(q, dict) or not on_platform(q.get("url")):
            continue
        split = split_point(q.get("evse")) or split_point(evse_in(q.get("url")))
        if not split:
            continue
        item = found.setdefault(
            _key(split[0]), {"pillar": split[0], "url": q["url"], "numbers": set()}
        )
        item["numbers"].add(split[1])
    return found


async def refresh(
    hass: HomeAssistant,
    data: dict[str, Any],
    codes: list[dict[str, Any]],
    *,
    plugged_at: datetime | None = None,
    force: bool = False,
) -> bool:
    """Asks the platform about the pillars of these QR codes, those not asked lately. True: it
    answered (what is kept is new). Never fails: a platform that does not answer leaves what
    was kept.

    `force`: the scan (asked even if asked lately, once a minute at most). `plugged_at`: the car
    was plugged in then: a pillar asked before is asked again after a minute ("Start and pay")."""
    if not enabled(data):
        return False
    changed = False
    try:
        async with asyncio.timeout(BUDGET_S):
            for key, item in list(wanted(data, codes).items())[:4]:
                lock = hass.data.setdefault(LOCKS, {}).setdefault(key, asyncio.Lock())
                async with lock:
                    changed |= await _one(hass, data, key, item, plugged_at, force)
    except TimeoutError:
        _LOGGER.debug("The operator's page did not answer in time")
    return changed


def _due(kept: dict[str, Any], now: datetime, plugged_at: datetime | None, force: bool) -> bool:
    """Every 5 minutes; after a minute for a scan, or when the car was plugged in since."""
    last = dt_util.parse_datetime(str(kept.get("at") or ""))
    if last is None or now - last >= EVERY:
        return True
    if now - last < PLUGGED_AFTER:
        return False
    return force or (plugged_at is not None and plugged_at > last)


async def _one(
    hass: HomeAssistant,
    data: dict[str, Any],
    key: str,
    item: dict[str, Any],
    plugged_at: datetime | None,
    force: bool,
) -> bool:
    now = dt_util.utcnow()
    every = _all(data)
    kept: dict[str, Any] = every.get(key) or {}
    if not _due(kept, now, plugged_at, force):
        return False
    kept = {**kept, "pillar": item["pillar"], "at": now.isoformat()}
    every[key] = kept
    for extra in list(every)[:-MAX_PILLARS]:
        every.pop(extra)
    try:
        slug = kept.get("slug") or slug_of(item["url"]) or await _resolve(hass, item["url"])
        if not slug:
            return False
        kept["slug"] = slug
        op = operator_code(slug)
        site = f"https://{slug}.{PLATFORM}"
        base = f"{site}/api"
        cp = quote(item["pillar"], safe="*")
        session = async_get_clientsession(hass)
        found = connectors(
            await _json(session, "GET", f"{base}/chargingpointstatus/{op}/{cp}/", site=site)
        )
        if not found:  # each point by itself
            for number in sorted(item["numbers"])[:MAX_CONNECTORS]:
                one = await _json(
                    session, "GET", f"{base}/connectorstatus/{op}/{cp}/{number}/", site=site
                )
                same = [c for c in connectors(one) if c["n"] == number]
                if not same and isinstance(one, dict):  # an answer without the point's number
                    same = [c for c in [connector({**one, "connectorID": number})] if c]
                found += same
        if not found:
            return False
        kept["connectors"] = {str(c["n"]): c for c in found}
        kept["ok_at"] = now.isoformat()
        kept.setdefault("first_ok", kept["ok_at"])
        tariffs: dict[str, Any] = dict(kept.get("tariffs") or {})
        for c in found:
            old = tariffs.get(str(c["n"])) or {}
            if not tariff_due(old, now, force):
                continue
            # the platform's own shape: any other body is answered 503 (tests/fixtures/m8mit)
            body = {
                "connectorID": {
                    "connectorID": c["n"],
                    "chargingPointID": {"operatorID": op, "chargingPointID": item["pillar"]},
                },
                "paymentType": "CreditCard",
                "identification": "None",
            }
            answer = await _json(session, "POST", f"{base}/loadtariff/", body, site=site)
            price = price_of(answer)
            if price is None:  # each try: the request itself is in the log just before
                _LOGGER.debug(
                    "The tariff of %s point %s was not read (answer: %s)",
                    key,
                    c["n"],
                    type(answer).__name__,
                )
            tariffs[str(c["n"])] = {
                "price": price,
                "at": now.isoformat(),
                "failed": price is None,
                "v": TARIFF_VERSION,
            }
        kept["tariffs"] = tariffs
    except Exception as err:  # noqa: BLE001 - whatever the page does: what was kept is used
        _LOGGER.debug("The operator's page of %s did not answer: %s", key, err)
    return bool(kept.get("ok_at") == now.isoformat())


# ------------------------------------------------------------------ the point the car is at
def suggestion(
    data: dict[str, Any],
    chosen: dict[str, Any],
    codes: list[dict[str, Any]],
    plugged: bool | None,
) -> dict[str, Any] | None:
    """The car is plugged in, the point of this QR is free, another point of its pillar has a car
    there (not charging yet): "Your car seems to be at CS0002 · 1 (CCS). Open that one?". With no
    plug sensor, only a point "preparing" (a car just plugged in) says so."""
    evse = chosen.get("evse")
    split = split_point(evse)
    kept = pillar(data, evse)
    if not split or not kept or plugged is False or not enabled(data):
        return None
    age = _age(kept.get("ok_at"), dt_util.utcnow())
    if age is None or age > SHOWN_FOR:
        return None
    every = kept.get("connectors") or {}
    mine = every.get(str(split[1])) or {}
    if mine.get("raw") not in ("available", "free"):
        return None
    signs = CAR_THERE if plugged else frozenset({"preparing"})
    there = [c for c in every.values() if c.get("n") != split[1] and c.get("raw") in signs]
    if len(there) != 1:
        return None
    other = there[0]
    other_evse = f"{split[0]}*{other['n']}"
    own_qr = next(
        (
            q
            for q in codes
            if q.get("evse") and point_id(q["evse"]) == point_id(other_evse) and q.get("url")
        ),
        None,
    )
    return {
        "evse": other_evse,
        "short": short_code(other_evse),
        "plug": other.get("plug"),
        "dc": other.get("dc"),
        "qr": own_qr["id"] if own_qr else None,
        "url": own_qr["url"] if own_qr else pay_url(other_evse),
        "domain": own_qr["domain"] if own_qr else f"www.{PLATFORM}",
    }
