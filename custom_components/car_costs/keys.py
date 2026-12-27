"""The optional keys of the map (0.5.1 b4): tried, saved and removed also from the app.

Only administrators reach this (websocket commands with ``require_admin``). A key never goes back
whole to the app nor into the log: only its first and last four characters, ``e82f…3097``.
Saving writes the integration's options, which reloads the car: the source is used at once,
without restarting Home Assistant, even if an earlier key had been refused.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from . import sources
from .const import CONF_OCM_KEY, CONF_TANKERKOENIG_KEY, DEFAULTS
from .sources import ocm
from .sources.base import SourceError, get_json
from .sources.de import TANKERKOENIG

KEYS = {"openchargemap": CONF_OCM_KEY, "tankerkoenig": CONF_TANKERKOENIG_KEY}
PAGES = {
    "openchargemap": "https://openchargemap.org/site/profile/applications",
    "tankerkoenig": "https://creativecommons.tankerkoenig.de/",
}
MAX_LENGTH = 200
# a place where both answer (Frankfurt): the test only asks whether the key is accepted
_LAT, _LON = 50.11, 8.68
TESTED = "car_costs_key_tests"


def mask(key: str | None) -> str:
    """``e82f…3097``; a short key shows only its end."""
    key = str(key or "").strip()
    if not key:
        return ""
    if len(key) <= 8:
        return "…" + key[-2:]
    return f"{key[:4]}…{key[-4:]}"


def clean(key: Any) -> str | None:
    """The key as typed or pasted, without spaces around it; None if it cannot be one."""
    value = str(key or "").strip()
    if not value or len(value) > MAX_LENGTH or not value.isprintable() or " " in value:
        return None
    if looks_masked(value):
        return None
    return value


def looks_masked(key: Any) -> bool:
    """0.5.1: what the app shows (``e82f…3097``) is never a key: it is not saved."""
    value = str(key or "").strip()
    return "…" in value or "..." in value


def same_key(hass: HomeAssistant, entry: ConfigEntry) -> list[str]:
    """The sources whose key is the same as another one's (each service gives its own)."""
    values = _values(entry)
    found = {s: str(values.opt(o) or "").strip() for s, o in KEYS.items()}
    return sorted(s for s, k in found.items() if k and list(found.values()).count(k) > 1)


def _values(entry: ConfigEntry) -> SimpleNamespace:
    def opt(key: str) -> Any:
        if key in entry.options:
            return entry.options[key]
        if key in entry.data:
            return entry.data[key]
        return DEFAULTS.get(key)

    return SimpleNamespace(opt=opt)


def listing(hass: HomeAssistant, entry: ConfigEntry) -> list[dict[str, Any]]:
    """Each key: whether there is one (masked), its source's state and where to get one."""
    values = _values(entry)
    known = {s["id"]: s for s in sources.status(SimpleNamespace(hass=hass, opt=values.opt))}
    twins = same_key(hass, entry)
    result = []
    for source, option in KEYS.items():
        s = known.get(source, {})
        key = str(values.opt(option) or "").strip()
        result.append(
            {
                "id": source,
                "name": s.get("name", source),
                "kind": s.get("kind"),
                "countries": s.get("countries", []),
                "has_key": bool(key),
                "masked": mask(key),
                "state": s.get("state"),
                "at": s.get("at"),
                "page": PAGES[source],
                # 0.5.1: the same key as the other source's: said, it is surely wrong
                # the last test of the saved key: "ok", "refused" or None
                "tested": hass.data.get(TESTED, {}).get((source, key)) if key else None,
                "same_as": next((o for o in twins if o != source), None)
                if source in twins
                else None,
            }
        )
    return result


def forget_refusals(hass: HomeAssistant, source: str | None = None) -> None:
    """A refused key is not remembered any more: the next one (or the same) is asked again."""
    bad = hass.data.get(ocm.BAD_KEYS, {})
    seen = hass.data.get(sources._STATUS, {})  # noqa: SLF001 - the same package
    for name in [source] if source else list(KEYS):
        bad.pop(name, None)
        if name in seen and seen[name][0] in ("error", "bad_key"):
            seen.pop(name)


def used_by(entry: ConfigEntry, source: str, key: str) -> str | None:
    """The other source that already has this key."""
    values = _values(entry)
    return next(
        (s for s, o in KEYS.items() if s != source and str(values.opt(o) or "").strip() == key),
        None,
    )


def remember(hass: HomeAssistant, source: str, key: str, result: dict[str, Any]) -> None:
    """Kept in memory only, to say which of two twin keys is the wrong one."""
    if result.get("error") != "unreachable":
        hass.data.setdefault(TESTED, {})[(source, key)] = "ok" if result["ok"] else "refused"


async def test(hass: HomeAssistant, source: str, key: str) -> dict[str, Any]:
    """One small request with the key: {"ok": True} or {"ok": False, "status": 403}."""
    try:
        if source == "openchargemap":
            data = await get_json(
                hass,
                ocm.OCM,
                {
                    "latitude": _LAT,
                    "longitude": _LON,
                    "distance": 2,
                    "distanceunit": "KM",
                    "maxresults": 1,
                    "key": key,
                },
            )
            ok = isinstance(data, list)
        else:
            data = await get_json(
                hass,
                TANKERKOENIG,
                {"lat": _LAT, "lng": _LON, "rad": 1, "sort": "dist", "type": "all", "apikey": key},
            )
            ok = isinstance(data, dict) and bool(data.get("ok"))
    except SourceError as err:
        text = str(err)
        if text.startswith("HTTP "):
            code = int(text[5:]) if text[5:].isdigit() else None
            if code in (401, 403):
                return {"ok": False, "status": code}
            return {"ok": False, "status": code, "error": "unreachable"}
        return {"ok": False, "status": None, "error": "unreachable"}
    return {"ok": True} if ok else {"ok": False, "status": 200}


def save(hass: HomeAssistant, entry: ConfigEntry, source: str, key: str | None) -> None:
    """The key written in the options (None: removed); the car is reloaded with it."""
    forget_refusals(hass, source)
    options = {**entry.options, KEYS[source]: key}
    hass.config_entries.async_update_entry(entry, options=options)
