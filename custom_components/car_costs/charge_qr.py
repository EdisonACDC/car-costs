"""The QR code on a charging station: the operator's own page, one tap away.

Many stations are paid without a card: the QR on the station opens the operator's page (Apple
Pay, PayPal, a card). Car Costs keeps that link, in this Home Assistant only, and offers it again
when the car is parked at that station: "⚡ Start and pay" opens it in the phone's browser. Car
Costs never pays and never sees a card or a payment.

Fake QR stickers stuck over the real one are a known scam, so:

* only https links are kept;
* the domain is always shown, and a domain no operator is known for, a link shortener, or a link
  without the station's ID (or with another station's) is saved only after a warning;
* a new QR with another domain for a station that already has one never replaces it by itself.

When the car parks within the radius (50 m) of a charging station, or the phone is there, the app
proposes to scan its QR; with a QR saved, it offers "Start and pay". Only the area is asked of the
sources (as for the map), never the exact spot.
"""

from __future__ import annotations

import ipaddress
import logging
import re
import uuid
from collections.abc import Callable
from datetime import datetime
from typing import Any
from urllib.parse import unquote, urljoin, urlsplit

import aiohttp
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_call_later, async_track_state_change_event
from homeassistant.util import dt as dt_util

from . import operator_data, parking, places, points, vehicle
from .const import DOMAIN, PANEL_URL_PATH
from .lang import text
from .sources.base import USER_AGENT, evse_key, same_evse
from .sources.base import km as _km
from .tracker import CarCostTracker

_LOGGER = logging.getLogger(__name__)

KEY = "charge_qr"
OPTIONS_KEY = "charge_qr_options"
SENT_KEY = "arrival_sent"
DEFAULTS: dict[str, Any] = {
    "propose_scan": True,
    "notify_arrival": True,
    "radius_m": 50,
    "operator_data": True,  # 0.5.0rc5: plug, power, price and state from the QR's own page
}
MIN_RADIUS = 20
MAX_RADIUS = 300
MAX_SAVED = 200
MAX_URL = 2000
# A saved QR without the station's ID still belongs to a station this near (km); with the same
# operator, a little farther: two sources rarely put a station on the same spot.
SAME_PLACE_KM = 0.03
SAME_OPERATOR_KM = 0.05
# What the car sends when it parks belongs together within this time (seconds).
SETTLE_S = 20.0

# Domains of operators' own payment pages: the domain or any of its subdomains.
KNOWN_DOMAINS = (
    "m8mit.de",
    "aral.de",
    "aralpulse.com",
    "allego.eu",
    "be-energised.com",
    "chargepoint.com",
    "edeka.de",
    "elli.eco",
    "enbw.com",
    "eon.de",
    "eon.com",
    "ewe-go.de",
    "fastned.nl",
    "fastnedcharging.com",
    "has-to-be.com",
    "ionity.eu",
    "kaufland.de",
    "lidl.de",
    "mer.eco",
    "plugsurfing.com",
    "shell.com",
    "shellrecharge.com",
    "tesla.com",
    "totalenergies.de",
    "virta.global",
)
# A short link hides where it goes: never trusted.
SHORTENERS = (
    "bit.ly",
    "buff.ly",
    "cutt.ly",
    "goo.gl",
    "is.gd",
    "ow.ly",
    "qrco.de",
    "rb.gy",
    "rebrand.ly",
    "s.id",
    "shorturl.at",
    "t.co",
    "t.ly",
    "tiny.cc",
    "tinyurl.com",
)

# An EVSE ID in a link: "DE*XYZ*E0009999CS0002*01", also without the stars or %2A-encoded.
_EVSE_IN = re.compile(
    r"(?<![A-Z0-9])[A-Z]{2}\*?[A-Z0-9]{3}\*?E[A-Z0-9]+(?:\*[A-Z0-9]+)*(?![A-Z0-9])"
)


# ------------------------------------------------------------------ options
def options(data: dict[str, Any]) -> dict[str, Any]:
    return {**DEFAULTS, **(data.get(OPTIONS_KEY) or {})}


def set_options(
    data: dict[str, Any],
    propose_scan: bool | None = None,
    notify_arrival: bool | None = None,
    radius_m: float | None = None,
    operator_data: bool | None = None,
) -> dict[str, Any]:
    chosen = options(data)
    if operator_data is not None:
        chosen["operator_data"] = bool(operator_data)
    if propose_scan is not None:
        chosen["propose_scan"] = bool(propose_scan)
    if notify_arrival is not None:
        chosen["notify_arrival"] = bool(notify_arrival)
    if radius_m is not None:
        chosen["radius_m"] = int(min(MAX_RADIUS, max(MIN_RADIUS, round(radius_m))))
    data[OPTIONS_KEY] = chosen
    return chosen


# ------------------------------------------------------------------ a link
def evse_of(link: str) -> dict[str, Any] | None:
    """The charge point's ID in a link: {"evse", "key", "point"} or None."""
    plain = unquote(unquote(link)).upper()
    for found in _EVSE_IN.findall(plain):
        key = evse_key(found)
        if key is None:
            continue
        parts = found.split("*")
        point = parts[-1] if len(parts) >= 4 and len(parts[-1]) <= 3 else None
        return {"evse": found, "key": key, "point": point}
    return None


def _station_keys(station: dict[str, Any]) -> list[str]:
    return [k for k in (evse_key(e) for e in station.get("evse") or []) if k]


def _point_of(
    found: dict[str, Any] | None, station: dict[str, Any]
) -> tuple[str | None, str | None]:
    """(the ID, as the station writes it where it has it; the charge point's number "01"): as
    the link writes it, or what its ID adds to the station's. No number: the QR of a whole pillar
    (or station)."""
    if found is None:
        return None, None
    for known in station.get("evse") or []:
        if points.same_point(found["evse"], known) and points.number_of(known):
            return points.written(known), points.number_of(known)
    if found["point"]:
        return found["evse"], str(found["point"])
    for key in _station_keys(station):
        extra = len(found["key"]) - len(key)
        if 0 < extra <= 3 and found["key"].startswith(key):
            return found["evse"], str(found["key"][len(key) :])
    return found["evse"], None


def _host_is_address(host: str) -> bool:
    try:
        ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        return False
    return True


def _under(host: str, domains: tuple[str, ...]) -> bool:
    return any(host == d or host.endswith(f".{d}") for d in domains)


def check(link: str, station: dict[str, Any]) -> dict[str, Any]:
    """What can be told of a link before it is kept.

    ``refused``: not https (or not a link at all). ``warn``: reasons to look twice
    ("unknown_domain", "shortener", "no_id", "other_station")."""
    link = str(link or "").strip()
    try:
        parts = urlsplit(link)
        host = (parts.hostname or "").lower()
    except ValueError:
        parts, host = None, ""
    if parts is None or parts.scheme.lower() != "https" or not host or len(link) > MAX_URL:
        return {"refused": "not_https", "domain": host or None}
    if parts.username or parts.password:
        return {"refused": "not_https", "domain": host}
    found = evse_of(link)
    keys = _station_keys(station)
    warn: list[str] = []
    odd = _host_is_address(host) or "xn--" in host
    shortener = _under(host, SHORTENERS)
    known = not odd and not shortener and _under(host, KNOWN_DOMAINS)
    if shortener:
        warn.append("shortener")
    elif not known:
        warn.append("unknown_domain")
    if found is None:
        warn.append("no_id")
    elif keys and not any(same_evse(found["key"], k) for k in keys):
        warn.append("other_station")
    evse, point = _point_of(found, station)
    return {
        "refused": None,
        "url": link,
        "domain": host,
        "known": known,
        "evse": evse,
        "point": point,
        "short": points.short_code(evse),
        "warn": warn,
    }


# ------------------------------------------------------------------ what is saved
READ_RESULTS = ("read", "no_qr", "unreadable", "no_decoder")
_READ_WORDS = {
    "read": "QR letto",
    "no_qr": "nessun QR trovato",
    "unreadable": "immagine non leggibile",
    "no_decoder": "lettore di QR non caricato",
}


def read_note(d: dict[str, Any]) -> tuple[int, str]:
    """A line for Home Assistant's log: how a QR was looked for (never the picture or the link)."""
    result = d.get("result", "no_qr")
    source = "foto" if d.get("source", "photo") == "photo" else "fotocamera"
    facts = [f"{_READ_WORDS.get(result, result)} ({source})"]
    if d.get("type"):
        facts.append(str(d["type"]))
    if d.get("size_kb") is not None:
        facts.append(f"{d['size_kb']} kB")
    if d.get("width") and d.get("height"):
        facts.append(f"{d['width']}×{d['height']} px")
    if d.get("tries") is not None:
        facts.append(f"{d['tries']} tentativi")
    if d.get("ms") is not None:
        facts.append(f"{d['ms']} ms" + (", tempo scaduto" if d.get("time_up") else ""))
    if d.get("error"):
        facts.append(f"errore: {d['error']}")
    level = logging.INFO if result == "read" else logging.WARNING
    return level, "Lettura del QR: " + ", ".join(facts)


def _complete(item: dict[str, Any]) -> bool:
    """What a QR saved by an older version lacks: the code on the sticker ("CS0002 · 1") and the
    point's number, from its ID. True: something was added."""
    evse = item.get("evse")
    if not evse:
        return False
    added = False
    if not item.get("short") and points.short_code(evse):
        item["short"] = points.short_code(evse)
        added = True
    if not item.get("point") and points.number_of(evse):
        item["point"] = points.number_of(evse)
        added = True
    return added


def migrate(data: dict[str, Any]) -> bool:
    """The QR codes saved before 0.5.0rc1, completed. True: to be saved."""
    return any([_complete(q) for q in data.get(KEY) or []])


def saved(data: dict[str, Any]) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = data.get(KEY) or []
    for q in found:
        _complete(q)
    return found


def _operator(value: Any) -> str:
    words = re.findall(r"[a-z0-9äöüß]+", str(value or "").lower())
    return words[0] if words else ""


def _belongs(item: dict[str, Any], station: dict[str, Any]) -> bool:
    if item.get("station") and item["station"] == station.get("id"):
        return True
    key = evse_key(item.get("evse"))
    if key and any(same_evse(key, k) for k in _station_keys(station)):
        return True
    site = points.site_of(item.get("evse"))
    if site and any(site == points.site_of(e) for e in station.get("evse") or []):
        return True
    lat, lon = station.get("lat"), station.get("lon")
    if lat is None or lon is None or item.get("lat") is None or item.get("lon") is None:
        return False
    away = _km((item["lat"], item["lon"]), lat, lon)
    if away <= SAME_PLACE_KM:
        return True
    named = same_operator(item.get("operator"), station) or same_operator(item.get("name"), station)
    return bool(away <= SAME_OPERATOR_KM and named)


def same_operator(name: Any, station: dict[str, Any]) -> bool:
    """Whether a name ("Erfunden Handel KG") is the station's operator's or its own name's."""
    theirs = {_operator(station.get("operator")), _operator(station.get("name"))} - {""}
    return bool(_operator(name) and _operator(name) in theirs)


def for_station(data: dict[str, Any], station: dict[str, Any]) -> list[dict[str, Any]]:
    """The QR codes saved for this station: one for each charge point, pillar or the station."""
    mine = [q for q in saved(data) if _belongs(q, station)]
    return sorted(mine, key=lambda q: (q.get("point") is None, str(q.get("evse") or "")))


def _same_slot(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """Whether two QR codes are for the same charge point (or the same pillar, or both for the
    whole station): one replaces the other."""
    if bool(a.get("point")) != bool(b.get("point")) or bool(a.get("evse")) != bool(b.get("evse")):
        return False
    if a.get("point"):
        return points.same_point(a["evse"], b["evse"])
    if a.get("evse"):
        return evse_key(points.pillar_of(a["evse"]) or a["evse"]) == evse_key(
            points.pillar_of(b["evse"]) or b["evse"]
        )
    return True


def qr_for_point(codes: list[dict[str, Any]], point: dict[str, Any]) -> dict[str, Any] | None:
    """The QR to start at this point: its own; else its pillar's or the station's, and then which
    point was used is asked ("ask")."""

    def pick(q: dict[str, Any], ask: bool) -> dict[str, Any]:
        return {"id": q["id"], "url": q["url"], "domain": q["domain"], "ask": ask}

    evse = point.get("evse")
    if evse:
        own = next(
            (q for q in codes if q.get("point") and points.same_point(q.get("evse"), evse)), None
        )
        if own:
            return pick(own, False)
        pillar = next(
            (
                q
                for q in codes
                if not q.get("point") and q.get("evse") and points.on_pillar(evse, q["evse"])
            ),
            None,
        )
        if pillar:
            return pick(pillar, True)
    whole = next((q for q in codes if not q.get("evse")), None)
    return pick(whole, True) if whole else None


def save(
    data: dict[str, Any], station: dict[str, Any], link: str, confirm: bool = False
) -> dict[str, Any]:
    """Keep the link of a station's QR.

    status "refused" (not https), "check" (a warning or another domain than the one saved: ask
    first, nothing kept), "saved"."""
    looked = check(link, station)
    if looked["refused"]:
        return {"status": "refused", "reason": looked["refused"], "domain": looked["domain"]}
    point = looked["point"]
    same = next((q for q in for_station(data, station) if _same_slot(q, looked)), None)
    other_domain = same is not None and same["domain"] != looked["domain"]
    if same is not None and same["url"] == looked["url"]:
        # the same QR once more: nothing changes, and it is said so ("saved since 05/12")
        return {"status": "saved", "qr": same, "check": looked, "already": True}
    if not confirm and (looked["warn"] or other_domain):
        return {
            "status": "check",
            "check": looked,
            "old_domain": same["domain"] if same and other_domain else None,
        }
    item = {
        "id": same["id"] if same else uuid.uuid4().hex[:12],
        "station": station.get("id"),
        "name": str(station.get("name") or "")[:80] or None,
        "operator": str(station.get("operator") or "")[:80] or None,
        "address": str(station.get("address") or "")[:120] or None,
        "lat": station.get("lat"),
        "lon": station.get("lon"),
        "evse": looked["evse"],
        "point": point,
        "short": looked["short"],
        "url": looked["url"],
        "domain": looked["domain"],
        "warned": bool(looked["warn"]),
        "saved": dt_util.utcnow().isoformat(),
    }
    kept = [q for q in saved(data) if q is not same]
    data[KEY] = [*kept, item][-MAX_SAVED:]
    # "replaced": a new QR took the place of the old one of that point ("QR updated – CS0002 · 1")
    return {
        "status": "saved",
        "qr": item,
        "check": looked,
        "already": False,
        "replaced": same is not None,
    }


PROBE_TIMEOUT = aiohttp.ClientTimeout(total=8)
GONE = (404, 410)
MAX_HOPS = 4


def probeable(url: str) -> bool:
    """Whether Home Assistant may ask this address: https, a name under one of KNOWN_DOMAINS,
    the usual port, nothing in front of the host. Anything else is never contacted."""
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
        port = parts.port
    except ValueError:
        return False
    return (
        parts.scheme.lower() == "https"
        and "." in host
        and port in (None, 443)
        and not parts.username
        and not parts.password
        and not _host_is_address(host)
        and "xn--" not in host
        and _under(host, KNOWN_DOMAINS)
    )


async def probe(hass: HomeAssistant, data: dict[str, Any], qr_id: str) -> dict[str, Any]:
    """Whether the operator's page of a saved QR still answers, after "Start and pay": "gone" for
    404/410 (the QR on the pillar may have changed). Only an https link to a known operator's
    domain is asked, and a redirect only to another one of them (a few hops, each checked):
    any other address is kept but never contacted ("unchecked"). Nothing is sent but the request
    for the page."""
    item = next((q for q in saved(data) if q.get("id") == qr_id), None)
    if item is None:
        return {"known": False, "status": None, "gone": False}
    url = str(item.get("url") or "")
    unchecked = {"known": True, "status": None, "gone": False, "unchecked": True}
    session = async_get_clientsession(hass)
    for _hop in range(MAX_HOPS + 1):
        if not probeable(url):
            return unchecked
        try:
            async with session.get(
                url,
                headers={"User-Agent": USER_AGENT},
                timeout=PROBE_TIMEOUT,
                allow_redirects=False,
            ) as response:
                status = response.status
                where = response.headers.get("Location")
        except (aiohttp.ClientError, TimeoutError):
            return {"known": True, "status": None, "gone": False}
        if status in (301, 302, 303, 307, 308) and where:
            url = urljoin(url, where)  # checked again at the top of the loop
            continue
        return {"known": True, "status": status, "gone": status in GONE}
    return unchecked


# ------------------------------------------------- the QR's own page (0.5.0rc5)
def car_plugged(tracker: CarCostTracker) -> tuple[bool | None, datetime | None]:
    """Whether the car is plugged in, and since when (None: no sensor says it)."""
    hass, roles = tracker.hass, vehicle.roles_of(tracker)
    state = vehicle._state(hass, roles.get("plug"))
    plugged = vehicle._on_off(state)
    if plugged is not None and state is not None:
        return plugged, state.last_changed if plugged else None
    _raw, category = vehicle.charge_state(hass, roles)
    if category is None:
        return None, None
    charging = vehicle._state(hass, roles.get("charge_state"))
    on = category != "unplugged"
    return on, charging.last_changed if on and charging is not None else None


async def live_points(tracker: CarCostTracker, qr_ids: list[str]) -> dict[str, Any]:
    """What the QR's own page says now of the points of these QR codes (asked at most every 5
    minutes), and for each QR whose point is free while the car seems plugged in at another
    point of that pillar: that point ("Your car seems to be at CS0002 · 1. Open that one?")."""
    data = tracker.data
    every = saved(data)
    codes = [q for q in every if q.get("id") in qr_ids]
    plugged, since = car_plugged(tracker)
    changed = await operator_data.refresh(tracker.hass, data, codes, plugged_at=since)
    if changed:
        tracker.save()
    suggest = {}
    for q in codes:
        if found := operator_data.suggestion(data, q, every, plugged):
            suggest[q["id"]] = found
    return {
        "enabled": operator_data.enabled(data),
        "changed": changed,
        "points": {q["evse"]: operator_data.point(data, q["evse"]) for q in codes if q.get("evse")},
        "suggest": suggest,
    }


async def learn(tracker: CarCostTracker, qr_id: str) -> dict[str, Any] | None:
    """At the scan: the point's plug, power, address and price from its page, kept on it."""
    item = next((q for q in saved(tracker.data) if q.get("id") == qr_id), None)
    if item is None or not operator_data.on_platform(item.get("url")):
        return None
    await operator_data.refresh(tracker.hass, tracker.data, [item], force=True)
    found = operator_data.point(tracker.data, item.get("evse"))
    if found and found.get("address") and not item.get("address"):
        item["address"] = found["address"]
    return found


def fix_later(tracker: CarCostTracker) -> None:
    """Once after an update, in the background: the QR codes of the platform saved before get
    their point's plug and price (those not asked for a day)."""
    data = tracker.data
    if not operator_data.enabled(data):
        return
    now = dt_util.utcnow()
    codes = []
    for q in saved(data):
        if not operator_data.on_platform(q.get("url")):
            continue
        kept = operator_data.pillar(data, q.get("evse")) or {}
        last = dt_util.parse_datetime(str(kept.get("ok_at") or ""))
        old = last is None or now - last > operator_data.TARIFF_EVERY
        if old or operator_data.needs_tariff(data, q.get("evse")):  # no price: asked again
            codes.append(q)
    if not codes:
        return

    async def run() -> None:
        changed = False
        for start in range(0, len(codes), 4):
            changed |= await operator_data.refresh(tracker.hass, data, codes[start : start + 4])
        if changed:
            tracker.changed()

    tracker.entry.async_create_background_task(tracker.hass, run(), f"{DOMAIN}_operator_data")


async def refresh_all(tracker: CarCostTracker) -> dict[str, Any]:
    """The button "Update charge point data now" (Settings → Advanced): every saved QR code of
    the platform asked again, its state and its tariff, even if asked lately."""
    data = tracker.data
    if not operator_data.enabled(data):
        return {"enabled": False, "points": 0, "prices": 0}
    codes = [q for q in saved(data) if operator_data.on_platform(q.get("url"))]
    for start in range(0, len(codes), 4):
        await operator_data.refresh(tracker.hass, data, codes[start : start + 4], force=True)
    found = [operator_data.point(data, q.get("evse")) for q in codes if q.get("evse")]
    tracker.changed()
    return {
        "enabled": True,
        "points": sum(1 for f in found if f),
        "prices": sum(1 for f in found if f and f.get("price") is not None),
    }


def remove(data: dict[str, Any], qr_id: str) -> bool:
    before = saved(data)
    data[KEY] = [q for q in before if q.get("id") != qr_id]
    return len(data[KEY]) != len(before)


# ------------------------------------------------------------------ arrival
def short_name(station: dict[str, Any]) -> str:
    """ "Muster Beispielweg": the name's first word and the street, when both are known."""
    name = str(station.get("name") or station.get("operator") or "").strip()
    street = str(station.get("address") or "").split(",")[0].strip()
    street = re.sub(r"\s+\d+\s*[a-zA-Z]?$", "", street)
    first = name.split(" ")[0].split("/")[0].strip() if name else ""
    if first and street and street.casefold() not in name.casefold():
        return f"{first} {street}"
    return name or street


def _public(station: dict[str, Any]) -> dict[str, Any]:
    keys = (
        *("id", "name", "operator", "address", "lat", "lon", "evse"),
        *("points", "usual", "last", "fit", "kw_car"),
    )
    return {k: station.get(k) for k in keys} | {"short": short_name(station)}


def _asks_point(
    tracker: CarCostTracker, found: dict[str, Any], codes: list[dict[str, Any]], since: Any
) -> bool:
    """Charging there with the QR of a whole pillar (or station): which point is it? Asked once
    for each parking, unless it was told already."""
    if not codes or all(q.get("point") for q in codes):
        return False
    if len([p for p in found.get("points") or [] if p.get("qr") and p["qr"]["ask"]]) < 2:
        return False
    used = tracker.data.get(points.USED_KEY) or {}
    if used.get("at") and since and str(used["at"]) >= str(since):
        return False
    _raw, category = vehicle.charge_state(tracker.hass, vehicle.roles_of(tracker))
    return category == "charging"


async def _station_at(
    tracker: CarCostTracker, lat: float, lon: float, radius_m: int
) -> tuple[dict[str, Any], float] | None:
    """The nearest charging station within the radius (also one only known by a saved QR)."""
    try:
        found = (await places.chargers_around(tracker, round(lat, 2), round(lon, 2), 5))[0]
    except Exception:  # noqa: BLE001 - the saved QR codes are still known
        _LOGGER.debug("Could not ask for the stations around", exc_info=True)
        found = []
    known = [
        {
            "id": q.get("station") or f"qr{q['id']}",
            "name": q.get("name"),
            "operator": q.get("operator"),
            "address": q.get("address"),
            "lat": q["lat"],
            "lon": q["lon"],
            "evse": [q["evse"]] if q.get("evse") else [],
        }
        for q in saved(tracker.data)
        if q.get("lat") is not None and q.get("lon") is not None
    ]
    near = sorted(
        (
            (_km((lat, lon), s["lat"], s["lon"]) * 1000, s)
            for s in [*found, *known]
            if s.get("lat") is not None and s.get("lon") is not None
        ),
        key=lambda pair: pair[0],
    )
    if not near or near[0][0] > radius_m:
        return None
    return near[0][1], near[0][0]


def parked_spot(tracker: CarCostTracker) -> dict[str, Any] | None:
    """Where the car stands: parked (not driving), with a position that is up to date."""
    roles = vehicle.roles_of(tracker)
    if "location" not in roles:
        return None
    where = parking.car_location(tracker, roles)
    if not where or "lat" not in where or where.get("home"):
        return None
    if where.get("status") != "parked" or where.get("stale"):
        return None
    return where


async def arrival(
    tracker: CarCostTracker, phone: tuple[float, float] | None = None
) -> dict[str, Any] | None:
    """The charging station the car is parked at (or the phone is at), and its QR codes.

    ``propose_scan``: no QR saved there yet, and the option is on."""
    chosen = options(tracker.data)
    spots: list[tuple[str, float, float, str | None]] = []
    if where := parked_spot(tracker):
        spots.append(("car", where["lat"], where["lon"], where.get("at")))
    if phone is not None:
        spots.append(("phone", phone[0], phone[1], None))
    for via, lat, lon, since in spots:
        at = await _station_at(tracker, lat, lon, chosen["radius_m"])
        if at is None:
            continue
        station, metres = at
        codes = for_station(tracker.data, station)
        seen = points.describe(tracker, station)
        return {
            "via": via,
            "since": since,
            "metres": round(metres),
            "station": _public(seen),
            "qr": codes,
            "offer": [p["evse"] for p in points.offer(seen) if p.get("evse")],
            "live": [q["id"] for q in codes if operator_data.on_platform(q.get("url"))],
            "ask_point": via == "car" and _asks_point(tracker, seen, codes, since),
            "propose_scan": bool(chosen["propose_scan"] and not codes),
            "options": chosen,
        }
    return None


# ------------------------------------------------------------------ the notice
async def notify_arrival(
    hass: HomeAssistant, tracker: CarCostTracker, found: dict[str, Any]
) -> bool:
    """ "Are you at the station? Scan the QR", or "…: start charging" with the link."""
    from .devices import hub_of  # noqa: PLC0415

    chosen = found["options"]
    name = found["station"]["short"] or text(hass, "a_charger")
    tag = f"{DOMAIN}_{tracker.entry.entry_id}_arrival"
    title = f"{text(hass, 'app_name')} · {tracker.entry.title}"
    codes = found["qr"]
    offered = [
        p
        for e in found.get("offer") or []
        for p in found["station"].get("points") or []
        if p.get("evse") == e and p.get("qr")
    ]
    if offered:
        if not chosen["notify_arrival"]:
            return False
        first = offered[0]
        message = text(hass, "arrival_point", station=name, point=_point_label(first))
        if free := [_point_label(p) for p in offered[1:]]:
            message += " · " + text(hass, "arrival_free", points=", ".join(free[:3]))
        data = {
            "title": title,
            "message": message,
            "data": {
                "tag": tag,
                "url": first["qr"]["url"],
                "clickAction": first["qr"]["url"],
                "actions": [
                    {"action": "URI", "title": f"⚡ {_point_label(p)}", "uri": p["qr"]["url"]}
                    for p in offered[:3]
                ],
            },
        }
    elif codes:
        if not chosen["notify_arrival"]:
            return False
        actions = [
            {
                "action": "URI",
                "title": text(hass, "start_pay")
                + (f" · {q['point']}" if q.get("point") and len(codes) > 1 else ""),
                "uri": q["url"],
            }
            for q in codes[:3]
        ]
        data = {
            "title": title,
            "message": text(hass, "arrival_start", station=name),
            "data": {
                "tag": tag,
                "url": codes[0]["url"],
                "clickAction": codes[0]["url"],
                "actions": actions,
            },
        }
    else:
        if not chosen["propose_scan"]:
            return False
        link = f"/{PANEL_URL_PATH}?scan=1"
        data = {
            "title": title,
            "message": text(hass, "arrival_scan", station=name),
            "data": {
                "tag": tag,
                "url": link,
                "clickAction": link,
                "actions": [{"action": "URI", "title": text(hass, "scan_qr"), "uri": link}],
            },
        }
    for service in hub_of(hass).notify:
        try:
            await hass.services.async_call("notify", service, data, blocking=False)
        except Exception:  # noqa: BLE001 - a missing phone must not stop the others
            _LOGGER.warning("Could not notify %s", service)
    return True


def _point_label(point: dict[str, Any]) -> str:
    """ "CS0002 · 01 CCS"; the plug only when it is certain (0.5.0rc4)"""
    plug = point.get("plug") if point.get("plug_sure") is not False else None
    return " ".join(str(x) for x in (point.get("short"), plug) if x and x != "?")


class ArrivalWatcher:
    """Once for each parking at a charging station: the notice on the phones."""

    def __init__(self, tracker: CarCostTracker) -> None:
        self.tracker = tracker
        self.hass: HomeAssistant = tracker.hass
        self.roles = vehicle.roles_of(tracker)
        self._unsub: Callable[[], None] | None = None
        self._timer: Callable[[], None] | None = None

    @callback
    def async_start(self) -> None:
        if "location" not in self.roles:
            return
        watched = [self.roles[r] for r in ("location", "motion") if r in self.roles]
        self._unsub = async_track_state_change_event(self.hass, watched, self._changed)
        self._later()

    @callback
    def async_stop(self) -> None:
        if self._unsub:
            self._unsub()
            self._unsub = None
        if self._timer:
            self._timer()
            self._timer = None

    @callback
    def _changed(self, _event: Event[EventStateChangedData]) -> None:
        self._later()

    @callback
    def _later(self) -> None:
        if self._timer:
            self._timer()
        self._timer = async_call_later(self.hass, SETTLE_S, self._run)

    @callback
    def _run(self, _now: Any) -> None:
        self._timer = None
        self.tracker.entry.async_create_background_task(
            self.hass, self.async_check(), f"{DOMAIN}_arrival"
        )

    async def async_check(self) -> None:
        chosen = options(self.tracker.data)
        if not (chosen["propose_scan"] or chosen["notify_arrival"]):
            return
        found = await arrival(self.tracker)
        if found is None or found["via"] != "car":
            return
        key = f"{found['station']['id']}|{found['since']}"
        if self.tracker.data.get(SENT_KEY) == key:
            return
        _raw, category = vehicle.charge_state(self.hass, self.roles)
        if found["qr"] and category == "charging":
            return  # already charging: "start charging" says nothing new
        if await notify_arrival(self.hass, self.tracker, found):
            self.tracker.data[SENT_KEY] = key
            self.tracker.save()
