"""Car Costs: track what a car really costs and compare it with your old one."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import homeassistant.helpers.config_validation as cv
import voluptuous as vol
from aiohttp import BodyPartReader, web
from homeassistant.components import frontend, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.websocket_api.connection import ActiveConnection
from homeassistant.components.websocket_api.decorators import (
    async_response,
    require_admin,
    websocket_command,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_CORE_CONFIG_UPDATE, Platform
from homeassistant.core import (
    Event,
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.http import HomeAssistantView
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.helpers.storage import Store
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import dt as dt_util
from homeassistant.util.location import distance

from . import (
    cards,
    charge_qr,
    geocode,
    homeplaces,
    keys,
    kmmeter,
    names,
    ownership,
    parking,
    payment,
    points,
    refuel_alert,
    sources,
    vehicle,
)
from .const import (
    ATTR_AUTO_ADD,
    ATTR_CARD,
    ATTR_CARD_NETWORK,
    ATTR_CONFIG_ENTRY_ID,
    ATTR_CURRENT,
    ATTR_DATE,
    ATTR_DURATION,
    ATTR_ENTRY_ID,
    ATTR_GRACE,
    ATTR_ICON,
    ATTR_IMAGE,
    ATTR_KWH,
    ATTR_LATITUDE,
    ATTR_LEVEL_AFTER,
    ATTR_LITERS,
    ATTR_LOCATION,
    ATTR_LONGITUDE,
    ATTR_NOTE,
    ATTR_ODOMETER,
    ATTR_PENALTY_PER_MIN,
    ATTR_PHONE_LATITUDE,
    ATTR_PHONE_LONGITUDE,
    ATTR_REF_PRICE,
    ATTR_REPLACE,
    ATTR_SEPARATE,
    ATTR_STATION,
    ATTR_TOTAL_COST,
    CARD_FIELDS,
    CARD_FILENAME,
    CHARGE_ICONS,
    CONF_AI_TASK_BACKUP,
    CONF_AI_TASK_ENTITY,
    CONF_EV_CONSUMPTION,
    CONF_NEW_DEPRECIATION,
    CONF_PAY_AMOUNT,
    CONF_PAY_BALLOON,
    CONF_PAY_BALLOON_OLD,
    CONF_PAY_COUNT,
    CONF_PAY_DOWN,
    CONF_PAY_DOWN_OLD,
    CONF_PAY_FIRST,
    CONF_REF_REPAIRS,
    DOMAIN,
    EVENT_RECEIPT_SCANNED,
    FRONTEND_URL,
    KIND_CHARGE,
    KIND_REFUEL,
    LOCATION_HOME,
    LOCATION_PUBLIC,
    NEAR_HOME_KM,
    SERVICE_ADD_CHARGE,
    SERVICE_ADD_REFUEL,
    SERVICE_DELETE_CARD,
    SERVICE_DELETE_ENTRY,
    SERVICE_DELETE_HOME_PLACE,
    SERVICE_MARK_HOME_CHARGES,
    SERVICE_REMOVE_CHARGE_QR,
    SERVICE_REPORT_QR_READ,
    SERVICE_SAVE_CHARGE_QR,
    SERVICE_SCAN_RECEIPT,
    SERVICE_SET_CARD,
    SERVICE_SET_CHARGE_POINT,
    SERVICE_SET_CHARGE_QR_OPTIONS,
    SERVICE_SET_HOME_PLACE,
    SERVICE_SET_PAYMENT,
    SERVICE_SET_POINT_PLUG,
    SERVICE_SET_STATION_PENALTY,
    SERVICE_SETTLE_DOUBLE,
    SERVICE_UPDATE_ENTRY,
    SOURCE_RECEIPT,
    STORAGE_VERSION,
    VERSION,
)
from .devices import HUB_KEY, hub_of
from .lang import language, text
from .network import app_link
from .panel import async_sync_panel
from .receipt import (
    PDF,
    AiError,
    async_delete_file,
    async_discard_pending,
    async_keep_pending,
    async_read_image,
    async_read_receipt,
    async_save_image,
    pending_receipt,
    pending_receipts,
)
from .tracker import CarCostTracker, parse_day

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
MAX_UPLOAD = 15 * 1024 * 1024

type CarCostsConfigEntry = ConfigEntry[CarCostTracker]

_BASE: dict[Any, Any] = {vol.Optional(ATTR_CONFIG_ENTRY_ID): cv.string}
# what a receipt says about a charge; "receipt_read": "pdf", read from a PDF that was not kept
SESSION = ("time_start", "time_end", "evse_id", "receipt_no", "receipt_read")
_CLOCK = vol.Match(r"^([01]\d|2[0-3]):[0-5]\d$")
_SESSION: dict[Any, Any] = {
    vol.Optional("time_start"): _CLOCK,
    vol.Optional("time_end"): _CLOCK,
    vol.Optional("evse_id"): vol.All(cv.string, vol.Length(max=48)),
    vol.Optional("receipt_no"): vol.Any(None, vol.All(cv.string, vol.Length(max=32))),
    vol.Optional("receipt_read"): vol.Any(None, vol.In(["pdf", "photo"])),
}
SETTLE_SCHEMA = vol.Schema(
    {
        **_BASE,
        vol.Required(ATTR_ENTRY_ID): cv.string,
        vol.Required("other_id"): cv.string,
        vol.Required("merge"): cv.boolean,
    }
)
_COMMON: dict[Any, Any] = {
    vol.Optional(ATTR_ODOMETER): vol.Coerce(float),
    vol.Optional(ATTR_DATE): cv.string,
    vol.Optional(ATTR_STATION): cv.string,
    vol.Optional(ATTR_NOTE): cv.string,
    vol.Optional(ATTR_IMAGE): cv.string,
    vol.Inclusive(ATTR_LATITUDE, "place"): cv.latitude,
    vol.Inclusive(ATTR_LONGITUDE, "place"): cv.longitude,
    vol.Inclusive(ATTR_PHONE_LATITUDE, "phone"): cv.latitude,
    vol.Inclusive(ATTR_PHONE_LONGITUDE, "phone"): cv.longitude,
}
_LEVEL = vol.All(vol.Coerce(float), vol.Range(min=0, max=100))
_ZERO_UP = vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=100_000)))
_ON_A_CARD: dict[Any, Any] = {
    vol.Optional(ATTR_CARD): vol.Any(None, cv.string),
    vol.Optional(ATTR_CARD_NETWORK): vol.Any(None, vol.In(cards.NETWORKS)),
    vol.Optional(ATTR_CURRENT): vol.Any(None, vol.In(cards.CURRENTS)),
    vol.Optional(ATTR_DURATION): _ZERO_UP,
    vol.Optional(ATTR_PENALTY_PER_MIN): _ZERO_UP,
    vol.Optional(ATTR_GRACE): _ZERO_UP,
}
CARD_SCHEMA = vol.Schema(
    {
        **_BASE,
        vol.Optional("card_id"): cv.string,
        vol.Optional("name"): cv.string,
        vol.Optional("network"): vol.Any(None, cv.string),
        **{vol.Optional(k): _ZERO_UP for k in cards.NUMBERS},
        vol.Optional("since"): vol.All(cv.date, lambda d: d.isoformat()),
        vol.Optional("default"): cv.boolean,
        vol.Optional("active"): cv.boolean,
    }
)
DELETE_CARD_SCHEMA = vol.Schema({**_BASE, vol.Required("card_id"): cv.string})
STATION_PENALTY_SCHEMA = vol.Schema(
    {
        **_BASE,
        vol.Required("station"): cv.string,
        vol.Optional("penalty_per_min"): _ZERO_UP,
        vol.Optional("grace_min"): _ZERO_UP,
    }
)
_TEXT = vol.All(cv.string, vol.Length(max=200))
SAVE_QR_SCHEMA = vol.Schema(
    {
        **_BASE,
        vol.Required("url"): vol.All(cv.string, vol.Length(max=charge_qr.MAX_URL)),
        vol.Required("station_id"): _TEXT,
        vol.Optional("station_name"): vol.Any(None, _TEXT),
        vol.Optional("operator"): vol.Any(None, _TEXT),
        vol.Optional("address"): vol.Any(None, _TEXT),
        vol.Optional("latitude"): vol.Any(None, cv.latitude),
        vol.Optional("longitude"): vol.Any(None, cv.longitude),
        vol.Optional("evse"): vol.All(
            cv.ensure_list, [vol.All(cv.string, vol.Length(max=48))], vol.Length(max=40)
        ),
        vol.Optional("confirm", default=False): cv.boolean,
    }
)
_COUNT = vol.All(vol.Coerce(int), vol.Range(min=0, max=10_000_000))
QR_READ_SCHEMA = vol.Schema(
    {
        **_BASE,
        vol.Required("result"): vol.In(charge_qr.READ_RESULTS),
        vol.Optional("source", default="photo"): vol.In(("photo", "camera")),
        vol.Optional("type"): vol.All(cv.string, vol.Length(max=40)),
        vol.Optional("size_kb"): _COUNT,
        vol.Optional("width"): _COUNT,
        vol.Optional("height"): _COUNT,
        vol.Optional("tries"): _COUNT,
        vol.Optional("ms"): _COUNT,
        vol.Optional("time_up"): cv.boolean,
        vol.Optional("error"): vol.All(cv.string, vol.Length(max=200)),
    }
)
REMOVE_QR_SCHEMA = vol.Schema({**_BASE, vol.Required("qr_id"): _TEXT})
QR_OPTIONS_SCHEMA = vol.Schema(
    {
        **_BASE,
        vol.Optional("propose_scan"): cv.boolean,
        vol.Optional("notify_arrival"): cv.boolean,
        vol.Optional("radius_m"): vol.All(
            vol.Coerce(float), vol.Range(min=charge_qr.MIN_RADIUS, max=charge_qr.MAX_RADIUS)
        ),
        vol.Optional("operator_data"): cv.boolean,
    }
)
CHARGE_POINT_SCHEMA = vol.Schema(
    {
        **_BASE,
        vol.Required("evse"): vol.All(cv.string, vol.Length(max=48)),
        vol.Optional("station_id"): vol.Any(None, _TEXT),
        vol.Optional("latitude"): vol.Any(None, cv.latitude),
        vol.Optional("longitude"): vol.Any(None, cv.longitude),
    }
)
POINT_PLUG_SCHEMA = vol.Schema(
    {
        **_BASE,
        vol.Required("evse"): vol.All(cv.string, vol.Length(max=48)),
        vol.Required("plug"): vol.In(points.PLUG_CHOICES),
        vol.Optional("seen"): vol.Any(None, vol.All(cv.string, vol.Length(max=40))),
    }
)
REFUEL_SCHEMA = vol.Schema(
    {
        **_BASE,
        **_COMMON,
        vol.Required(ATTR_LITERS): vol.All(vol.Coerce(float), vol.Range(min=0.1)),
        vol.Required(ATTR_TOTAL_COST): vol.All(vol.Coerce(float), vol.Range(min=0)),
        vol.Optional(ATTR_LEVEL_AFTER): _LEVEL,
        vol.Optional(ATTR_REPLACE): cv.string,
    }
)
CHARGE_SCHEMA = vol.Schema(
    {
        **_BASE,
        **_COMMON,
        vol.Optional(ATTR_ICON): vol.In(CHARGE_ICONS),
        vol.Required(ATTR_KWH): vol.All(vol.Coerce(float), vol.Range(min=0.01)),
        vol.Optional(ATTR_TOTAL_COST): vol.All(vol.Coerce(float), vol.Range(min=0)),
        vol.Optional(ATTR_LOCATION, default=LOCATION_PUBLIC): vol.In(
            [LOCATION_HOME, LOCATION_PUBLIC]
        ),
        **_ON_A_CARD,
        **_SESSION,
        vol.Optional(ATTR_REPLACE): cv.string,
        vol.Optional(ATTR_SEPARATE): cv.boolean,
    }
)
HOME_PLACE_SCHEMA = vol.Schema(
    {
        **_BASE,
        vol.Optional("place_id"): cv.string,
        vol.Required("name"): vol.All(cv.string, vol.Length(min=1, max=40)),
        vol.Required("price"): vol.All(vol.Coerce(float), vol.Range(min=0, max=1000)),
        # where it is: where the car is now, a zone of Home Assistant, or coordinates
        vol.Optional("from_car"): cv.boolean,
        vol.Optional("from_entry"): cv.string,  # where a charge of the register was made
        vol.Optional("zone"): cv.entity_domain("zone"),
        vol.Inclusive("latitude", "place"): cv.latitude,
        vol.Inclusive("longitude", "place"): cv.longitude,
    }
)
DELETE_HOME_PLACE_SCHEMA = vol.Schema({**_BASE, vol.Required("place_id"): cv.string})
MARK_HOME_SCHEMA = DELETE_HOME_PLACE_SCHEMA
DELETE_SCHEMA = vol.Schema({**_BASE, vol.Required(ATTR_ENTRY_ID): cv.string})
_NULLABLE_TEXT = vol.Any(None, cv.string)
UPDATE_SCHEMA = vol.Schema(
    {
        **_BASE,
        vol.Required(ATTR_ENTRY_ID): cv.string,
        vol.Optional(ATTR_LITERS): vol.All(vol.Coerce(float), vol.Range(min=0.1)),
        vol.Optional(ATTR_KWH): vol.All(vol.Coerce(float), vol.Range(min=0.01)),
        vol.Optional(ATTR_TOTAL_COST): vol.All(vol.Coerce(float), vol.Range(min=0)),
        vol.Optional(ATTR_LOCATION): vol.In([LOCATION_HOME, LOCATION_PUBLIC]),
        vol.Optional(ATTR_ODOMETER): vol.Any(None, vol.Coerce(float)),
        vol.Optional(ATTR_DATE): cv.string,
        vol.Optional(ATTR_STATION): _NULLABLE_TEXT,
        vol.Optional(ATTR_NOTE): _NULLABLE_TEXT,
        vol.Optional(ATTR_IMAGE): _NULLABLE_TEXT,
        # both empty: the place was wrong, forget it
        vol.Inclusive(ATTR_LATITUDE, "place"): vol.Any(None, cv.latitude),
        vol.Inclusive(ATTR_LONGITUDE, "place"): vol.Any(None, cv.longitude),
        vol.Optional(ATTR_LEVEL_AFTER): vol.Any(None, _LEVEL),
        vol.Optional(ATTR_ICON): vol.Any(None, vol.In(CHARGE_ICONS)),
        # the other car's fuel that day, by hand: it is never written over
        vol.Optional(ATTR_REF_PRICE): vol.All(vol.Coerce(float), vol.Range(min=0.01, max=1000)),
        **_ON_A_CARD,
        **_SESSION,
    }
)
_MONEY = vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=5_000_000)))
PAYMENT_SCHEMA = vol.Schema(
    {
        **_BASE,
        vol.Optional(CONF_PAY_DOWN): _MONEY,
        vol.Optional(CONF_PAY_DOWN_OLD): _MONEY,
        vol.Optional(CONF_PAY_COUNT): vol.Any(
            None, vol.All(vol.Coerce(int), vol.Range(min=0, max=240))
        ),
        vol.Optional(CONF_PAY_AMOUNT): _MONEY,
        vol.Optional(CONF_PAY_FIRST): vol.Any(None, vol.All(cv.date, lambda d: d.isoformat())),
        vol.Optional(CONF_PAY_BALLOON): _MONEY,
        vol.Optional(CONF_PAY_BALLOON_OLD): _MONEY,
    }
)
SCAN_SCHEMA = vol.Schema(
    {
        **_BASE,
        vol.Required(ATTR_IMAGE): vol.Any(
            cv.string,
            vol.Schema(
                {vol.Required("media_content_id"): cv.string},
                extra=vol.ALLOW_EXTRA,
            ),
        ),
        vol.Optional(ATTR_AUTO_ADD, default=True): cv.boolean,
    }
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register services, the upload endpoint and the card."""
    from . import app_files, autocharge, car_api  # noqa: PLC0415
    from .devices import COMMANDS, async_setup_devices  # noqa: PLC0415
    from .phone_api import register_views  # noqa: PLC0415

    _register_services(hass)
    await async_setup_devices(hass)
    register_views(hass)
    car_api.register(hass)
    autocharge.listen_for_answers(hass)
    websocket_api.async_register_command(hass, ws_reset_home)
    websocket_api.async_register_command(hass, ws_rebuild_meter)
    websocket_api.async_register_command(hass, ws_refresh_points)
    websocket_api.async_register_command(hass, ws_refuel_alert)
    for key_command in (ws_keys, ws_key_test, ws_key_save):
        websocket_api.async_register_command(hass, key_command)
    for command in COMMANDS:
        websocket_api.async_register_command(hass, command)
    websocket_api.async_register_command(hass, ws_entries)
    hass.http.register_view(ReceiptUploadView())
    hass.http.register_view(SummaryView())
    hass.http.register_view(HistoryView())
    hass.http.register_view(CarsView())
    hass.http.register_view(ImageView())
    hass.http.register_view(AppRedirectView())
    await app_files.async_register(hass)  # before the static files: it wins for the app's files
    await hass.http.async_register_static_paths(
        [StaticPathConfig(FRONTEND_URL, str(Path(__file__).parent / "frontend"), False)]
    )
    frontend.add_extra_js_url(hass, f"{FRONTEND_URL}/{CARD_FILENAME}?v={VERSION}")

    async def _core_changed(_event: Event) -> None:
        await async_sync_panel(hass)  # Home Assistant's language may have changed

    hass.bus.async_listen(EVENT_CORE_CONFIG_UPDATE, _core_changed)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: CarCostsConfigEntry) -> bool:
    tracker = CarCostTracker(hass, entry)
    await tracker.async_load()
    if charge_qr.migrate(tracker.data):  # the QR codes saved before 0.5.0rc1: their codes
        tracker.save()
    entry.runtime_data = tracker
    _fixed_costs_notice(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    from .autocharge import ChargeWatcher  # noqa: PLC0415
    from .parking import ParkingWatcher  # noqa: PLC0415
    from .plugged import PluggedWatcher  # noqa: PLC0415

    watcher = ChargeWatcher(tracker)
    watcher.async_start()
    entry.async_on_unload(watcher.async_stop)
    plugged = PluggedWatcher(tracker)
    plugged.async_start()
    entry.async_on_unload(plugged.async_stop)
    parked = ParkingWatcher(tracker)
    parked.async_start()
    entry.async_on_unload(parked.async_stop)
    arriving = charge_qr.ArrivalWatcher(tracker)
    arriving.async_start()
    entry.async_on_unload(arriving.async_stop)
    refuel = refuel_alert.RefuelWatcher(tracker)  # 0.5.0rc9: off unless turned on
    refuel.async_start()
    entry.async_on_unload(refuel.async_stop)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    await async_sync_panel(hass)
    if HUB_KEY in hass.data:
        await hub_of(hass).async_adopt()  # phones of a car that was created again
    geocode.locate_later(tracker)  # stations entered without a position
    charge_qr.fix_later(tracker)  # 0.5.0rc5: the QR codes saved before, their plug and price
    tracker.read_history_later()
    return True


def _fixed_costs_notice(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """0.5.1 b4: a car installed with the short first steps has no yearly costs yet: a notice
    in Settings → Repairs until they are entered (📅 Fixed costs in the options' menu)."""
    from homeassistant.helpers import issue_registry as ir  # noqa: PLC0415

    from .config_flow import fixed_missing  # noqa: PLC0415

    issue = f"fixed_costs_{entry.entry_id}"
    if fixed_missing({**entry.data, **entry.options}):
        ir.async_create_issue(
            hass,
            DOMAIN,
            issue,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="fixed_costs_missing",
            translation_placeholders={"name": entry.title},
        )
    else:
        ir.async_delete_issue(hass, DOMAIN, issue)


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """The car was deleted: remove its storage file too."""
    await Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}").async_remove()
    from homeassistant.helpers import issue_registry as ir  # noqa: PLC0415

    ir.async_delete_issue(hass, DOMAIN, f"fixed_costs_{entry.entry_id}")
    if HUB_KEY in hass.data:
        await hub_of(hass).async_car_removed(entry.entry_id, entry.title)


async def _async_options_updated(hass: HomeAssistant, entry: CarCostsConfigEntry) -> None:
    # Tracked entities may have changed: reload, then recompute the reference.
    name = entry.options.get("name")
    if name and name != entry.title:
        hass.config_entries.async_update_entry(entry, title=name)
    await hass.config_entries.async_reload(entry.entry_id)
    if (new := hass.config_entries.async_get_entry(entry.entry_id)) and hasattr(
        new, "runtime_data"
    ):
        new.runtime_data.async_options_changed()


async def async_unload_entry(hass: HomeAssistant, entry: CarCostsConfigEntry) -> bool:
    await entry.runtime_data.async_unload()
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        await async_sync_panel(hass, leaving=entry)
    return ok


# --------------------------------------------------------------------- helpers
def _parked_at(tracker: CarCostTracker) -> tuple[float, float]:
    """Where the car is now; an old position (it has moved since) is not used."""
    kept = parking.record(tracker)
    if kept is None:
        raise ValueError("place_no_position")
    if parking.outdated(kept):
        raise ValueError("place_old_position")
    return kept["lat"], kept["lon"]


def _place_of(hass: HomeAssistant, tracker: CarCostTracker, data: Any) -> dict[str, Any]:
    """Where an entry happened: as given, else where the car (or the phone) is now."""
    if ATTR_LATITUDE in data:
        return {"latitude": data[ATTR_LATITUDE], "longitude": data[ATTR_LONGITUDE]}
    phone = None
    if ATTR_PHONE_LATITUDE in data:
        phone = (data[ATTR_PHONE_LATITUDE], data[ATTR_PHONE_LONGITUDE])
    return _place_now(hass, tracker, parse_day(data.get(ATTR_DATE)), data.get(ATTR_LOCATION), phone)


def _place_now(
    hass: HomeAssistant,
    tracker: CarCostTracker,
    day: str | None,
    location: str | None = None,
    phone: tuple[float, float] | None = None,
) -> dict[str, Any]:
    """Only for an entry of today away from home: the car's position, else the phone's."""
    if location == LOCATION_HOME or (day and day != dt_util.now().date().isoformat()):
        return {}
    where = vehicle.position(hass, vehicle.roles_of(tracker))
    if where and not where["home"] and "lat" in where:
        return {"latitude": where["lat"], "longitude": where["lon"]}
    if phone is None:
        return {}
    meters = distance(hass.config.latitude, hass.config.longitude, *phone)
    if meters is None or meters <= NEAR_HOME_KM * 1000:
        return {}  # entered at home, not at the station
    return {"latitude": phone[0], "longitude": phone[1]}


def _check_card(tracker: CarCostTracker, data: Any) -> None:
    if data.get(ATTR_CARD) and cards.by_id(tracker.data, data[ATTR_CARD]) is None:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="card_not_found")


def get_tracker(hass: HomeAssistant, entry_id: str | None) -> CarCostTracker:
    entries = [
        e
        for e in hass.config_entries.async_loaded_entries(DOMAIN)
        if entry_id in (None, "", e.entry_id)
    ]
    if not entries:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="entry_not_found")
    if len(entries) > 1:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="entry_required")
    tracker: CarCostTracker = entries[0].runtime_data
    return tracker


async def async_scan(
    hass: HomeAssistant,
    tracker: CarCostTracker,
    media_id: str,
    mime: str,
    auto_add: bool,
    waits: tuple[float, ...] | None = None,
) -> dict[str, Any]:
    result = await async_read_receipt(
        hass,
        media_id,
        mime,
        tracker.opt(CONF_AI_TASK_ENTITY) or None,
        tracker.currency,
        backup=tracker.opt(CONF_AI_TASK_BACKUP) or None,
        waits=waits,
    )
    added = None
    if mime == PDF:
        result["image"] = None  # the file itself is not kept: payment data
        if result["kind"] == KIND_CHARGE:
            result["receipt_read"] = "pdf"
    if known := tracker.known_receipt(result):
        # "This receipt is already registered": never a second entry
        result["duplicate"] = {k: known.get(k) for k in ("id", "date", "station", "time_start")}
    # A public charge without an amount is complete enough when its price per kWh is set.
    priced = result["kind"] == KIND_CHARGE and bool(result.get("kwh")) and tracker.away_price > 0
    if auto_add and not result.get("duplicate") and (result["complete"] or priced):
        if result["kind"] == KIND_REFUEL:
            added = tracker.add_refuel(
                result["liters"],
                result["total_cost"],
                day=result["date"],
                station=result["station"],
                note=result["fuel"],
                source=SOURCE_RECEIPT,
                image=result["image"],
                **_place_now(hass, tracker, result["date"]),
            )
        else:
            added = tracker.add_charge(
                result["kwh"],
                result["total_cost"],
                location=LOCATION_PUBLIC,
                day=result["date"],
                station=result["station"],
                source=SOURCE_RECEIPT,
                image=result["image"],
                session={k: str(result[k]) for k in SESSION if result.get(k)},
                **_place_now(hass, tracker, result["date"]),
            )
    if added:
        geocode.locate_later(tracker)
    hass.bus.async_fire(
        EVENT_RECEIPT_SCANNED,
        {"config_entry_id": tracker.entry.entry_id, "result": result, "added": bool(added)},
    )
    return {"result": result, "added": added}


@callback
def _register_services(hass: HomeAssistant) -> None:
    async def add_refuel(call: ServiceCall) -> ServiceResponse:
        d = call.data
        tracker = get_tracker(hass, d.get(ATTR_CONFIG_ENTRY_ID))
        item = tracker.add_refuel(
            d[ATTR_LITERS],
            d[ATTR_TOTAL_COST],
            odometer=d.get(ATTR_ODOMETER),
            day=parse_day(d.get(ATTR_DATE)),
            station=d.get(ATTR_STATION),
            note=d.get(ATTR_NOTE),
            image=d.get(ATTR_IMAGE),
            level_after=d.get(ATTR_LEVEL_AFTER),
            replace=d.get(ATTR_REPLACE),
            **_place_of(hass, tracker, d),
        )
        geocode.locate_later(tracker)
        return {"entry": item}

    async def add_charge(call: ServiceCall) -> ServiceResponse:
        d = call.data
        tracker = get_tracker(hass, d.get(ATTR_CONFIG_ENTRY_ID))
        _check_card(tracker, d)
        if d.get("receipt_no") and tracker.known_receipt(
            {"kind": KIND_CHARGE, "receipt_no": d["receipt_no"]}
        ):
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="receipt_known")
        item = tracker.add_charge(
            d[ATTR_KWH],
            d.get(ATTR_TOTAL_COST),
            location=d[ATTR_LOCATION],
            odometer=d.get(ATTR_ODOMETER),
            day=parse_day(d.get(ATTR_DATE)),
            station=d.get(ATTR_STATION),
            note=d.get(ATTR_NOTE),
            image=d.get(ATTR_IMAGE),
            card={k: d[k] for k in CARD_FIELDS if k in d},
            session={k: d[k] for k in SESSION if k in d},
            replace=d.get(ATTR_REPLACE),
            separate=bool(d.get(ATTR_SEPARATE)),
            icon=d.get(ATTR_ICON),
            **_place_of(hass, tracker, d),
        )
        geocode.locate_later(tracker)
        return {"entry": item}

    async def update_entry(call: ServiceCall) -> ServiceResponse:
        tracker = get_tracker(hass, call.data.get(ATTR_CONFIG_ENTRY_ID))
        fields = {
            k: v for k, v in call.data.items() if k not in (ATTR_CONFIG_ENTRY_ID, ATTR_ENTRY_ID)
        }
        _check_card(tracker, fields)
        item = tracker.update(call.data[ATTR_ENTRY_ID], fields)
        if item is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="log_entry_not_found"
            )
        geocode.locate_later(tracker)
        return {"entry": item}

    async def settle_double(call: ServiceCall) -> None:
        tracker = get_tracker(hass, call.data.get(ATTR_CONFIG_ENTRY_ID))
        d = call.data
        if not tracker.settle_double(d[ATTR_ENTRY_ID], d["other_id"], d["merge"]):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="log_entry_not_found"
            )

    async def delete_entry(call: ServiceCall) -> None:
        tracker = get_tracker(hass, call.data.get(ATTR_CONFIG_ENTRY_ID))
        if not tracker.delete(call.data[ATTR_ENTRY_ID]):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="log_entry_not_found"
            )

    async def scan_receipt(call: ServiceCall) -> ServiceResponse:
        tracker = get_tracker(hass, call.data.get(ATTR_CONFIG_ENTRY_ID))
        image = call.data[ATTR_IMAGE]
        if isinstance(image, dict):
            media_id = image["media_content_id"]
            mime = image.get("media_content_type") or "image/jpeg"
        else:
            media_id, mime = image, "image/jpeg"
        if Path(media_id).is_absolute():  # a file path on the HA host
            path = Path(media_id)
            is_file = await hass.async_add_executor_job(path.is_file)
            if not hass.config.is_allowed_path(str(path)) or not is_file:
                raise ServiceValidationError(text(hass, "file_not_allowed", path=media_id))
            content = await hass.async_add_executor_job(path.read_bytes)
            media_id, mime = await async_save_image(
                hass, content, path.name, tracker.entry.entry_id
            )
        return await async_scan(hass, tracker, media_id, mime, call.data[ATTR_AUTO_ADD])

    async def set_payment(call: ServiceCall) -> ServiceResponse:
        """The same as the "Payment" step of the options, in one go. Only what is given changes."""
        entry = get_tracker(hass, call.data.get(ATTR_CONFIG_ENTRY_ID)).entry
        given = {k: v for k, v in call.data.items() if k != ATTR_CONFIG_ENTRY_ID}
        options = {**entry.options, **given}
        hass.config_entries.async_update_entry(entry, options=options)
        values = {**entry.data, **options}
        return {"mismatch": payment.mismatches(values)}

    async def set_card(call: ServiceCall) -> ServiceResponse:
        tracker = get_tracker(hass, call.data.get(ATTR_CONFIG_ENTRY_ID))
        fields = {k: v for k, v in call.data.items() if k != ATTR_CONFIG_ENTRY_ID}
        known = cards.by_id(tracker.data, fields.get("card_id"))
        if fields.get("card_id") and known is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="card_not_found"
            )
        if not str(fields.get("name", known["name"] if known else "")).strip():
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="card_name")
        try:
            card = cards.save(tracker.data, fields, dt_util.now().date())
        except ValueError:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="card_limit"
            ) from None
        tracker.changed()
        return {"card": card}

    async def delete_card(call: ServiceCall) -> None:
        tracker = get_tracker(hass, call.data.get(ATTR_CONFIG_ENTRY_ID))
        if not cards.delete(tracker.data, call.data["card_id"], dt_util.now().date()):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="card_not_found"
            )
        tracker.changed()

    async def set_home_place(call: ServiceCall) -> ServiceResponse:
        d = call.data
        tracker = get_tracker(hass, d.get(ATTR_CONFIG_ENTRY_ID))
        position: tuple[float, float] | None = None
        try:
            if entry_id := d.get("from_entry"):
                made = next((e for e in tracker.data["log"] if e["id"] == entry_id), None)
                if made is None or made.get("latitude") is None:
                    raise ValueError("place_no_position")
                position = (made["latitude"], made["longitude"])
            elif d.get("from_car"):
                position = _parked_at(tracker)
            elif zone := d.get("zone"):
                state = hass.states.get(zone)
                if state is None or "latitude" not in state.attributes:
                    raise ValueError("place_no_position")
                position = (state.attributes["latitude"], state.attributes["longitude"])
            elif "latitude" in d:
                position = (d["latitude"], d["longitude"])
            item = homeplaces.save(tracker.data, d.get("place_id"), d["name"], d["price"], position)
        except ValueError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key=str(err)
            ) from None
        tracker.changed()
        return {
            "place": {k: item[k] for k in ("id", "name", "price")},
            "past": len(homeplaces.past(tracker.data["log"], item)),
        }

    async def mark_home_charges(call: ServiceCall) -> None:
        """The past charges made at a home place count as home; kWh and costs stay as saved."""
        tracker = get_tracker(hass, call.data.get(ATTR_CONFIG_ENTRY_ID))
        place = homeplaces.by_id(tracker.data, call.data["place_id"])
        if place is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="place_not_found"
            )
        for entry in homeplaces.past(tracker.data["log"], place):
            entry["location"], entry["place"] = LOCATION_HOME, place["name"]
        tracker.changed()

    async def delete_home_place(call: ServiceCall) -> None:
        tracker = get_tracker(hass, call.data.get(ATTR_CONFIG_ENTRY_ID))
        if not homeplaces.delete(tracker.data, call.data["place_id"]):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="place_not_found"
            )
        tracker.changed()

    async def set_station_penalty(call: ServiceCall) -> None:
        tracker = get_tracker(hass, call.data.get(ATTR_CONFIG_ENTRY_ID))
        d = call.data
        cards.set_station(tracker.data, d["station"], d.get("penalty_per_min"), d.get("grace_min"))
        tracker.changed()

    async def save_charge_qr(call: ServiceCall) -> ServiceResponse:
        d = call.data
        tracker = get_tracker(hass, d.get(ATTR_CONFIG_ENTRY_ID))
        station = {
            "id": d["station_id"],
            "name": d.get("station_name"),
            "operator": d.get("operator"),
            "address": d.get("address"),
            "lat": d.get("latitude"),
            "lon": d.get("longitude"),
            "evse": d.get("evse") or [],
        }
        result = charge_qr.save(tracker.data, station, d["url"], d["confirm"])
        if result["status"] == "saved":
            # 0.5.0rc5: the point's plug, power and price from its own page, at once
            result["live"] = await charge_qr.learn(tracker, result["qr"]["id"])
            tracker.changed()
        return result

    async def remove_charge_qr(call: ServiceCall) -> None:
        tracker = get_tracker(hass, call.data.get(ATTR_CONFIG_ENTRY_ID))
        if charge_qr.remove(tracker.data, call.data["qr_id"]):
            tracker.changed()

    async def set_charge_qr_options(call: ServiceCall) -> ServiceResponse:
        d = call.data
        tracker = get_tracker(hass, d.get(ATTR_CONFIG_ENTRY_ID))
        chosen = charge_qr.set_options(
            tracker.data,
            d.get("propose_scan"),
            d.get("notify_arrival"),
            d.get("radius_m"),
            d.get("operator_data"),
        )
        tracker.changed()
        return {"options": chosen}

    async def report_qr_read(call: ServiceCall) -> None:
        """How the app looked for a QR, in the log: "no QR" is not "a picture it could not open"."""
        get_tracker(hass, call.data.get(ATTR_CONFIG_ENTRY_ID))
        level, line = charge_qr.read_note(dict(call.data))
        _LOGGER.log(level, line)

    async def set_charge_point(call: ServiceCall) -> ServiceResponse:
        """The charge point used ("CS0002 · 01"): for the charge that follows."""
        d = call.data
        tracker = get_tracker(hass, d.get(ATTR_CONFIG_ENTRY_ID))
        used = points.record_used(
            tracker, d["evse"], d.get("station_id"), d.get("latitude"), d.get("longitude")
        )
        if used is None:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_evse")
        tracker.changed()
        return {"point": used}

    async def set_point_plug(call: ServiceCall) -> ServiceResponse:
        """The plug of a charge point, as the user says (0.5.0rc4)."""
        d = call.data
        tracker = get_tracker(hass, d.get(ATTR_CONFIG_ENTRY_ID))
        kept = points.set_plug(tracker.data, d["evse"], d["plug"], d.get("seen"))
        if kept is None:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_evse")
        tracker.changed()
        return {"point": kept}

    hass.services.async_register(
        DOMAIN, SERVICE_SAVE_CHARGE_QR, save_charge_qr, SAVE_QR_SCHEMA, SupportsResponse.OPTIONAL
    )
    hass.services.async_register(
        DOMAIN, SERVICE_SET_POINT_PLUG, set_point_plug, POINT_PLUG_SCHEMA, SupportsResponse.OPTIONAL
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_CHARGE_POINT,
        set_charge_point,
        CHARGE_POINT_SCHEMA,
        SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN, SERVICE_REMOVE_CHARGE_QR, remove_charge_qr, REMOVE_QR_SCHEMA
    )
    hass.services.async_register(DOMAIN, SERVICE_REPORT_QR_READ, report_qr_read, QR_READ_SCHEMA)
    # What changes the settings is for administrators only (HACS review, point 6).
    async_register_admin_service(
        hass,
        DOMAIN,
        SERVICE_SET_CHARGE_QR_OPTIONS,
        set_charge_qr_options,
        QR_OPTIONS_SCHEMA,
        SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN, SERVICE_SET_CARD, set_card, CARD_SCHEMA, SupportsResponse.OPTIONAL
    )
    hass.services.async_register(DOMAIN, SERVICE_DELETE_CARD, delete_card, DELETE_CARD_SCHEMA)
    hass.services.async_register(
        DOMAIN, SERVICE_SET_STATION_PENALTY, set_station_penalty, STATION_PENALTY_SCHEMA
    )
    async_register_admin_service(
        hass, DOMAIN, SERVICE_SET_PAYMENT, set_payment, PAYMENT_SCHEMA, SupportsResponse.OPTIONAL
    )
    hass.services.async_register(
        DOMAIN, SERVICE_ADD_REFUEL, add_refuel, REFUEL_SCHEMA, SupportsResponse.OPTIONAL
    )
    hass.services.async_register(
        DOMAIN, SERVICE_ADD_CHARGE, add_charge, CHARGE_SCHEMA, SupportsResponse.OPTIONAL
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_HOME_PLACE,
        set_home_place,
        HOME_PLACE_SCHEMA,
        SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN, SERVICE_DELETE_HOME_PLACE, delete_home_place, DELETE_HOME_PLACE_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_MARK_HOME_CHARGES, mark_home_charges, MARK_HOME_SCHEMA
    )
    hass.services.async_register(DOMAIN, SERVICE_DELETE_ENTRY, delete_entry, DELETE_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_SETTLE_DOUBLE, settle_double, SETTLE_SCHEMA)
    hass.services.async_register(
        DOMAIN, SERVICE_UPDATE_ENTRY, update_entry, UPDATE_SCHEMA, SupportsResponse.OPTIONAL
    )
    hass.services.async_register(
        DOMAIN, SERVICE_SCAN_RECEIPT, scan_receipt, SCAN_SCHEMA, SupportsResponse.OPTIONAL
    )


# ------------------------------------------------------------------ websocket
@websocket_command(
    {
        vol.Required("type"): "car_costs/refuel_alert",
        vol.Required("config_entry_id"): str,
        vol.Optional("changes"): dict,
    }
)
@require_admin
@callback
def ws_refuel_alert(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """The notice of a cheap refuel near the car: its settings, changed if "changes" is sent."""
    try:
        tracker = get_tracker(hass, msg["config_entry_id"])
    except ServiceValidationError:
        connection.send_error(msg["id"], "not_found", text(hass, "car_not_found"))
        return
    if msg.get("changes"):
        chosen = refuel_alert.set_options(tracker, msg["changes"])
        tracker.save()
    else:
        chosen = refuel_alert.options(tracker)
    connection.send_result(
        msg["id"],
        {
            **chosen,
            "proposed": refuel_alert.proposed(tracker),
            "kinds": list(refuel_alert.kinds(tracker)),
            "services": refuel_alert.notify_services(hass),
            "has_location": "location" in vehicle.roles_of(tracker),
        },
    )


def _key_entry(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> ConfigEntry | None:
    try:
        return get_tracker(hass, msg["config_entry_id"]).entry
    except ServiceValidationError:
        connection.send_error(msg["id"], "not_found", text(hass, "car_not_found"))
        return None


@websocket_command({vol.Required("type"): "car_costs/keys", vol.Required("config_entry_id"): str})
@require_admin
@callback
def ws_keys(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """The optional keys of the map, masked (administrators only)."""
    if entry := _key_entry(hass, connection, msg):
        connection.send_result(msg["id"], {"keys": keys.listing(hass, entry)})


@websocket_command(
    {
        vol.Required("type"): "car_costs/key_test",
        vol.Required("config_entry_id"): str,
        vol.Required("source"): vol.In(list(keys.KEYS)),
        vol.Optional("key"): vol.Any(None, str),
    }
)
@require_admin
@async_response
async def ws_key_test(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """One request with the key typed (or the saved one): accepted or refused."""
    if not (entry := _key_entry(hass, connection, msg)):
        return
    raw = msg.get("key")
    if keys.looks_masked(raw):  # what the app shows, not the key
        connection.send_error(msg["id"], "masked", "the masked key, not the key")
        return
    option = keys.KEYS[msg["source"]]
    key = keys.clean(raw if raw else entry.options.get(option, entry.data.get(option)))
    if key is None:
        connection.send_error(msg["id"], "invalid", "no key")
        return
    result = await keys.test(hass, msg["source"], key)
    keys.remember(hass, msg["source"], key, result)
    connection.send_result(msg["id"], result)


@websocket_command(
    {
        vol.Required("type"): "car_costs/key_save",
        vol.Required("config_entry_id"): str,
        vol.Required("source"): vol.In(list(keys.KEYS)),
        vol.Required("key"): vol.Any(None, str),
        vol.Optional("confirm"): bool,  # the same key as the other service's
    }
)
@require_admin
@callback
def ws_key_save(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """The key saved in the integration's options (empty: removed), used at once."""
    if not (entry := _key_entry(hass, connection, msg)):
        return
    if keys.looks_masked(msg["key"]):  # never the masked value shown in the app
        connection.send_error(msg["id"], "masked", "the masked key, not the key")
        return
    key = keys.clean(msg["key"]) if msg["key"] else None
    if msg["key"] and key is None:
        connection.send_error(msg["id"], "invalid", "not a key")
        return
    if key and not msg.get("confirm") and keys.used_by(entry, msg["source"], key):
        connection.send_error(msg["id"], "same_key", "another service has this key")
        return
    keys.save(hass, entry, msg["source"], key)
    connection.send_result(msg["id"], {"keys": keys.listing(hass, entry)})


@websocket_command(
    {vol.Required("type"): "car_costs/refresh_points", vol.Required("config_entry_id"): str}
)
@require_admin
@async_response
async def ws_refresh_points(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """The saved charge points asked again now: state and price (administrators)."""
    try:
        tracker = get_tracker(hass, msg["config_entry_id"])
    except ServiceValidationError:
        connection.send_error(msg["id"], "not_found", text(hass, "car_not_found"))
        return
    connection.send_result(msg["id"], await charge_qr.refresh_all(tracker))


@websocket_command(
    {vol.Required("type"): "car_costs/rebuild_meter", vol.Required("config_entry_id"): str}
)
@require_admin
@async_response
async def ws_rebuild_meter(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Measured km, petrol and standby again from the recorder's history (administrators)."""
    try:
        tracker = get_tracker(hass, msg["config_entry_id"])
    except ServiceValidationError:
        connection.send_error(msg["id"], "not_found", text(hass, "car_not_found"))
        return
    done = await tracker.async_rebuild_from_history(connection.user.name or "?")
    connection.send_result(msg["id"], done)


@websocket_command(
    {
        vol.Required("type"): "car_costs/reset_home",
        vol.Required("config_entry_id"): str,
        vol.Optional("from_date"): vol.Any(None, str),
    }
)
@require_admin
@callback
def ws_reset_home(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Forget the home charging counted by the meter, all of it or from a day on (admins)."""
    try:
        tracker = get_tracker(hass, msg["config_entry_id"])
    except ServiceValidationError:
        connection.send_error(msg["id"], "not_found", text(hass, "car_not_found"))
        return
    raw = msg.get("from_date")
    day = parse_day(raw)
    if raw and day is None:
        connection.send_error(msg["id"], "invalid", "invalid date")
        return
    connection.send_result(msg["id"], tracker.reset_home(day, connection.user.name or "?"))


@websocket_command(
    {
        vol.Required("type"): "car_costs/entries",
        vol.Optional("config_entry_id"): str,
        vol.Optional("limit", default=50): int,
    }
)
@callback
def ws_entries(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Return the log and the summary for the card."""
    try:
        tracker = get_tracker(hass, msg.get("config_entry_id"))
    except ServiceValidationError:
        connection.send_error(msg["id"], "not_found", text(hass, "car_not_found"))
        return
    connection.send_result(msg["id"], overview(tracker, msg["limit"]))


def _small_charge(e: dict[str, Any]) -> bool:
    return e.get("kind") == KIND_CHARGE and 0 <= float(e.get("kwh") or 0) < kmmeter.CHECK_KWH


def overview(tracker: CarCostTracker, limit: int = 50) -> dict[str, Any]:
    """Everything the card and the web app show."""
    s = tracker.summary()
    summary = {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in vars(s).items()}
    plan = payment.plan(tracker)
    odd = names.odd_prices(tracker.data["log"])
    entries = [
        {
            **e,
            "has_image": bool(e.get("image")),
            # 0.5.0rc3: less than 1 kWh is a wrong reading or a top-up: to be checked
            **({"check": "small"} if _small_charge(e) else {}),
            **({"odd_price": True} if e["id"] in odd else {}),
            # also of a card that is not used any more
            **({"card_name": c["name"]} if (c := cards.by_id(tracker.data, e.get("card"))) else {}),
            **({"compare": v} if (v := cards.compare(tracker.data, e)) else {}),
        }
        for e in tracker.recent(limit)
    ]
    last_station = next(
        (
            e["station"]
            for e in reversed(tracker.data["log"])
            if e["kind"] == KIND_REFUEL and e.get("station")
        ),
        None,
    )
    return {
        "config_entry_id": tracker.entry.entry_id,
        "title": tracker.entry.title,
        "version": VERSION,
        "sources": sources.status(tracker),
        "coverage": sources.coverage(tracker),
        "app": app_link(tracker.hass),
        "start_date": tracker.start_date.isoformat(),
        "compare": tracker.compare,  # none | old_car | reference
        "ref_name": tracker.opt("ref_name"),
        "ref_fuel": tracker.opt("ref_fuel"),
        "ref_consumption": tracker.opt("ref_consumption"),
        "electricity_price": tracker.electricity_price,
        "ref_fuel_price": tracker.ref_fuel_price,
        "ev_consumption": tracker.opt(CONF_EV_CONSUMPTION),
        "vehicle_type": tracker.vehicle_type,
        "currency": tracker.currency,
        "away_price": tracker.away_price,
        "language": language(tracker.hass),
        "has_repairs": bool(tracker.opt(CONF_REF_REPAIRS)),
        "has_depreciation": bool(tracker.opt(CONF_NEW_DEPRECIATION)),
        "has_home_meter": bool(tracker.opt("home_energy_entity")),
        "has_car": vehicle.has_car(tracker),
        "car_position": "lat" in (vehicle.position(tracker.hass, vehicle.roles_of(tracker)) or {}),
        "ai_task_available": tracker.hass.services.has_service("ai_task", "generate_data"),
        "pending_receipts": [
            {"image": p["image"], "at": p["at"]} for p in pending_receipts(tracker)
        ],
        "last_station": last_station,
        "summary": summary,
        "payment": plan,
        **ownership.of(tracker, s, plan),  # next_fixed, tco
        "cards": cards.held(tracker.data),  # also those switched off, marked "off"
        "station_penalties": tracker.data.get("station_penalties", {}),
        "home_places": homeplaces.listing(tracker.data),
        "zones": sorted(
            (
                {"id": s.entity_id, "name": s.name}
                for s in tracker.hass.states.async_all("zone")
                if s.entity_id != "zone.home"
            ),
            key=lambda z: z["name"].casefold(),
        ),
        "usual_card": (cards.usual(tracker.data) or {}).get("id"),
        "entries": entries,
        "doubles": tracker.doubles(),
        "charge_qr": charge_qr.saved(tracker.data),  # stays in this Home Assistant
        "charge_qr_options": charge_qr.options(tracker.data),
        "car_kw": points.car_power(tracker),
    }


class SummaryView(HomeAssistantView):
    """GET the overview (used by the web app, which talks REST)."""

    url = "/api/car_costs/overview"
    name = "api:car_costs:overview"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        try:
            tracker = get_tracker(hass, request.query.get("config_entry_id"))
        except ServiceValidationError:
            return self.json_message(text(hass, "car_not_found"), 404)
        try:
            limit = max(1, min(200, int(request.query.get("limit", 15))))
        except ValueError:
            limit = 15
        return self.json(overview(tracker, limit))


class CarsView(HomeAssistantView):
    """GET the cars that are set up (the web app lets you switch between them)."""

    url = "/api/car_costs/cars"
    name = "api:car_costs:cars"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        return self.json(
            [
                {"config_entry_id": e.entry_id, "title": e.title}
                for e in hass.config_entries.async_loaded_entries(DOMAIN)
            ]
        )


class HistoryView(HomeAssistantView):
    """GET monthly aggregates and the daily series for the charts."""

    url = "/api/car_costs/history"
    name = "api:car_costs:history"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        try:
            tracker = get_tracker(hass, request.query.get("config_entry_id"))
        except ServiceValidationError:
            return self.json_message(text(hass, "car_not_found"), 404)
        try:
            months = max(0, min(120, int(request.query.get("months", 0))))
        except ValueError:
            months = 0
        return self.json({"config_entry_id": tracker.entry.entry_id, **tracker.history(months)})


class ImageView(HomeAssistantView):
    """GET the receipt photo of a log entry (only files in <media>/car_costs)."""

    url = "/api/car_costs/image/{entry_id}"
    name = "api:car_costs:image"
    requires_auth = True

    async def get(self, request: web.Request, entry_id: str) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        item = None
        for config_entry in hass.config_entries.async_loaded_entries(DOMAIN):
            item = next(
                (e for e in config_entry.runtime_data.data["log"] if e["id"] == entry_id),
                None,
            )
            if item:
                break
        found = await async_read_image(hass, item.get("image")) if item else None
        if found is None:
            return self.json_message("Not found", 404)
        body, content_type = found
        return web.Response(
            body=body,
            content_type=content_type,
            headers={"Cache-Control": "private, max-age=86400"},
        )


class AppRedirectView(HomeAssistantView):
    """Short address for the web app: /car-costs."""

    url = "/car-costs"
    name = "car_costs:app"
    requires_auth = False

    async def get(self, request: web.Request) -> web.Response:
        # An old link code (?c=) is not passed on: an address with one must never become an icon.
        rest = urlencode([(k, v) for k, v in request.query.items() if k != "c"])
        query = f"?{rest}" if rest else ""
        raise web.HTTPFound(
            f"{FRONTEND_URL}/app/index.html{query}", headers={"Cache-Control": "no-store"}
        )


# ----------------------------------------------------------------- upload view
async def read_receipt_upload(
    hass: HomeAssistant, request: web.Request, tracker: CarCostTracker
) -> tuple[dict[str, Any], int]:
    """Save the photo of an upload and let the AI read it. Returns (body, status).

    ``?again=<photo>`` reads a photo that could not be read before, ``?discard=<photo>`` throws
    it away; both only for a photo that is waiting. With ``?once=1`` a busy service is not asked
    again here: the app does that itself and shows how far it is.
    """
    if image := request.query.get("discard"):
        if not await async_discard_pending(tracker, image):
            return {"message": text(hass, "photo_gone"), "code": "photo_gone"}, 404
        return {"status": "ok"}, 200
    if image := request.query.get("again"):
        waiting = pending_receipt(tracker, image)
        if waiting is None:
            return {"message": text(hass, "photo_gone"), "code": "photo_gone"}, 404
        media_id, mime = waiting["image"], waiting["mime"]
    else:
        reader = await request.multipart()
        field = await reader.next()
        if not isinstance(field, BodyPartReader) or field.name != "file":
            return {"message": text(hass, "missing_file")}, 400
        content = bytearray()
        while chunk := await field.read_chunk():
            content.extend(chunk)
            if len(content) > MAX_UPLOAD:
                return {"message": text(hass, "file_too_large")}, 413
        pdf = bytes(content[:5]) == b"%PDF-"
        if pdf and request.query.get("read") == "0":
            return {"message": text(hass, "pdf_not_kept"), "code": "pdf_not_kept"}, 422
        media_id, mime = await async_save_image(
            hass,
            bytes(content),
            "receipt.pdf" if pdf else field.filename or "receipt.jpg",
            tracker.entry.entry_id,
        )
        if request.query.get("read") == "0":  # only attach it to an entry
            return {"image": media_id}, 200
    auto_add = request.query.get("auto_add") == "1"
    waits = () if request.query.get("once") == "1" else None
    if mime == PDF:  # read once and thrown away, also when it could not be read
        try:
            return await async_scan(hass, tracker, media_id, mime, auto_add, waits), 200
        except HomeAssistantError as err:
            code = err.code if isinstance(err, AiError) else "ai_failed"
            said = f"{err} {text(hass, 'pdf_hint')}"
            return {"error": said, "code": code, "retry": False}, 422
        finally:
            await async_delete_file(hass, media_id)
    try:
        result = await async_scan(hass, tracker, media_id, mime, auto_add, waits)
    except AiError as err:
        await async_keep_pending(tracker, media_id, mime)
        return {
            "error": str(err),
            "code": err.code,
            "retry": err.retry,
            "provider": err.provider,
            "image": media_id,
        }, 422
    except HomeAssistantError as err:
        await async_keep_pending(tracker, media_id, mime)
        return {"error": str(err), "code": "ai_failed", "image": media_id}, 422
    return result, 200


class ReceiptUploadView(HomeAssistantView):
    """POST a receipt photo from the card; returns what the AI read."""

    url = "/api/car_costs/receipt/{entry_id}"
    name = "api:car_costs:receipt"
    requires_auth = True

    async def post(self, request: web.Request, entry_id: str) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        try:
            tracker = get_tracker(hass, entry_id)
        except ServiceValidationError:
            return self.json_message(text(hass, "car_not_found"), 404)
        body, status = await read_receipt_upload(hass, request, tracker)
        return self.json(body, status)
