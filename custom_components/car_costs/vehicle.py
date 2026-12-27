"""The car as Home Assistant knows it: a device of any car integration (MySkoda, or another brand).

Nothing here depends on names the user may have given: the entities of the chosen device are found
by their domain, device class and the integration's own keys. Every role can be corrected by hand
in the options (``car_overrides``: only what differs from what was found is stored).

Commands are a fixed list. Nobody, least of all a linked phone, can name a service or an entity.
"""

from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass
from datetime import timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Context, HomeAssistant, State
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError, Unauthorized
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import IntegrationNotLoaded, async_get_loaded_integration
from homeassistant.util import dt as dt_util
from homeassistant.util import slugify
from homeassistant.util.location import distance

from .const import CONF_CAR_DEVICE, CONF_CAR_OVERRIDES, NEAR_HOME_KM

if TYPE_CHECKING:
    from .tracker import CarCostTracker

_LOGGER = logging.getLogger(__name__)

# The car is woken from here at most this often: every wake-up costs its 12 V battery.
REFRESH_EVERY = timedelta(minutes=10)

# How long a command is waited for before it is reported as sent (the car may take longer).
COMMAND_WAIT = 20.0

OPENINGS = "openings"
OPENING_CLASSES = ("door", "window", "opening", "garage_door")


@dataclass(frozen=True)
class Role:
    """How one thing about the car is recognised among the entities of its device."""

    domains: tuple[str, ...]
    classes: tuple[str, ...] = ()  # device classes that count in its favour
    units: tuple[str, ...] = ()
    words: str = ""  # a pattern in the integration's keys, the entity id or the name
    avoid: str = ""
    keys: tuple[str, ...] = ()  # translation keys of known integrations (MySkoda and others)
    need: bool = True  # without a matching word or key it is not taken
    class_is_enough: bool = False  # the device class alone says what it is
    prefer: str = ""  # among the matches these win (only with the role's device class)


# In the order they are searched: an entity is used for one role only.
ROLES: dict[str, Role] = {
    "image": Role(("image",), words=r"render|vehicle|car|veicolo|fahrzeug", need=False),
    "location": Role(("device_tracker",), need=False),
    "odometer": Role(
        ("sensor",),
        words=r"odometer|mileage|milage|chilometraggio|kilometerstand|contachilometri|tachometer",
        avoid=r"trip|service|inspection|(^|_)oil(_|$)|range|autonomia|reichweite",
        keys=("milage", "mileage", "odometer"),
    ),
    "battery": Role(
        ("sensor",),
        classes=("battery",),
        words=r"battery_?(percentage|level|soc)|state_of_charge|batteria|batteriestand|ladestand",
        avoid=r"target|limit|(^|_)min(_|$)|minimum|12v|(^|_)aux|(^|_)key(_|$)|(^|_)care(_|$)",
        keys=("battery_percentage", "battery_level", "soc"),
        class_is_enough=True,
    ),
    "charge_state": Role(
        ("sensor", "binary_sensor"),
        classes=("battery_charging",),
        words=r"charging_?state|charge_?state|charging_?status|stato_di_carica|ladestatus|ladezustand",
        avoid=r"power|rate|time|remaining|type|mode|connector|lock",
        keys=("charging_state", "charging_status"),
        class_is_enough=True,
    ),
    "charge_power": Role(
        ("sensor",),
        classes=("power",),
        words=r"charg|carica|lade",
        keys=("charging_power",),
        need=False,
    ),
    "charge_time": Role(
        ("sensor",),
        classes=("duration",),
        words=r"remaining.*charg|charg.*(remaining|time)|tempo_di_ricarica|ladezeit",
        keys=("remaining_charging_time",),
    ),
    "range_electric": Role(
        ("sensor",),
        classes=("distance",),
        words=r"electric_?range|range_?electric|battery_?range|autonomia.*elettric|elektrisch.*reichweite|reichweite.*elektr",
        avoid=r"combustion|total",
        keys=("electric_range",),
    ),
    "range_fuel": Role(
        ("sensor",),
        classes=("distance",),
        words=r"combustion_?range|(fuel|gas|petrol)_?range|range_?(fuel|gas|petrol)|autonomia.*(combustione|benzina|termic)|verbrenner.*reichweite|reichweite.*(verbrenn|kraftstoff)",
        keys=("combustion_range", "fuel_range", "gas_range"),
    ),
    "range_total": Role(
        ("sensor",),
        classes=("distance",),
        words=r"(^|_)range(_|$)|total_?range|autonomia|reichweite",
        avoid=r"electric|combustion|elettric|combustione|elektr|verbrenn|fuel|gas|adblue|odometer|mileage|milage",
        keys=("range",),
    ),
    "fuel_level": Role(
        ("sensor",),
        units=("%",),
        words=r"fuel|carburante|kraftstoff|tankstand|gas_?level",
        avoid=r"adblue|range",
        keys=("fuel_level",),
    ),
    "fuel_average": Role(
        ("sensor",),
        words=r"average_?fuel_?consumption|consumo_medio.*(carburante|benzina)|durchschnitt.*kraftstoffverbrauch",
        avoid=r"last_?trip|latest|electric|elettric|elektr",
        keys=("overall_average_fuel_consumption",),
    ),
    "trip_fuel_average": Role(
        ("sensor",),
        words=r"(last|latest)_?trip.*average_?fuel|(last|latest)_?trip.*fuel_?consumption",
        keys=("last_trip_average_fuel_consumption",),
    ),
    "electric_average": Role(
        ("sensor",),
        words=r"average_?electric.*consumption|consumo_medio.*(elettric|corrente)|durchschnitt.*stromverbrauch",
        avoid=r"last_?trip|latest",
        keys=("overall_average_electric_consumption",),
    ),
    "trip_km": Role(
        ("sensor",),
        words=r"(last|latest)_?trip.*(mileage|distance)",
        keys=("last_trip_mileage",),
    ),
    "trip_time": Role(
        ("sensor",),
        words=r"(last|latest)_?trip.*(travel_?time|duration)",
        keys=("last_trip_travel_time",),
    ),
    "motion": Role(
        ("binary_sensor", "sensor"),
        classes=("moving",),
        words=r"in_?motion|(vehicle|car)_?(is_)?moving|is_?(moving|driving)|in_movimento|in_viaggio|in_bewegung|v_pohybu|(vehicle|car)_?(state|status)$|stato_veicolo|fahrzeug_?status|stav_vozidla",
        avoid=r"window|charg|lock|trip",
        keys=("vehicle_in_motion", "in_motion", "moving"),
        class_is_enough=True,
    ),
    "last_trip": Role(
        ("sensor",),
        classes=("timestamp",),
        words=r"(last|latest)_?trip|trip_?end|ultimo_viaggio|letzte_?fahrt|posledn.{0,3}j[ií]zd",
        avoid=r"consumption|consumo|verbrauch|spot[rř]eb",
        prefer=r"end|fine|ende|konec",
        keys=("last_trip_end", "last_trip"),
    ),
    "outside_temperature": Role(
        ("sensor",),
        classes=("temperature",),
        words=r"outside|outdoor|ambient|exterior|esterna|aussen|außen",
        keys=("outside_temperature",),
    ),
    "climate": Role(
        ("climate",), words=r"air_?condition|climat|aria|klima", avoid=r"aux", need=False
    ),
    "charge_switch": Role(
        ("switch",),
        words=r"charg|ricarica|(^|_)laden(_|$)",
        avoid=r"window|(^|_)care(_|$)|reduced|current|unlock|departure|(^|_)plug(_|$)|timer|schedul|(^|_)mode(_|$)|saver|(^|_)max(_|$)",
        keys=("charging",),
    ),
    "window_heating": Role(
        ("switch",),
        words=r"window_?heat|defrost|finestrini|lunotto|scheibenheiz|fensterheiz",
        keys=("window_heating",),
    ),
    "charge_limit": Role(
        ("number",),
        words=r"charg.*(limit|target)|(limit|target).*charg|limite_di_carica|ladegrenze|target_soc",
        avoid=r"current|(^|_)min(_|$)|minimum",
        keys=("charge_limit", "target_charge"),
    ),
    "lock": Role(("lock",), words=r"door|port|tur|tür|lock", need=False),
    "honk_flash": Role(
        ("button",),
        words=r"honk|clacson|hupe|horn",
        keys=("honk_flash",),
    ),
    "flash": Role(
        ("button",),
        words=r"flash|lampeggi|blink|lights",
        avoid=r"honk|clacson|hupe|horn",
        keys=("flash",),
    ),
    "refresh": Role(
        ("button",),
        words=r"refresh|wake|update_?data|force_?update|aggiorna|aktualisier",
        keys=("wakeup", "wake_up", "refresh"),
    ),
    "plug": Role(
        ("binary_sensor",),
        classes=("plug",),
        words=r"charger_?connected|plug|cable|caricabatterie_collegato|ladekabel",
        avoid=r"lock",
        keys=("charger_connected",),
        class_is_enough=True,
    ),
    "locked": Role(
        ("binary_sensor",),
        classes=("lock",),
        words=r"lock|bloccat|verriegel",
        avoid=r"charg|plug|cable|lade",
        keys=("doors_locked", "vehicle_locked", "locked"),
        # "the vehicle is locked" says more than "the doors are locked"
        prefer=r"(vehicle|car)_?(is_)?locked|(veicolo|auto)_(è_)?bloccat|(fahrzeug|auto)_verriegelt|vozidlo_zam|(^|_)locked_vehicle",
    ),
    "last_update": Role(
        ("sensor",),
        classes=("timestamp",),
        words=r"last_?update|ultimo_aggiornamento|letzte_?aktualisierung|car_?captured|posledn.{0,3}aktualiz",
        avoid=r"trip|service|inspection|charg|software|firmware",
        keys=("last_update", "last_updated", "car_captured"),
    ),
}
ALL_ROLES = (*ROLES, OPENINGS)


def _haystack(entry: er.RegistryEntry, device_slugs: tuple[str, ...] = ()) -> str:
    """The words that describe an entity, without the car's own name and serial numbers.

    Otherwise a car called "Mini" or "Model 3" would hide its own entities.
    """
    object_id = entry.entity_id.split(".", 1)[1]
    unique = re.sub(r"[A-Za-z0-9]{11,17}(?=$|[_\-.])", "", str(entry.unique_id))
    parts = [entry.translation_key, unique, entry.original_name, object_id]
    text = "_".join(str(p) for p in parts if p).lower().replace(" ", "_").replace("-", "_")
    for slug in device_slugs:
        text = text.replace(slug, "")
    return re.sub(r"_{2,}", "_", text).strip("_")


def _score(entry: er.RegistryEntry, role: Role, hay: str) -> int:
    if entry.domain not in role.domains:
        return 0
    if role.avoid and re.search(role.avoid, hay):
        return 0
    if role.units and entry.unit_of_measurement not in role.units:
        return 0
    device_class = entry.device_class or entry.original_device_class
    has_class = bool(device_class) and device_class in role.classes
    named = bool(role.words) and re.search(role.words, hay) is not None
    known = bool(entry.translation_key) and entry.translation_key in role.keys
    if role.need:
        if not (known or named or (role.class_is_enough and has_class)):
            return 0
    elif role.classes and not has_class:
        return 0
    preferred = has_class and bool(role.prefer) and re.search(role.prefer, hay) is not None
    return 1 + 200 * preferred + 100 * known + 10 * named + 5 * has_class


def _entities(hass: HomeAssistant, device_id: str) -> list[er.RegistryEntry]:
    found = er.async_entries_for_device(er.async_get(hass), device_id)
    return sorted((e for e in found if not e.disabled), key=lambda e: e.entity_id)


# "doors", "windows" in the car's languages: one sensor for all of them
_ALL_OF_THEM = r"(^|_)(doors|windows|porte|portiere|finestrini|finestre|türen|tueren|fenster|dveře|dvere|okna)(_|$)"  # noqa: E501
# a word that says which one
_ONE_OF_THEM = (
    r"front|rear|left|right|driver|passenger|(^|_)(fl|fr|rl|rr)(_|$)|anterior|posterior|sinistr|destr"
    r"|guidator|passegger|vorn|hinten|links|rechts|fahrer|předn|predn|zadn|lev[áéýa]|prav"
)


def _without_totals(
    entries: dict[str, er.RegistryEntry], openings: list[str], hays: dict[str, str]
) -> list[str]:
    """Leave out "all doors" / "all windows" where each one has its own sensor."""

    def kind(entity_id: str) -> str:
        entry = entries[entity_id]
        return str(entry.device_class or entry.original_device_class)

    single = {kind(e) for e in openings if re.search(_ONE_OF_THEM, hays[e])}
    return [
        e
        for e in openings
        if kind(e) not in single
        or re.search(_ONE_OF_THEM, hays[e])
        or not re.search(_ALL_OF_THEM, hays[e])
    ]


def discover(hass: HomeAssistant, device_id: str | None) -> dict[str, Any]:
    """What each role of this device is: {role: entity_id}, plus the list of its openings."""
    device = dr.async_get(hass).async_get(device_id) if device_id else None
    if device is None:
        return {}
    names = (device.name_by_user, device.name)
    slugs = tuple(sorted({slugify(n) for n in names if n}, key=len, reverse=True))
    entries = _entities(hass, device.id)
    hays = {e.entity_id: _haystack(e, slugs) for e in entries}
    taken: set[str] = set()
    found: dict[str, Any] = {}
    for name, role in ROLES.items():
        scored = [
            (_score(e, role, hays[e.entity_id]), e.entity_id)
            for e in entries
            if e.entity_id not in taken
        ]
        best = max(scored, key=lambda item: item[0], default=(0, ""))
        if best[0] > 0:
            found[name] = best[1]
            taken.add(best[1])
    openings = [
        e.entity_id
        for e in entries
        if e.domain == "binary_sensor"
        and e.entity_id not in taken
        and (e.device_class or e.original_device_class) in OPENING_CLASSES
        and not re.search(r"charg|(^|_)plug|ladekabel|ladeklappe|caricabatterie", hays[e.entity_id])
    ]
    openings = _without_totals({e.entity_id: e for e in entries}, openings, hays)
    if openings:
        found[OPENINGS] = openings
    return found


def apply_overrides(found: dict[str, Any], overrides: dict[str, Any]) -> dict[str, Any]:
    roles = {**found, **{k: v for k, v in overrides.items() if k in ALL_ROLES}}
    return {k: v for k, v in roles.items() if v}  # "" or []: switched off by hand


def overrides_from(found: dict[str, Any], chosen: dict[str, Any]) -> dict[str, Any]:
    """What the person changed compared with what was found (only this is stored)."""
    changed: dict[str, Any] = {}
    for role in ALL_ROLES:
        empty: Any = [] if role == OPENINGS else ""
        new, old = chosen.get(role) or empty, found.get(role) or empty
        same = sorted(new) == sorted(old) if role == OPENINGS else new == old
        if not same:
            changed[role] = new
    return changed


def device_id(tracker: CarCostTracker) -> str | None:
    value = tracker.opt(CONF_CAR_DEVICE)
    if not value or dr.async_get(tracker.hass).async_get(str(value)) is None:
        return None
    return str(value)


def roles_of(tracker: CarCostTracker) -> dict[str, Any]:
    device = device_id(tracker)
    if device is None:
        return {}
    overrides = tracker.opt(CONF_CAR_OVERRIDES) or {}
    return apply_overrides(discover(tracker.hass, device), overrides)


def has_car(tracker: CarCostTracker) -> bool:
    return bool(roles_of(tracker))


def entity_ids(roles: dict[str, Any]) -> list[str]:
    ids: list[str] = []
    for value in roles.values():
        ids.extend(value if isinstance(value, list) else [value])
    return sorted(set(ids))


# ----------------------------------------------------------------------- state
def _state(hass: HomeAssistant, entity_id: str | None) -> State | None:
    if not entity_id:
        return None
    state = hass.states.get(entity_id)
    if state is None or state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE, ""):
        return None
    return state


def _number(state: State | None) -> float | None:
    if state is None:
        return None
    try:
        return float(state.state)
    except ValueError:
        return None


def _on_off(state: State | None) -> bool | None:
    if state is None or state.state not in ("on", "off"):
        return None
    return state.state == "on"


def _measure(state: State | None) -> dict[str, Any] | None:
    value = _number(state)
    if value is None or state is None:
        return None
    return {"value": round(value, 1), "unit": state.attributes.get("unit_of_measurement", "")}


def charge_category(raw: str | None) -> str | None:
    """charging | ready | unplugged | interrupted (None: not known), for any brand's wording."""
    if raw in (None, "", STATE_UNKNOWN, STATE_UNAVAILABLE):
        return None
    value = str(raw).lower().replace(" ", "_").replace("-", "_")
    if re.search(r"interrupt|error|fault|fail|paused|stopped", value):
        return "interrupted"
    if re.search(
        r"connect_cable|disconnect|unplug|not_connected|not_plugged|^off$|no_cable", value
    ):
        return "unplugged"
    if re.search(
        r"not_charging|ready|conserv|complete|finished|full|connected|idle|plugged|waiting", value
    ):
        return "ready"
    if re.search(r"charging|^on$|^charge$", value):
        return "charging"
    return "ready"


def charge_state(hass: HomeAssistant, roles: dict[str, Any]) -> tuple[str | None, str | None]:
    """The raw state of the charging entity and what it means."""
    state = _state(hass, roles.get("charge_state"))
    if state is None:
        return None, None
    if state.domain == "binary_sensor":  # only "charging or not": the plug sensor says more
        if state.state == "on":
            return state.state, "charging"
        plugged = _on_off(_state(hass, roles.get("plug")))
        return state.state, "unplugged" if plugged is False else "ready"
    return state.state, charge_category(state.state)


def battery_level(hass: HomeAssistant, roles: dict[str, Any]) -> float | None:
    value = _number(_state(hass, roles.get("battery")))
    return value if value is not None and 0 <= value <= 100 else None


def place(hass: HomeAssistant, lat: float, lon: float) -> dict[str, Any]:
    """A position of the car: coordinates, km from home, and whether that counts as home.

    Home is also anything within 150 m: a small home zone says "not_home" in the own driveway.
    """
    meters = distance(hass.config.latitude, hass.config.longitude, lat, lon)
    found: dict[str, Any] = {
        "lat": lat,
        "lon": lon,
        "km_home": None if meters is None else round(meters / 1000, 1),
    }
    if meters is not None and meters <= NEAR_HOME_KM * 1000:
        found["home"] = True
    return found


def position(hass: HomeAssistant, roles: dict[str, Any]) -> dict[str, Any] | None:
    """Where the car is now: coordinates, whether it is at home, km from home."""
    state = _state(hass, roles.get("location"))
    if state is None:
        return None
    lat, lon = state.attributes.get("latitude"), state.attributes.get("longitude")
    result: dict[str, Any] = {"state": state.state, "home": state.state == "home"}
    if isinstance(lat, (int, float)) and isinstance(lon, (int, float)):
        result |= place(hass, lat, lon)
    return result


def _minutes(state: State | None) -> int | None:
    value = _number(state)
    if value is None or state is None:
        return None
    unit = str(state.attributes.get("unit_of_measurement", "min")).lower()
    factor = {"s": 1 / 60, "h": 60.0, "d": 1440.0}.get(unit, 1.0)
    return max(0, round(value * factor))


def _power_kw(state: State | None) -> float | None:
    value = _number(state)
    if value is None or state is None:
        return None
    return round(value / 1000 if state.attributes.get("unit_of_measurement") == "W" else value, 1)


def _short_name(hass: HomeAssistant, entity_id: str, device_name: str) -> str:
    state = hass.states.get(entity_id)
    name = str(state.attributes.get("friendly_name", entity_id)) if state else entity_id
    if device_name and name.lower().startswith(device_name.lower()):
        name = name[len(device_name) :].strip(" -:") or name
    return name


def _preferred_mode(state: State) -> str | None:
    modes = [str(m) for m in state.attributes.get("hvac_modes") or []]
    for mode in ("heat_cool", "auto", "cool", "heat", "fan_only"):
        if mode in modes:
            return mode
    return next((m for m in modes if m != "off"), None)


# what an open thing is, for the words said about it
_KINDS = (
    ("trunk", r"trunk|(^|_)boot|tailgate|bagagliaio|kofferraum|heckklappe|kufr"),
    ("bonnet", r"bonnet|(^|_)hood|cofano|motorhaube|kapot"),
    ("sunroof", r"sun_?roof|tettuccio|schiebedach|panoramadach|střeš|stres"),
    ("window", r"window|finestr|fenster|ok[ée]?n"),
    ("door", r"door|porta|portier|porte|tür|tuer|dveř|dver"),
)


def _opening(hass: HomeAssistant, entity_id: str, device_name: str) -> dict[str, str]:
    name = _short_name(hass, entity_id, device_name)
    entry = er.async_get(hass).async_get(entity_id)
    state = hass.states.get(entity_id)
    hay = f"{_haystack(entry) if entry else entity_id} {name}".lower()
    kind = next((k for k, pattern in _KINDS if re.search(pattern, hay)), "")
    if not kind and state is not None:
        kind = str(state.attributes.get("device_class") or "")
        kind = kind if kind in ("door", "window") else ""
    return {"name": name, "kind": kind or "other"}


def _data_at(hass: HomeAssistant, roles: dict[str, Any]) -> str | None:
    """When the car last told anything: its own time stamp, else the newest change of what the
    security card shows."""
    state = _state(hass, roles.get("last_update"))
    if state is not None and (stamp := dt_util.parse_datetime(state.state)) is not None:
        return dt_util.as_utc(stamp).isoformat()
    ids = [roles.get("lock"), roles.get("locked"), *roles.get(OPENINGS, [])]
    stamps = [s.last_updated for e in ids if e and (s := _state(hass, e))]
    return max(stamps).isoformat() if stamps else None


def _refresh_at(tracker: CarCostTracker) -> str | None:
    """From when the car may be woken again (None: now)."""
    last = dt_util.parse_datetime(str(tracker.data.get("refreshed_at") or ""))
    if last is None or dt_util.utcnow() >= last + REFRESH_EVERY:
        return None
    return (last + REFRESH_EVERY).isoformat()


def commands_of(roles: dict[str, Any]) -> list[str]:
    """The commands this car offers."""
    return [name for name, (role, _s) in COMMANDS.items() if role in roles]


def link_state(
    hass: HomeAssistant, device: dr.DeviceEntry | None, roles: dict[str, Any]
) -> dict[str, Any] | None:
    """0.5.1: why the car's data is missing, when the car's own integration (MySkoda, …) is
    not connected: {"integration": "MySkoda", "maker": "Škoda", "reason": "auth" | "down"}.
    None when it works (or there is no car)."""
    if device is None:
        return None
    entries = [
        e
        for i in device.config_entries
        if (e := hass.config_entries.async_get_entry(i)) is not None
    ]
    if not entries:
        return None
    entry = entries[0]
    try:
        name = async_get_loaded_integration(hass, entry.domain).name
    except IntegrationNotLoaded:
        name = entry.domain.replace("_", " ").title()
    maker = device.manufacturer or ""
    # a flow, not the generator itself: Home Assistant asks to sign in again
    reauth = any(True for e in entries for _ in e.async_get_active_flows(hass, {SOURCE_REAUTH}))
    if reauth or (entry.state is ConfigEntryState.SETUP_ERROR and "auth" in str(entry.reason)):
        return {"integration": name, "maker": maker, "reason": "auth"}
    if entry.state in (ConfigEntryState.SETUP_ERROR, ConfigEntryState.SETUP_RETRY):
        return {"integration": name, "maker": maker, "reason": "down"}
    wanted = entity_ids(roles)
    states = [hass.states.get(e) for e in wanted]
    if wanted and all(s is None or s.state == STATE_UNAVAILABLE for s in states):
        return {"integration": name, "maker": maker, "reason": "down"}
    return None


def vehicle_state(tracker: CarCostTracker) -> dict[str, Any]:
    """Everything the "Car" tab shows. No entity ids and nothing but this car."""
    from . import parking  # noqa: PLC0415

    hass = tracker.hass
    roles = roles_of(tracker)
    device = device_id(tracker)
    entry = dr.async_get(hass).async_get(device) if device else None
    device_name = (entry.name_by_user or entry.name or "") if entry else ""
    stamps = [s.last_updated for e in entity_ids(roles) if (s := hass.states.get(e))]

    raw, category = charge_state(hass, roles)
    plugged = _on_off(_state(hass, roles.get("plug")))
    remaining = _minutes(_state(hass, roles.get("charge_time")))
    charging = category == "charging"
    end = None
    if charging and remaining:
        end = (dt_util.utcnow() + timedelta(minutes=remaining)).isoformat()
    limit_state = _state(hass, roles.get("charge_limit"))
    limit = None
    if limit_state is not None and _number(limit_state) is not None:
        limit = {
            "value": _number(limit_state),
            "min": limit_state.attributes.get("min", 0),
            "max": limit_state.attributes.get("max", 100),
            "step": limit_state.attributes.get("step", 1),
        }

    climate = None
    climate_state = _state(hass, roles.get("climate"))
    if climate_state is not None:
        climate = {
            "on": climate_state.state != "off",
            "mode": climate_state.state,
            "target": climate_state.attributes.get("temperature"),
            "current": climate_state.attributes.get("current_temperature"),
        }

    lock_state = _state(hass, roles.get("lock"))
    locked: bool | None = None
    code_format = None
    if lock_state is not None:
        locked = lock_state.state == "locked"
        code_format = lock_state.attributes.get("code_format")
    elif (is_open := _on_off(_state(hass, roles.get("locked")))) is not None:
        locked = not is_open  # device class "lock": on means unlocked
    open_items = [
        _opening(hass, e, device_name) for e in roles.get(OPENINGS, []) if _on_off(_state(hass, e))
    ]

    return {
        "config_entry_id": tracker.entry.entry_id,
        "name": tracker.entry.title,
        "device": device_name,
        "updated": max(stamps).isoformat() if stamps else None,
        "has_image": bool(tracker.data.get("car_photo") or roles.get("image")),
        "image_version": _image_version(tracker, roles),
        "has_photo": bool(tracker.data.get("car_photo")),
        "battery": {
            "level": battery_level(hass, roles),
            "limit": limit,
            "state": category,
            "raw": raw,
            "plugged": plugged,
            "power_kw": _power_kw(_state(hass, roles.get("charge_power"))),
            "remaining_min": remaining if charging else None,
            "end": end,
            "switch": _on_off(_state(hass, roles.get("charge_switch"))),
        },
        "range": {
            "electric": _measure(_state(hass, roles.get("range_electric"))),
            "fuel": _measure(_state(hass, roles.get("range_fuel"))),
            "total": _measure(_state(hass, roles.get("range_total"))),
            "fuel_level": _number(_state(hass, roles.get("fuel_level"))),
        },
        "climate": climate,
        "outside_temperature": _measure(_state(hass, roles.get("outside_temperature"))),
        "window_heating": _on_off(_state(hass, roles.get("window_heating"))),
        "security": {
            "locked": locked,
            "lock_state": lock_state.state if lock_state else None,
            "needs_code": bool(code_format),
            "openings": sum(_state(hass, e) is not None for e in roles.get(OPENINGS, [])),
            "open": [o["name"] for o in open_items],
            "open_items": open_items,
            "data_at": _data_at(hass, roles),
            "refresh_at": _refresh_at(tracker),
        },
        "location": parking.car_location(tracker, roles),
        "commands": commands_of(roles),
        "link": link_state(hass, entry, roles),  # 0.5.1: the car's integration not connected
    }


def _image_version(tracker: CarCostTracker, roles: dict[str, Any]) -> str:
    if photo := tracker.data.get("car_photo"):
        return str(photo).rsplit("/", 1)[-1]
    state = tracker.hass.states.get(roles["image"]) if roles.get("image") else None
    return state.state if state else ""


# -------------------------------------------------------------------- commands
# command -> (role it needs, what to call)
COMMANDS: dict[str, tuple[str, str]] = {
    "charge_start": ("charge_switch", "on"),
    "charge_stop": ("charge_switch", "off"),
    "charge_limit": ("charge_limit", "value"),
    "climate_on": ("climate", "climate_on"),
    "climate_off": ("climate", "climate_off"),
    "window_heating_on": ("window_heating", "on"),
    "window_heating_off": ("window_heating", "off"),
    "lock": ("lock", "lock"),
    "unlock": ("lock", "unlock"),
    "honk_flash": ("honk_flash", "press"),
    "flash": ("flash", "press"),
    "refresh": ("refresh", "press"),
}


class CommandError(Exception):
    """A command that was refused or failed. ``code`` is safe to tell a phone."""

    def __init__(self, code: str, detail: str = "", status: int = 422) -> None:
        super().__init__(detail or code)
        self.code = code
        self.detail = detail
        self.status = status


def _call_for(
    hass: HomeAssistant, entity_id: str, command: str, value: Any, code: str | None
) -> tuple[str, str, dict[str, Any]]:
    domain = entity_id.split(".", 1)[0]
    _role, action = COMMANDS[command]
    data: dict[str, Any] = {"entity_id": entity_id}
    if action in ("on", "off"):
        return domain, f"turn_{action}", data
    if action == "press":
        return domain, "press", data
    if action == "value":
        state = _state(hass, entity_id)
        if state is None or isinstance(value, bool) or not isinstance(value, (int, float)):
            raise CommandError("invalid")
        low, high = state.attributes.get("min", 0), state.attributes.get("max", 100)
        if not low <= value <= high:
            raise CommandError("invalid")
        return domain, "set_value", {**data, "value": value}
    if action in ("lock", "unlock"):
        if code:
            data["code"] = code
        return "lock", action, data
    state = _state(hass, entity_id)
    mode = "off" if action == "climate_off" else (_preferred_mode(state) if state else None)
    if state is not None and mode in (state.attributes.get("hvac_modes") or []):
        return "climate", "set_hvac_mode", {**data, "hvac_mode": mode}
    return "climate", "turn_off" if action == "climate_off" else "turn_on", data


async def async_command(
    tracker: CarCostTracker,
    command: str,
    *,
    who: str,
    value: Any = None,
    code: str | None = None,
    context: Context | None = None,
) -> dict[str, Any]:
    """Run one command of the list. The lock's code is passed on and never kept or logged."""
    hass = tracker.hass
    if command not in COMMANDS:
        raise CommandError("unknown_command", status=404)
    entity_id = roles_of(tracker).get(COMMANDS[command][0])
    if not entity_id:
        raise CommandError("not_available", status=404)
    if _state(hass, entity_id) is None and COMMANDS[command][1] != "press":
        raise CommandError("car_unavailable")
    if command == "refresh":
        if _refresh_at(tracker):
            raise CommandError("too_soon", status=429)
        tracker.data["refreshed_at"] = dt_util.utcnow().isoformat()  # also while it is running
        tracker.save()
    domain, service, data = _call_for(hass, str(entity_id), command, value, code)
    detail = f"{value:g} %" if command == "charge_limit" else ""

    async def run() -> None:
        await hass.services.async_call(domain, service, data, blocking=True, context=context)

    task = hass.async_create_task(run(), f"car_costs {command}")
    done, _pending = await asyncio.wait({task}, timeout=COMMAND_WAIT)
    if not done:  # still working: the tab waits for the entity to change
        tracker.record_activity(who, command, "sent", detail)
        task.add_done_callback(lambda t: _late(tracker, who, command, t, code))
        return {"status": "sent"}
    try:
        task.result()
    except Unauthorized as err:
        _not_woken(tracker, command)
        tracker.record_activity(who, command, "failed", detail)
        raise CommandError("forbidden", status=403) from err
    except (HomeAssistantError, ServiceValidationError, ValueError, TimeoutError) as err:
        _not_woken(tracker, command)
        tracker.record_activity(who, command, "failed", detail)
        message = _without(str(err), code)
        _LOGGER.warning("Command %s failed: %s", command, message)
        wrong_code = command in ("lock", "unlock") and "code" in message.lower()
        raise CommandError("wrong_code" if wrong_code else "command_failed", message) from err
    except Exception as err:  # noqa: BLE001 - another integration's failure, of any kind
        _not_woken(tracker, command)
        tracker.record_activity(who, command, "failed", detail)
        _LOGGER.warning("Command %s failed: %s", command, type(err).__name__)
        raise CommandError("command_failed", _without(str(err), code)) from err
    tracker.record_activity(who, command, "ok", detail)
    return {"status": "ok"}


def _not_woken(tracker: CarCostTracker, command: str) -> None:
    """A wake-up that failed does not count: it may be tried again."""
    if command == "refresh" and tracker.data.pop("refreshed_at", None):
        tracker.save()


def _without(message: str, code: str | None) -> str:
    """An error message never repeats the lock's code."""
    return message.replace(code, "••••") if code else message


def _late(
    tracker: CarCostTracker, who: str, command: str, task: asyncio.Task[None], code: str | None
) -> None:
    if task.cancelled() or task.exception() is None:
        return
    _LOGGER.warning("Command %s failed: %s", command, _without(str(task.exception()), code))
    tracker.record_activity(who, command, "failed", "")
