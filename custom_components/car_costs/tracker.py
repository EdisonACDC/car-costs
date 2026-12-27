"""Cost tracker: keeps the log and computes the comparison."""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any, cast

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_change,
    async_track_time_interval,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.location import distance

from . import cards, consumption, homeplaces, kmmeter, ledger, names, vehicle
from .const import (
    ATTR_REF_PRICE,
    CARD_FIELDS,
    COMPARE_MODES,
    COMPARE_NONE,
    COMPARE_OLD,
    COMPARE_REF,
    CONF_AWAY_PRICE,
    CONF_BATTERY_CAPACITY,
    CONF_CAR_ADDRESS,
    CONF_CHARGE_EFFICIENCY,
    CONF_COMPARE,
    CONF_CURRENCY,
    CONF_ELECTRICITY_PRICE,
    CONF_ELECTRICITY_PRICE_ENTITY,
    CONF_EV_CONSUMPTION,
    CONF_EV_KM_ENTITY,
    CONF_EXTRA_INVESTMENT,
    CONF_HOME_ENERGY_ENTITY,
    CONF_NEW_DEPRECIATION,
    CONF_NEW_INSURANCE,
    CONF_NEW_MAINTENANCE,
    CONF_NEW_TAX,
    CONF_ODOMETER_ENTITY,
    CONF_OLD_CAR_SALE_PRICE,
    CONF_PETROL_KM_ENTITY,
    CONF_PURCHASE_PRICE,
    CONF_REF_CONSUMPTION,
    CONF_REF_FUEL,
    CONF_REF_FUEL_PRICE,
    CONF_REF_FUEL_PRICE_ENTITY,
    CONF_REF_INSURANCE,
    CONF_REF_MAINTENANCE,
    CONF_REF_PRICE_MODE,
    CONF_REF_PRICE_SCOPE,
    CONF_REF_PURCHASE,
    CONF_REF_REPAIRS,
    CONF_REF_TAX,
    CONF_START_DATE,
    CONF_START_ODOMETER,
    CONF_TANK_CAPACITY,
    CONF_VEHICLE_TYPE,
    CURRENCIES,
    DEFAULT_CURRENCY,
    DEFAULTS,
    DOMAIN,
    EVENT_UPDATED,
    HISTORY_MAX_DAYS,
    KIND_CHARGE,
    KIND_REFUEL,
    LOCATION_HOME,
    MIN_SPLIT_KM,
    PRICE_AUTO,
    SOURCE_AUTO,
    SOURCE_MANUAL,
    STORAGE_VERSION,
    TYPE_COMBUSTION,
    TYPE_ELECTRIC,
    TYPE_PHEV,
    VEHICLE_TYPES,
)
from .receipt import image_path, media_dir
from .refprice import MANUAL, RefPrices, cost_at
from .sources.base import km

ORPHAN_MAX_AGE = timedelta(days=1)
ACTIVITY_KEPT = 100

_LOGGER = logging.getLogger(__name__)

# Below this many days the daily savings rate is too noisy for a forecast.
MIN_FILL_JUMP = 25  # % of tank: a smaller fill says too little about its size
MIN_DAYS_FOR_FORECAST = 7


def _to_float(value: Any) -> float | None:
    if value in (None, "", STATE_UNKNOWN, STATE_UNAVAILABLE):
        return None
    try:
        return float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return None


@dataclass
class Summary:
    """Computed values shown by the sensors."""

    days: int
    km_driven: float
    fuel_liters: float
    fuel_cost: float
    electricity_kwh: float
    electricity_cost: float
    home_kwh: float
    energy_cost: float
    cost_per_100km: float | None
    avg_fuel_consumption: float | None
    reference_cost: float
    reference_cost_per_100km: float | None
    energy_savings: float
    fixed_cost_savings: float
    total_savings: float
    investment: float
    amortization: float | None
    break_even_date: date | None
    savings_per_month: float | None
    vehicle_type: str = TYPE_PHEV
    ev_share_pct: float | None = None
    ev_share_measured: bool = False  # from the km sensors, not estimated
    ev_km: float | None = None
    petrol_km: float | None = None
    petrol_consumption: float | None = None  # L/100 km on the petrol km only
    electric_consumption: float | None = None  # kWh/100 km on the electric km only
    fuel_cost_per_100km: float | None = None
    electricity_cost_per_100km: float | None = None
    # what the km driven really used (energy_cost, fuel_cost, electricity_cost are what was spent)
    real_cost: float = 0.0
    fuel_used_l: float = 0.0
    fuel_used_cost: float = 0.0
    electricity_used_kwh: float = 0.0
    electricity_used_cost: float = 0.0
    fuel_board: float | None = None  # the car's average, L/100 km
    fuel_board_trips: bool = False  # ... of the last trips: no overall one
    card_fees: float = 0.0  # monthly fees of the charging cards
    fuel_basis: str = consumption.BASIS_SPENT  # level | full | spent (assumed)
    electricity_basis: str = consumption.BASIS_SPENT
    fuel_since: str | None = None  # measured from this day
    fuel_before_l: float | None = None  # of the used litres: estimated for the km before
    fuel_before_km: float | None = None
    fuel_before_basis: str | None = None  # board | average | assumed
    electricity_since: str | None = None
    electricity_before_kwh: float | None = None
    electricity_before_km: float | None = None
    electricity_before_basis: str | None = None
    tank_liters: float | None = None  # still in the tank
    tank_value: float | None = None
    battery_kwh: float | None = None  # still in the battery
    battery_value: float | None = None
    tank_delivered_l: float | None = None  # in the car when it came: not paid
    tank_estimated: bool = False  # the litres left are worked out, not read
    account_check: list[str] = field(default_factory=list)  # why the account is to be checked
    ref_price_auto: bool = False  # the other car's fuel at the price of each entry
    ref_price_avg: float | None = None
    ref_auto_count: int = 0
    ref_hand_count: int = 0
    ref_price_approx: bool = False  # some km are divided between prices by the date
    ref_key_missing: bool = False  # Germany without a Tankerkönig key
    ref_fuel: str | None = None
    fuel_unassigned_l: float = 0.0  # used, on no drive
    ref_fuel_price: float | None = None  # of the other car now
    ref_fuel_price_since: str | None = None
    fixed_not_included: bool = False  # compared with no insurance and maintenance of the old car
    home_total_kwh: float = 0.0  # charged at home: by the meter and in the register
    battery_delivered_kwh: float | None = None
    # 0.5.0rc3: the km measured from the car's readings (kmmeter.py)
    km_measured_since: str | None = None  # the first reading (date and time)
    ev_km_measured: float | None = None
    petrol_km_measured: float | None = None
    before_km: float | None = None  # before the first reading: an estimate, made once
    before_ev_km: float | None = None
    before_petrol_km: float | None = None
    ev_kwh_100_measured: float | None = None  # what the electric km took, per 100 km
    petrol_l_100_measured: float | None = None
    idle_kwh: float | None = None  # "Climate and stops": the battery down with the km still
    climate_kwh: float | None = None  # ... of which with the climate on
    idle_week_kwh: float | None = None  # ... in the last 7 days
    idle_week_cost: float | None = None
    climate_week_kwh: float | None = None  # ... of which the climate, standing
    month_ev_km: float | None = None  # this month, measured
    month_petrol_km: float | None = None
    km_periods: dict[str, Any] | None = None  # 0.5.1b2: week, month, all, measured
    trips: list[dict[str, Any]] | None = None  # 0.5.1b2: the last trips, newest first


def empty_data() -> dict[str, Any]:
    return {
        "log": [],
        "home_kwh": 0.0,
        "home_cost": 0.0,
        "last_energy_reading": None,
        "last_odometer": None,
        "ref_km": 0.0,
        "ref_cost": 0.0,
        "history": [],
        "home_daily": {},
        "km_split": {},
        "activity": [],
        "car_photo": None,
        "charge_session": None,
        "geocache": {},  # station name -> [lat, lon] or null (nothing found)
        "levels": {},  # last seen tank and battery level, %
        "anchors": {},  # "fuel"/"battery" -> the sensor's first reading (consumption.py)
        "rises": {},  # "fuel"/"battery" -> days on which the level went up
        "board": {},  # the car's average consumption, last seen
        "trips": [],  # ... and of the last trips
        "cards": [],  # charging cards (cards.py)
        "station_penalties": {},  # blocking fees set for single charging stations
    }


class CarCostTracker:
    """One tracked car compared with a reference car."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self._checked: list[str] = []
        self.prices = RefPrices(self)
        self.entry = entry
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"
        )
        self.data: dict[str, Any] = empty_data()
        self._listeners: list[Callable[[], None]] = []
        self._activity_listeners: list[Callable[[], None]] = []
        self._unsubs: list[Callable[[], None]] = []
        self.locating = False  # a search for stations' places is running (geocode.py)
        self._meter_timer: Callable[[], None] | None = None

    # ------------------------------------------------------------------ config
    def opt(self, key: str) -> Any:
        """Value from options, falling back to data and defaults."""
        if key in self.entry.options:
            return self.entry.options[key]
        if key in self.entry.data:
            return self.entry.data[key]
        return DEFAULTS.get(key)

    def _num(self, key: str) -> float:
        return _to_float(self.opt(key)) or 0.0

    def _entity_value(self, entity_key: str) -> float | None:
        entity_id = self.opt(entity_key)
        if not entity_id:
            return None
        state = self.hass.states.get(entity_id)
        return _to_float(state.state) if state else None

    @property
    def electricity_price(self) -> float:
        value = self._entity_value(CONF_ELECTRICITY_PRICE_ENTITY)
        return value if value is not None else self._num(CONF_ELECTRICITY_PRICE)

    @property
    def efficiency(self) -> float:
        """Of the kWh of the socket, the part that reaches the battery."""
        return (self._num(CONF_CHARGE_EFFICIENCY) or 100) / 100

    @property
    def ref_fuel_price(self) -> float:
        value = self._entity_value(CONF_REF_FUEL_PRICE_ENTITY)
        return value if value is not None else self._num(CONF_REF_FUEL_PRICE)

    @property
    def compare(self) -> str:
        """What the car is compared with: none, the old car (as before 0.5.0b10) or a reference."""
        value = self.opt(CONF_COMPARE)
        return str(value) if value in COMPARE_MODES else COMPARE_OLD

    @property
    def currency(self) -> str:
        value = self.opt(CONF_CURRENCY)
        return str(value) if value in CURRENCIES else DEFAULT_CURRENCY

    @property
    def vehicle_type(self) -> str:
        value = self.opt(CONF_VEHICLE_TYPE)
        return str(value) if value in VEHICLE_TYPES else TYPE_PHEV

    @property
    def away_price(self) -> float:
        """Price per kWh at public chargers (0 = not set)."""
        return self._num(CONF_AWAY_PRICE)

    def charge_price(self, location: str) -> float:
        """Price per kWh of a charge entered without an amount."""
        if location != LOCATION_HOME and self.away_price > 0:
            return self.away_price
        return self.electricity_price

    @property
    def start_date(self) -> date:
        raw = self.opt(CONF_START_DATE)
        parsed = dt_util.parse_date(raw) if isinstance(raw, str) else raw
        if isinstance(parsed, date):
            return parsed
        return dt_util.now().date()

    @property
    def start_odometer(self) -> float:
        configured = self._num(CONF_START_ODOMETER)
        if configured > 0:
            return configured
        return self.data.get("auto_start_odometer") or 0.0

    # ----------------------------------------------------------------- storage
    async def async_load(self) -> None:
        stored = await self._store.async_load()
        if stored:
            self.data = {**empty_data(), **stored}
        self._unsubs.append(
            async_track_state_change_event(
                self.hass, self._tracked_entities(), self._on_state_change
            )
        )
        # Days-based values (fixed costs, forecast) move once a day.
        self._unsubs.append(
            async_track_time_change(self.hass, self._on_midnight, hour=0, minute=0, second=5)
        )
        self.data.setdefault("ref_inputs", self._ref_inputs())
        self._merge_names()
        self._unsubs.append(
            async_track_time_interval(self.hass, self.prices.refresh, timedelta(hours=1))
        )
        if self.ref_auto:
            self.prices.stamp_missing()
            self.prices.refresh()
        # Pick up values that changed while HA was down.
        self._sync_odometer()
        self._sync_home_energy()
        self._sync_km_split()
        self._sync_levels()
        self._sync_board()
        if not self.data.get("history"):
            self.snapshot()  # first start: the first point of the series
        self._save()

    def _level_entities(self) -> dict[str, str]:
        """The car's tank and battery sensors, where there are."""
        roles = vehicle.roles_of(self)
        found = {"fuel": roles.get("fuel_level"), "battery": roles.get("battery")}
        return {k: v for k, v in found.items() if v}

    def _meter_entities(self) -> dict[str, str]:
        """What the measured km are read from: the km, the battery, the tank and the climate."""
        roles = vehicle.roles_of(self)
        found = {
            "odometer": self.opt(CONF_ODOMETER_ENTITY) or roles.get("odometer"),
            "battery": roles.get("battery"),
            "fuel": roles.get("fuel_level"),
            "climate": roles.get("climate"),
            "motion": roles.get("motion"),
            "trip_km": roles.get("trip_km"),
            "trip_min": roles.get("trip_time"),
            "trip_l100": roles.get("trip_fuel_average"),
            "pos": roles.get("location"),
        }
        return {k: v for k, v in found.items() if v}

    def _tracked_entities(self) -> list[str]:
        car = [*self._level_entities().values(), *self._board_entities().values()]
        car += [e for e in self._meter_entities().values() if e not in car]
        return car + [
            e
            for e in (
                self.opt(CONF_ODOMETER_ENTITY),
                self.opt(CONF_HOME_ENERGY_ENTITY),
                self.opt(CONF_ELECTRICITY_PRICE_ENTITY),
                self.opt(CONF_REF_FUEL_PRICE_ENTITY),
                self.opt(CONF_EV_KM_ENTITY),
                self.opt(CONF_PETROL_KM_ENTITY),
            )
            if e
        ]

    async def async_unload(self) -> None:
        if self._meter_timer:
            self._meter_timer()
            self._meter_timer = None
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        await self._store.async_save(self.data)

    def _save(self) -> None:
        self._store.async_delay_save(lambda: self.data, 2)

    @callback
    def save(self) -> None:
        self._save()

    @callback
    def changed(self) -> None:
        """Something the numbers depend on was changed from outside."""
        self._save()
        self._notify()

    @callback
    def async_add_listener(self, update: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(update)

        def remove() -> None:
            self._listeners.remove(update)

        return remove

    def _notify(self) -> None:
        for update in list(self._listeners):
            update()
        self.hass.bus.async_fire(EVENT_UPDATED, {"config_entry_id": self.entry.entry_id})

    # ---------------------------------------------------------------- activity
    def record_activity(self, who: str, what: str, result: str, detail: str = "") -> None:
        """Who did what with the car (commands, resets). Never a code or a password."""
        entry = {
            "at": dt_util.utcnow().isoformat(),
            "who": who[:60],
            "what": what,
            "result": result,
            "detail": detail[:120],
        }
        self.data["activity"] = [*self.data.get("activity", []), entry][-ACTIVITY_KEPT:]
        _LOGGER.info("%s: %s by %s (%s)", self.entry.title, what, entry["who"], result)
        self._save()
        for update in list(self._activity_listeners):
            update()

    @callback
    def tell_watchers(self) -> None:
        """Whoever shows the car draws it again."""
        for update in list(self._activity_listeners):
            update()

    @callback
    def async_add_activity_listener(self, update: Callable[[], None]) -> Callable[[], None]:
        self._activity_listeners.append(update)

        def remove() -> None:
            if update in self._activity_listeners:
                self._activity_listeners.remove(update)

        return remove

    def set_car_photo(self, media_id: str | None) -> None:
        """The owner's own photo of the car (None: back to the integration's picture)."""
        old = self.data.get("car_photo")
        self.data["car_photo"] = media_id
        if old and old != media_id:
            self._remove_image(old)
        self._save()
        for update in list(self._activity_listeners):
            update()

    # ------------------------------------------------------------ live sensors
    @callback
    def _on_midnight(self, now: datetime) -> None:
        # Close the day that just ended: one point per day for the charts.
        self.snapshot((now - timedelta(days=1)).date())
        self._save()
        self._notify()
        self.hass.async_create_task(self.async_clean_orphan_images())

    async def async_clean_orphan_images(self) -> None:
        """Delete receipt photos in <media>/car_costs used by no entry and older than a day.

        A photo that still waits to be read is kept until it is saved or thrown away.
        """
        wanted: list[Any] = []
        for config_entry in self.hass.config_entries.async_entries(DOMAIN):
            tracker = getattr(config_entry, "runtime_data", None)
            if tracker is None:
                # A car is not loaded: its photos are unknown, so delete nothing.
                return
            photos = [item.get("image") for item in tracker.data["log"]]
            photos += [p["image"] for p in tracker.data.get("pending_receipts", [])]
            photos.append(tracker.data.get("car_photo"))
            wanted.extend(photos)
        _, folder = media_dir(self.hass)
        cutoff = (dt_util.utcnow() - ORPHAN_MAX_AGE).timestamp()
        await self.hass.async_add_executor_job(_delete_orphans, folder, self.hass, wanted, cutoff)

    @callback
    def _on_state_change(self, event: Event[EventStateChangedData]) -> None:
        entity_id = event.data["entity_id"]
        if entity_id == self.opt(CONF_ODOMETER_ENTITY):
            self._sync_odometer()
        elif entity_id == self.opt(CONF_HOME_ENERGY_ENTITY):
            self._sync_home_energy()
        if entity_id in (
            self.opt(CONF_ODOMETER_ENTITY),
            self.opt(CONF_EV_KM_ENTITY),
            self.opt(CONF_PETROL_KM_ENTITY),
        ):
            self._sync_km_split()
        if entity_id in self._board_entities().values():
            self._sync_board()
        if entity_id in (*self._level_entities().values(), self.opt(CONF_ODOMETER_ENTITY)):
            self._sync_levels()
        if entity_id in self._meter_entities().values():
            self._meter_heard(entity_id)
        self._save()
        self._notify()

    def _sync_odometer(self) -> None:
        value = self._entity_value(CONF_ODOMETER_ENTITY)
        if value is not None and value > 0:
            if self._num(CONF_START_ODOMETER) <= 0 and self.data.get("auto_start_odometer") is None:
                # No start km configured: the first reading is the baseline.
                self.data["auto_start_odometer"] = value
            last = self.data.get("last_odometer")
            if last is None or value >= last:
                self.data["last_odometer"] = value
        self._accrue_reference()

    def _sync_home_energy(self) -> None:
        entity = self.opt(CONF_HOME_ENERGY_ENTITY) or None
        counted = self.data.get("energy_entity", entity)
        self.data["energy_entity"] = entity
        if counted != entity:
            self.data["last_energy_reading"] = None  # another meter: a new starting point
        reading = self._entity_value(CONF_HOME_ENERGY_ENTITY)
        if reading is None:
            return
        last = self.data.get("last_energy_reading")
        self.data["last_energy_reading"] = reading
        if last is None:
            return  # first reading is the baseline
        delta = reading - last if reading >= last else reading  # meter reset
        if delta <= 0 or delta > 100:  # >100 kWh in one step is a glitch
            return
        cost = delta * self.electricity_price
        self.data["home_kwh"] += delta
        self.data["home_cost"] += cost
        day = self.data.setdefault("home_daily", {}).setdefault(
            dt_util.now().date().isoformat(), {"kwh": 0.0, "cost": 0.0}
        )
        day["kwh"] = round(day["kwh"] + delta, 4)
        day["cost"] = round(day["cost"] + cost, 4)

    def _settled_fuel(self, level: float | None) -> float | None:
        """The tank as the drop rule takes it: a drop the next reading has not confirmed yet
        (kmmeter.FUEL_STEP) is not litres, so until then the level confirmed before counts."""
        meter = self.data.get(kmmeter.KEY) or {}
        mark = (meter.get("last") or {}).get("fuel")
        if level is not None and meter.get("fuel_low") is not None and mark is not None:
            return float(mark)
        return level

    def levels(self) -> dict[str, float | None]:
        """Tank and battery in %: what the car says now, else what it said last."""
        result: dict[str, float | None] = {"fuel": None, "battery": None}
        for key, entity_id in self._level_entities().items():
            state = self.hass.states.get(entity_id)
            value = _to_float(state.state) if state else None
            if value is None or not 0 <= value <= 100:
                value = self.data.get("levels", {}).get(key)
            result[key] = value
        return result

    def _sync_levels(self) -> None:
        """Keep the first reading of each level sensor, the last one, and when it went up."""
        now = dt_util.now()
        anchors = self.data.setdefault("anchors", {})
        for key, entity_id in self._level_entities().items():
            if (kept := anchors.get(key)) and kept.get("entity") != entity_id:
                anchors.pop(key)  # another sensor: a new starting point
                self.data.get("levels", {}).pop(key, None)
            state = self.hass.states.get(entity_id)
            value = _to_float(state.state) if state else None
            if value is None or not 0 <= value <= 100:
                continue
            before = self.data.setdefault("levels", {}).get(key)
            self.data["levels"][key] = value
            if key not in anchors:
                odometer = self.current_odometer()
                if odometer is None and self.opt(CONF_ODOMETER_ENTITY):
                    continue  # without the km it is no starting point yet
                anchors[key] = _anchor(entity_id, value, odometer, now, self.data["home_kwh"])
            elif before is not None and value - before >= consumption.RISE:
                self._saw_rise(key, now.date().isoformat())

    def _saw_rise(self, key: str, day: str) -> None:
        days = self.data.setdefault("rises", {}).setdefault(key, [])
        if day not in days:
            days.append(day)
            del days[:-400]

    def _board_entities(self) -> dict[str, str]:
        roles = vehicle.roles_of(self)
        found = {
            "fuel": roles.get("fuel_average"),
            "trip": roles.get("trip_fuel_average"),
            "electric": roles.get("electric_average"),
        }
        return {k: v for k, v in found.items() if v}

    def _sync_board(self) -> None:
        """The board computer's averages (L or kWh per 100 km), as last seen."""
        for key, entity_id in self._board_entities().items():
            value = self._entity_state(entity_id)
            if value is None or not _plausible(value):
                continue
            if key != "trip":
                self.data.setdefault("board", {})[key] = value
            elif not self.data.get("trips") or self.data["trips"][-1] != value:
                self.data["trips"] = [*self.data.get("trips", []), value][-30:]

    def _entity_state(self, entity_id: str) -> float | None:
        state = self.hass.states.get(entity_id)
        return _to_float(state.state) if state else None

    def board_fuel(self) -> float | None:
        """L/100 km by the board computer: the overall average, else that of the last trips."""
        if value := self.data.get("board", {}).get("fuel"):
            return float(value)
        trips = self.data.get("trips") or []
        return sum(trips) / len(trips) if trips else None

    async def async_read_history(self) -> None:
        """What Home Assistant recorded before we looked: an earlier first reading."""
        start = datetime.combine(self.start_date, time.min, tzinfo=dt_util.get_default_time_zone())
        now = dt_util.now()
        changed = False
        for key, entity_id in self._level_entities().items():
            samples = [
                s
                for s in await consumption.recorded(self.hass, entity_id, start, now)
                if 0 <= s[1] <= 100
            ]
            if not samples:
                continue
            when, value = samples[0]
            kept = self.data.get("anchors", {}).get(key)
            kept_at = dt_util.parse_datetime(kept["at"]) if kept else None
            if kept_at and kept_at <= when:
                continue
            odometer = None
            if meter := self.opt(CONF_ODOMETER_ENTITY):
                readings = [
                    s for s in await consumption.recorded(self.hass, meter, start, now) if s[1] > 0
                ]
                # the km at that moment: the last reading until then, else the next one
                until = [v for t, v in readings if t <= when]
                odometer = until[-1] if until else next((v for _t, v in readings), None)
                if odometer is None:
                    continue
            self.data.setdefault("anchors", {})[key] = _anchor(
                entity_id, value, odometer, dt_util.as_local(when), None
            )
            for (_t, earlier), (at, later) in zip(samples, samples[1:], strict=False):
                if later - earlier >= consumption.RISE:
                    self._saw_rise(key, dt_util.as_local(at).date().isoformat())
            changed = True
        if await self.async_rebuild_meter():
            changed = True
        if (trip := self._board_entities().get("trip")) and not self.data.get("trips"):
            values = [v for _t, v in await consumption.recorded(self.hass, trip, start, now)]
            if values := [v for v in values if _plausible(v)]:
                self.data["trips"] = values[-30:]
                changed = True
        if changed:
            self._save()
            self._notify()

    @callback
    def read_history_later(self) -> None:
        if "recorder" in self.hass.config.components and self._level_entities():
            self.entry.async_create_background_task(
                self.hass, self.async_read_history(), f"{DOMAIN}_history"
            )

    def _sync_km_split(self) -> None:
        """Follow the optional "electric km" and "petrol km" counters.

        Their first reading is the starting point (with the car's km at that moment), so a counter
        that already shows thousands of km does not distort anything.
        """
        entities = [self.opt(CONF_EV_KM_ENTITY) or "", self.opt(CONF_PETROL_KM_ENTITY) or ""]
        split = self.data.get("km_split") or {}
        if split.get("entities") != entities:
            split = {"entities": entities}
        self.data["km_split"] = split
        if self.current_odometer() is None:
            return  # without the car's km there is no starting point yet
        for kind, key in (("ev", CONF_EV_KM_ENTITY), ("petrol", CONF_PETROL_KM_ENTITY)):
            value = self._entity_value(key)
            if value is None or value < 0:
                continue
            seen = split.get(kind)
            if seen is None or value < seen["last"]:  # first reading, or the counter restarted
                split[kind] = {"base": value, "base_km": self.km_driven(), "last": value}
            else:
                seen["last"] = value

    # ------------------------------------------------------ measured km (rc3)
    def _meter_on(self) -> bool:
        return self.vehicle_type != TYPE_COMBUSTION and "battery" in self._meter_entities()

    def _meter_sizes(self, measured: dict[str, Any] | None = None) -> kmmeter.Sizes:
        if measured is None:
            measured = self.data.get(kmmeter.KEY, {})
        petrol = None
        if (t := kmmeter.totals(measured)) and t["petrol_km"] >= MIN_SPLIT_KM and t["l"] > 0:
            petrol = t["l"] / t["petrol_km"] * 100  # what this car takes on petrol, once known
        return kmmeter.Sizes(
            battery_kwh=self._num(CONF_BATTERY_CAPACITY),
            tank_l=self._num(CONF_TANK_CAPACITY),
            ev_per_100=_to_float(self.opt(CONF_EV_CONSUMPTION)) or None,
            petrol_per_100=petrol,
        )

    def _meter_reading(self, at: datetime | None = None) -> kmmeter.Reading:
        found = self._meter_entities()

        def value(key: str, low: float = 0, high: float = 100) -> float | None:
            state = self.hass.states.get(found.get(key, ""))
            number = _to_float(state.state) if state else None
            return number if number is not None and low <= number <= high else None

        climate = self.hass.states.get(found.get("climate", ""))
        roles = vehicle.roles_of(self)
        moving = None
        if roles.get("motion"):
            from . import parking  # noqa: PLC0415 - parking imports this module

            moving = parking._moving(self.hass, roles)
        where = vehicle.position(self.hass, roles) if found.get("pos") else None
        return kmmeter.Reading(
            at=at or dt_util.now(),
            odometer=value("odometer", 0, 10_000_000) or self.current_odometer(),
            battery=value("battery"),
            fuel=value("fuel") if self.vehicle_type == TYPE_PHEV else None,
            climate=bool(
                climate and climate.state not in ("off", STATE_UNAVAILABLE, STATE_UNKNOWN)
            ),
            moving=moving,
            trip_km=value("trip_km", 0, 10_000),
            trip_min=value("trip_min", 0, 10_000),
            trip_l100=value("trip_l100", 0, 100),
            pos=(where["lat"], where["lon"]) if where and "lat" in where else None,
        )

    def _meter_heard(self, entity_id: str) -> None:
        """A reading of the car came in: the step is taken once they all have."""
        if not self._meter_on():
            return
        if entity_id == self._meter_entities().get("pos"):
            return  # read with the next reading: a moving position must not put it off
        if entity_id == self._meter_entities().get("motion"):
            from . import parking  # noqa: PLC0415 - parking imports this module

            state = self.hass.states.get(entity_id)
            if state and state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN):
                kmmeter.saw_motion(
                    self.data.setdefault(kmmeter.KEY, {}),
                    dt_util.now(),
                    parking._moving(self.hass, vehicle.roles_of(self)),
                )
        if entity_id == self._meter_entities().get("climate"):
            state = self.hass.states.get(entity_id)
            if state:
                kmmeter.saw_climate(
                    self.data.setdefault(kmmeter.KEY, {}),
                    dt_util.now(),
                    state.state not in ("off", STATE_UNAVAILABLE, STATE_UNKNOWN),
                )
        if self._meter_timer:
            self._meter_timer()
        self._meter_timer = async_call_later(self.hass, kmmeter.SETTLE, self._meter_settled)

    @callback
    def _meter_settled(self, _now: datetime) -> None:
        self._meter_timer = None
        self.meter_step()
        self._save()
        self._notify()

    def meter_step(self, reading: kmmeter.Reading | None = None) -> None:
        """One settled reading of the car (kmmeter.py)."""
        if not self._meter_on():
            return
        meter = self.data.setdefault(kmmeter.KEY, {})
        if reading is None:
            reading = self._meter_reading()
            if not reading.climate:  # an "off" that was missed (a restart)
                kmmeter.saw_climate(meter, reading.at, False)
        kmmeter.step(meter, reading, self._meter_sizes())
        self._freeze_before(meter)

    def _freeze_before(self, meter: dict[str, Any]) -> None:
        """The km before the first reading: what the charges before could drive electrically,
        the rest on petrol. Worked out once and kept: it never moves afterwards."""
        if "since" not in meter or "before" in meter:
            return
        km = max(0.0, float(meter["since_odometer"]) - self.start_odometer)
        since = dt_util.parse_datetime(meter["since"])
        day = str(meter["since_day"])

        def earlier(e: dict[str, Any]) -> bool:
            when = str(e.get("date") or "")
            if when != day:
                return when < day
            clock = e.get("time_end") or e.get("time_start")
            if clock and since:
                return bool(clock <= dt_util.as_local(since).strftime("%H:%M"))
            made = dt_util.parse_datetime(e.get("created") or "")
            return bool(made and since and made <= since)

        kwh = sum(e["kwh"] for e in self.counted() if e["kind"] == KIND_CHARGE and earlier(e))
        kwh += sum(v["kwh"] for d, v in self.data.get("home_daily", {}).items() if d < day)
        per_100 = _to_float(self.opt(CONF_EV_CONSUMPTION))
        ev: float | None = None
        if self.vehicle_type == TYPE_ELECTRIC:
            ev = km
        elif per_100 and per_100 > 0:
            ev = min(km, kwh / per_100 * 100)
        meter["before"] = {
            "km": round(km, 1),
            "ev_km": None if ev is None else round(ev, 1),
            "petrol_km": None if ev is None else round(km - ev, 1),
            "kwh": round(kwh, 2),
        }

    async def async_rebuild_meter(self, force: bool = False) -> bool:
        """The measured km from what the recorder kept: from the first reading it has, not only
        from the installation of this version. A store of another version of the rules (or
        force, the button) is rebuilt even when it came from the history before. True: rebuilt."""
        meter = self.data.get(kmmeter.KEY, {})
        current = meter.get("version") == kmmeter.VERSION and not force
        if not self._meter_on() or (current and meter.get("from_history") and "trips" in meter):
            return False
        found = self._meter_entities()
        start = datetime.combine(self.start_date, time.min, tzinfo=dt_util.get_default_time_zone())
        now = dt_util.now()
        samples: list[tuple[datetime, str, Any]] = []
        for key in ("odometer", "battery", "fuel"):
            if key == "fuel" and self.vehicle_type != TYPE_PHEV:
                continue
            if entity_id := found.get(key):
                high = 10_000_000 if key == "odometer" else 100
                samples += [
                    (t, key, v)
                    for t, v in await consumption.recorded(self.hass, entity_id, start, now)
                    if 0 <= v <= high
                ]
        if climate := found.get("climate"):
            samples += [
                (t, "climate", value not in ("off", STATE_UNAVAILABLE, STATE_UNKNOWN))
                for t, value in await consumption.recorded_states(self.hass, climate, start, now)
            ]
        for key, high in (("trip_km", 10_000), ("trip_min", 10_000), ("trip_l100", 100)):
            if entity_id := found.get(key):
                samples += [
                    (t, key, v)
                    for t, v in await consumption.recorded(self.hass, entity_id, start, now)
                    if 0 <= v <= high
                ]
        if motion := found.get("motion"):
            from . import parking  # noqa: PLC0415 - parking imports this module

            samples += [
                (t, "motion", parking.says_moving(motion, value))
                for t, value in await consumption.recorded_states(self.hass, motion, start, now)
                if value not in (STATE_UNAVAILABLE, STATE_UNKNOWN)
            ]
        if where := found.get("pos"):
            samples += [
                (t, "pos", v)
                for t, v in await consumption.recorded_positions(self.hass, where, start, now)
            ]
        if not any(k == "battery" for _t, k, _v in samples):
            return False
        # the old store's own litres do not count: the sizes are those of a car not yet known
        rebuilt = kmmeter.replay(samples, self._meter_sizes(measured={}))
        if "since" not in rebuilt:
            return False
        if current and "since" in meter and meter["since"] <= rebuilt["since"]:
            meter["from_history"] = True
            if "trips" not in meter:  # 0.5.1b2: the trips of what the recorder still has
                meter["trips"] = rebuilt.get("trips", [])
                return True
            return False
        if meter:  # a copy of what is replaced, and the days the recorder no longer has
            self.data[kmmeter.BACKUP] = deepcopy(meter)
            rebuilt = kmmeter.keep_older(meter, rebuilt)
        rebuilt["from_history"] = True
        self.data[kmmeter.KEY] = rebuilt
        self._freeze_before(rebuilt)
        return True

    async def async_rebuild_from_history(self, who: str) -> dict[str, Any]:
        """The button "Recalculate from history" (administrators): the measured km, petrol and
        standby again from everything the recorder kept. "rebuilt" False: no usable history."""
        if not self._meter_on() or "recorder" not in self.hass.config.components:
            return {"rebuilt": False, "since": None}
        changed = await self.async_rebuild_meter(force=True)
        since = self.data.get(kmmeter.KEY, {}).get("since_day") if changed else None
        if changed:
            self._save()
            self._notify()
        self.record_activity(who, "rebuild_meter", "ok" if changed else "none", str(since or "-"))
        return {"rebuilt": changed, "since": since}

    def _trip_place(self, position: list[float]) -> dict[str, Any] | None:
        """What the app may show of where a trip began or ended: a town's name, or that it was
        home. Home and the home places are never looked up anywhere."""
        from . import geocode  # noqa: PLC0415 - geocode imports this module

        lat, lon = position
        home = self.hass.config
        if (
            distance(lat, lon, home.latitude, home.longitude) or 0.0
        ) <= homeplaces.AT_PLACE_KM * 1000:
            return {"home": True, "country": home.country or ""}
        if own := homeplaces.near(self.data, lat, lon):
            return {"name": own["name"]}
        if not self.opt(CONF_CAR_ADDRESS):
            return None
        return geocode.locality(self, lat, lon)

    def measured_ev_share(self) -> float | None:
        """Electric share of the km (0–1) from the sensors, once they have seen enough km."""
        split = self.data.get("km_split") or {}
        ev, petrol = split.get("ev"), split.get("petrol")
        if ev and petrol:
            e, p = float(ev["last"] - ev["base"]), float(petrol["last"] - petrol["base"])
            return e / (e + p) if e + p >= MIN_SPLIT_KM else None
        one = ev or petrol
        if not one:
            return None
        since = self.km_driven() - float(one["base_km"])
        if since < MIN_SPLIT_KM:
            return None
        part = min(1.0, max(0.0, float(one["last"] - one["base"]) / since))
        return part if ev else 1.0 - part

    def _share_by_energy(self, km: float, liters: float, kwh: float) -> float | None:
        """A hybrid without km counters: the km the kWh are good for against those of the
        litres. None when something needed is not known."""
        electric = _to_float(self.opt(CONF_EV_CONSUMPTION))
        if not electric or electric <= 0:
            return None
        electric_km = kwh / electric * 100
        if liters < 0.5:  # no petrol burnt to speak of
            return min(1.0, electric_km / km)
        petrol = self.board_fuel()
        if not petrol:
            return None
        return electric_km / (electric_km + liters / petrol * 100)

    def reset_home(self, from_day: str | None, who: str) -> dict[str, float]:
        """Forget the home charging counted by the meter (all of it, or from one day on).

        For wrong counts, e.g. the washing machine's socket chosen by mistake. Charges entered by
        hand stay. The meter goes on from its present reading.
        """
        daily: dict[str, dict[str, float]] = self.data.get("home_daily", {})
        gone = {d: v for d, v in daily.items() if from_day is None or d >= from_day}
        if from_day is None:
            kwh, cost = self.data.get("home_kwh", 0.0), self.data.get("home_cost", 0.0)
        else:
            kwh = sum(v["kwh"] for v in gone.values())
            cost = sum(v["cost"] for v in gone.values())
        for point in self.data.get("history", []):
            if from_day is None:
                less_kwh, less_cost = point.get("home_kwh", 0.0), point.get("home_cost", 0.0)
            elif point["date"] >= from_day:
                until = [v for d, v in gone.items() if d <= point["date"]]
                less_kwh = sum(v["kwh"] for v in until)
                less_cost = sum(v["cost"] for v in until)
            else:
                continue
            point["home_kwh"] = round(max(0.0, point.get("home_kwh", 0.0) - less_kwh), 2)
            point["home_cost"] = round(max(0.0, point.get("home_cost", 0.0) - less_cost), 2)
            point["energy_cost"] = round(point["energy_cost"] - less_cost, 2)
            if "real_cost" in point:
                point["real_cost"] = round(max(0.0, point["real_cost"] - less_cost), 2)
            point["total_savings"] = round(point["total_savings"] + less_cost, 2)
        for day in gone:
            daily.pop(day)
        self.data["home_kwh"] = max(0.0, self.data.get("home_kwh", 0.0) - kwh)
        self.data["home_cost"] = max(0.0, self.data.get("home_cost", 0.0) - cost)
        removed = {"kwh": round(kwh, 2), "cost": round(cost, 2)}
        detail = f"{removed['kwh']:g} kWh, {removed['cost']:g} {self.currency}"
        self.record_activity(who, "reset_home", "ok", f"{from_day or '*'}: {detail}")
        self._save()
        self._notify()
        return removed

    # ------------------------------------------------------------- km / Passat
    def current_odometer(self) -> float | None:
        values = [self.data.get("last_odometer")]
        values += [e.get("odometer") for e in self.data["log"]]
        numbers = [float(v) for v in values if isinstance(v, (int, float)) and v > 0]
        return max(numbers) if numbers else None

    def km_driven(self) -> float:
        odo = self.current_odometer()
        if odo is None:
            return 0.0
        return max(0.0, odo - self.start_odometer)

    @property
    def ref_auto(self) -> bool:
        """The other car's fuel at the market price of each entry (0.5.7b1)."""
        return self.compare != COMPARE_NONE and self.opt(CONF_REF_PRICE_MODE) == PRICE_AUTO

    def _km_by_day(self, km: float) -> dict[str, float]:
        """The km driven up to the end of each day: from the drives, else from the daily totals."""
        book = self._book
        days = book.days if book else {}
        measured = sum(v["km"] for v in days.values())
        if measured > 0:
            result, done = {}, 0.0
            for day in sorted(days):
                done += days[day]["km"]
                result[day] = km * done / measured
            return result
        return {p["date"]: float(p["km"]) for p in self.data.get("history", [])}

    def _ref_events(self, km: float) -> tuple[list[tuple[float, float]], bool]:
        return self.prices.events(km, self._km_by_day(km))

    def _ref_cost_at(self, km: float, events: list[tuple[float, float]]) -> float:
        return cost_at(km, events, self.prices.hand() or self.ref_fuel_price, self.prices.per_km)

    def _ref_inputs(self) -> dict[str, Any]:
        """The options the reference cost is made of."""
        return {
            "price": self.opt(CONF_REF_FUEL_PRICE),
            "entity": self.opt(CONF_REF_FUEL_PRICE_ENTITY),
            "consumption": self._num(CONF_REF_CONSUMPTION),
        }

    def _accrue_reference(self) -> None:
        """Add the reference car's fuel cost for the new km at today's price."""
        if (price := self.ref_fuel_price) != self.data.get("ref_price"):
            first = "ref_price" not in self.data
            day = self.start_date if first else dt_util.now().date()
            self.data["ref_price"], self.data["ref_price_since"] = price, day.isoformat()
        km = self.km_driven()
        done = self.data.get("ref_km", 0.0)
        litres_per_km = self._num(CONF_REF_CONSUMPTION) / 100
        if km < done:  # correction (entry deleted or start odometer changed): each km as it was
            self.data["ref_km"] = km
            self.data["ref_cost"] = self.data.get("ref_cost", 0.0) * km / done
            return
        delta = km - done
        if delta > 0:
            self.data["ref_km"] = km
            self.data["ref_cost"] = (
                self.data.get("ref_cost", 0.0) + delta * litres_per_km * self.ref_fuel_price
            )

    @callback
    def async_options_changed(self) -> None:
        """What the options changed. The km already driven keep the price of their day, unless
        the new price is for the whole period (0.5.6b3); another option changes nothing."""
        old, new = self.data.get("ref_inputs"), self._ref_inputs()
        if old and old != new:
            every = self.opt(CONF_REF_PRICE_SCOPE) == "all" and (
                (old["price"], old["entity"]) != (new["price"], new["entity"])
            )
            used = new["consumption"]
            factor = used / old["consumption"] if old["consumption"] else None

            def again(km: float, cost: float) -> float:
                if every or factor is None:
                    return float(km * used / 100 * self.ref_fuel_price)
                return float(cost * factor)

            if every or new["consumption"] != old["consumption"]:
                self.data["ref_km"] = km = self.km_driven()
                self.data["ref_cost"] = again(km, self.data.get("ref_cost", 0.0))
                for point in self.data.get("history", []):
                    cost = again(point["km"], point["reference_cost"])
                    point["total_savings"] = round(
                        point["total_savings"] + cost - point["reference_cost"], 2
                    )
                    point["reference_cost"] = round(cost, 2)
            if every:
                self.data["ref_price_since"] = self.start_date.isoformat()
        self.data["ref_inputs"] = new
        self._accrue_reference()
        if self.ref_auto:
            self.prices.stamp_missing()
        self._save()
        self._notify()

    # ------------------------------------------------------------------- log
    def _add(self, item: dict[str, Any]) -> dict[str, Any]:
        item["id"] = uuid.uuid4().hex[:12]
        item.setdefault("date", dt_util.now().date().isoformat())
        item["created"] = dt_util.utcnow().isoformat()
        self.data["log"].append(item)
        self.data["log"].sort(key=lambda e: (e.get("date") or "", e["created"]))
        self._merge_names()
        self._accrue_reference()
        self._sync_levels()
        if self.ref_auto:
            self.prices.stamp(item)
        self._save()
        self._notify()
        return item

    def add_refuel(
        self,
        liters: float,
        total_cost: float,
        *,
        odometer: float | None = None,
        day: str | None = None,
        station: str | None = None,
        note: str | None = None,
        source: str = SOURCE_MANUAL,
        image: str | None = None,
        latitude: float | None = None,
        longitude: float | None = None,
        level_after: float | None = None,
        replace: str | None = None,
    ) -> dict[str, Any]:
        fields = {
            **_place(latitude, longitude),
            **({} if level_after is None else {"level_after": round(float(level_after), 1)}),
            "kind": KIND_REFUEL,
            "liters": round(float(liters), 2),
            "total_cost": round(float(total_cost), 2),
            "odometer": odometer,
            "date": day or dt_util.now().date().isoformat(),
            "station": station,
            "note": note,
            "source": source,
            "image": image,
        }
        if known := self._to_replace(replace, KIND_REFUEL):
            return self._merge(known, fields)
        return self._add(fields)

    def add_charge(
        self,
        kwh: float,
        total_cost: float | None = None,
        *,
        location: str = "public",
        odometer: float | None = None,
        day: str | None = None,
        station: str | None = None,
        note: str | None = None,
        source: str = SOURCE_MANUAL,
        image: str | None = None,
        latitude: float | None = None,
        longitude: float | None = None,
        confirm: bool = False,
        started: str | None = None,
        card: dict[str, Any] | None = None,
        estimate: dict[str, Any] | None = None,
        replace: str | None = None,
        separate: bool = False,
        session: dict[str, str] | None = None,
        place: str | None = None,
        icon: str | None = None,
    ) -> dict[str, Any]:
        day = day or dt_util.now().date().isoformat()
        paid = total_cost is not None  # an amount that was really paid, not our estimate
        named = None
        if source == SOURCE_AUTO and not station and location != LOCATION_HOME:
            station = named = self._named_near(latitude, longitude)
        used = self._card_fields(card or {}, station)
        blocked, by_card = 0.0, False
        if used:
            location = "public"
            if total_cost is None:
                entry = {**used, "kwh": float(kwh), "station": station}
                total_cost, blocked = cards.charge_cost(self.data, entry)
                by_card = paid = total_cost is not None
        unpriced = False
        if total_cost is None:
            if source == SOURCE_AUTO and location != LOCATION_HOME:
                total_cost, unpriced = 0.0, True  # never made up: it waits for the real one
            else:
                total_cost = float(kwh) * self.charge_price(location)
        fields: dict[str, Any] = {
            **_place(latitude, longitude),
            "kind": KIND_CHARGE,
            "kwh": round(float(kwh), 2),
            "total_cost": round(float(total_cost), 2),
            "location": location,
            "odometer": odometer,
            "date": day,
            "station": station,
            "note": note,
            "source": source,
            "image": image,
            **used,
        }
        if by_card:
            fields["card_cost"] = True
            fields["penalty"] = blocked
        if source != SOURCE_AUTO:
            fields["priced"] = paid
        if confirm:
            fields["confirm"] = True
        if named:
            fields["named_here"] = True
        if started:
            fields["start_date"] = started
        if estimate:
            fields.update(estimate)
            if location == LOCATION_HOME and not by_card:
                fields["price_source"] = "place" if place else "home"
        if place:
            fields["place"] = place
        if icon:
            fields["icon"] = icon
        if unpriced:
            fields["unpriced"] = True
        fields.update({k: v for k, v in (session or {}).items() if k in SESSION_FIELDS and v})
        if location != LOCATION_HOME and not fields.get("evse_id"):
            from . import points  # noqa: PLC0415 - points needs the tracker

            if chosen := points.used_now(self, latitude, longitude):
                fields["evse_id"] = chosen  # the point chosen at "Start and pay"
        if known := self._to_replace(replace, KIND_CHARGE):
            return self._merge(known, fields)
        if source != SOURCE_AUTO and not separate and (known := self._recognised(day, float(kwh))):
            return self._merge(known, fields)
        return self._add(fields)

    def known_receipt(self, read: dict[str, Any]) -> dict[str, Any] | None:
        """The entry a receipt already is: the same receipt number; without one, the same day,
        start, quantity and amount."""
        kind = read.get("kind")
        number = str(read.get("receipt_no") or "").upper()
        qty = read.get("liters" if kind == KIND_REFUEL else "kwh")
        log: list[dict[str, Any]] = self.data["log"]
        for e in reversed(log):
            if e.get("kind") != kind:
                continue
            if number and str(e.get("receipt_no") or "").upper() == number:
                return cast(dict[str, Any], e)
            if (
                (not number or not e.get("receipt_no"))
                and read.get("time_start")
                and e.get("source") != SOURCE_AUTO
            ):
                same = (
                    e.get("date") == read.get("date")
                    and e.get("time_start") == read["time_start"]
                    and qty
                    and abs(float(e.get("kwh") or e.get("liters") or 0) - float(qty)) < 0.01
                    and read.get("total_cost") is not None
                    and abs(float(e.get("total_cost") or 0) - float(read["total_cost"])) < 0.01
                )
                if same:
                    return cast(dict[str, Any], e)
        return None

    def _named_near(self, latitude: float | None, longitude: float | None) -> str | None:
        """The name given before to this place, where no source has a station."""
        if latitude is None or longitude is None:
            return None
        return next(
            (
                e["station"]
                for e in reversed(self.data["log"])
                if e.get("named_here")
                and e.get("station")
                and e.get("latitude") is not None
                and km((e["latitude"], e["longitude"]), latitude, longitude) <= 0.15
            ),
            None,
        )

    def ask_where(self, item_ids: list[str]) -> None:
        """No source has a station where these charges were: the app asks for its name."""
        asked = False
        for item in self.data["log"]:
            if item["id"] in item_ids and not item.get("station") and not item.get("ask_station"):
                item["ask_station"] = asked = True
        if asked:
            self._save()
            self._notify()

    def _card_fields(self, given: dict[str, Any], station: str | None) -> dict[str, Any]:
        """The card of a charge, with its network proposed from the station and AC unless said."""
        card = cards.by_id(self.data, given.get("card"))
        if card is None:
            return {}
        used = {k: v for k, v in given.items() if k in CARD_FIELDS and v is not None}
        used.setdefault("card_network", cards.OWN if cards.is_own(card, station) else cards.ROAMING)
        used.setdefault("current", cards.AC)
        return used

    def _price_by_card(self, item: dict[str, Any]) -> None:
        cost, blocked = cards.charge_cost(self.data, item)
        if cost is None:
            return
        item.update(total_cost=cost, penalty=blocked, card_cost=True, priced=True)
        item["location"] = "public"

    def _recognised(self, day: str, kwh: float) -> dict[str, Any] | None:
        """The automatically recognised charge that this one really is (same day, kWh ±10 %)."""
        found = [
            e
            for e in self.data["log"]
            if e["kind"] == KIND_CHARGE
            and e.get("source") == SOURCE_AUTO
            and day in (e.get("date"), e.get("start_date"))
            and _same_energy(e["kwh"], kwh)
        ]
        return min(found, key=lambda e: abs(e["kwh"] - kwh)) if found else None

    def _merge(self, item: dict[str, Any], fields: dict[str, Any]) -> dict[str, Any]:
        """The entry by hand (or from the receipt) takes the place of the estimate."""
        old_image = item.get("image")
        item.update({k: v for k, v in fields.items() if v is not None})
        item["merged"] = True
        for key in ESTIMATE_MARKS:
            item.pop(key, None)
        if old_image and old_image != item.get("image"):
            self._remove_image(old_image, keep_for=item["id"])
        self.data["log"].sort(key=lambda e: (e.get("date") or "", e["created"]))
        self._merge_names()
        self._accrue_reference()
        self._save()
        self._notify()
        return item

    def _to_replace(self, item_id: str | None, kind: str) -> dict[str, Any] | None:
        """The recognised entry that the person says the new one really is."""
        if not item_id:
            return None
        return next(
            (
                e
                for e in self.data["log"]
                if e["id"] == item_id and e["kind"] == kind and e.get("source") == SOURCE_AUTO
            ),
            None,
        )

    def manual_charge_since(self, since: str, days: tuple[str, ...], kwh: float) -> bool:
        return any(
            e["kind"] == KIND_CHARGE
            and e.get("source") != SOURCE_AUTO
            and e["created"] >= since
            and e.get("date") in days
            and _same_energy(e["kwh"], kwh)
            for e in self.data["log"]
        )

    def confirm_entry(self, item_id: str) -> bool:
        """ "That's fine" for a recognised charge. One without a cost needs its amount first."""
        item = next((e for e in self.data["log"] if e["id"] == item_id), None)
        if item is None or item.get("unpriced"):
            return False
        if item.pop("confirm", None):
            self._accrue_reference()
            self._save()
            self._notify()
        return True

    def take_reminders(self, today: str) -> list[dict[str, Any]]:
        """Recognised entries of an earlier day still to be confirmed, each one only once."""
        due = [
            e
            for e in self.data["log"]
            if e.get("confirm") and not e.get("reminded") and str(e.get("date") or "") < today
        ]
        for item in due:
            item["reminded"] = True
        if due:
            self.save()
        return due

    def last_paid_near(
        self, latitude: float, longitude: float, within: float
    ) -> dict[str, Any] | None:
        """The price per kWh of my last paid charge at that place."""
        for e in reversed(self.data["log"]):
            if (
                e["kind"] == KIND_CHARGE
                and e.get("location") != LOCATION_HOME
                and e.get("priced", e.get("source") != SOURCE_AUTO)
                and e.get("kwh")
                and e.get("total_cost")
                and e.get("latitude") is not None
                and not e.get("place_guess")
                and km((e["latitude"], e["longitude"]), latitude, longitude) <= within
            ):
                return {"price": round(e["total_cost"] / e["kwh"], 3), "station": e.get("station")}
        return None

    # ------------------------------------------------------- entered twice?
    def doubles(self) -> list[dict[str, Any]]:
        """Pairs of a recognised entry and one entered by hand (or from a receipt) that look like
        the same: on the same day with a like amount (or while the recognised one is still to be
        confirmed), or with exactly the same amount within a week. Nothing is changed here."""
        kept = {tuple(pair) for pair in self.data.get("kept_pairs", [])}
        found: list[dict[str, Any]] = []
        for auto in self.data["log"]:
            if auto.get("source") != SOURCE_AUTO:
                continue
            amount = _amount(auto)
            others = [
                e
                for e in self.data["log"]
                if e["kind"] == auto["kind"]
                and e.get("source") != SOURCE_AUTO
                and (e["id"], auto["id"]) not in kept
                and (auto["id"], e["id"]) not in kept
            ]
            days = {auto.get("date"), auto.get("start_date")} - {None}
            same = [
                e
                for e in others
                if e.get("date") in days
                and (auto.get("confirm") or _like(_amount(e), amount, DOUBLE_ALIKE))
            ]
            reason = "same_day"
            if not same and auto.get("location") != LOCATION_HOME:
                reason = "same_amount"
                same = [
                    e
                    for e in others
                    if round(_amount(e), 2) == round(amount, 2)
                    and _days_apart(e.get("date"), auto.get("date")) <= 7
                ]
            if not same:
                continue
            other = min(same, key=lambda e: abs(_amount(e) - amount))
            found.append(
                {
                    "auto": auto["id"],
                    "other": other["id"],
                    "reason": reason,
                    "kind": auto["kind"],
                    "date": auto.get("date"),
                    "amount": amount,
                    "cost": None if auto.get("unpriced") else auto.get("total_cost"),
                    "other_date": other.get("date"),
                    "other_amount": _amount(other),
                    "other_cost": other.get("total_cost"),
                    "other_station": other.get("station"),
                }
            )
        return found

    def settle_double(self, auto_id: str, other_id: str, merge: bool) -> bool:
        """The answer to "entered twice?": one entry (with the numbers entered), or both."""
        pair = next(
            (p for p in self.doubles() if p["auto"] == auto_id and p["other"] == other_id), None
        )
        if pair is None:
            return False
        if not merge:
            self.data.setdefault("kept_pairs", []).append([auto_id, other_id])
            self._save()
            self._notify()
            return True
        auto = next(e for e in self.data["log"] if e["id"] == auto_id)
        other = next(e for e in self.data["log"] if e["id"] == other_id)
        for key in ("station", "image", "start_date", "started_at", "ended_at"):
            if auto.get(key) and not other.get(key):
                other[key] = auto[key]
        other["merged"] = True
        return self.delete(auto_id)

    def update(self, item_id: str, fields: dict[str, Any]) -> dict[str, Any] | None:
        """Change an entry. Fields that do not fit its kind are ignored."""
        item: dict[str, Any] | None = next(
            (e for e in self.data["log"] if e["id"] == item_id), None
        )
        if item is None:
            return None
        allowed = set(EDITABLE_COMMON) | (
            set(EDITABLE_REFUEL) if item["kind"] == KIND_REFUEL else set(EDITABLE_CHARGE)
        )
        old_image = item.get("image")
        waited = item.pop("confirm", None)  # looked at and saved: nothing left to confirm
        if "total_cost" in fields and fields["total_cost"] is not None:
            if item.pop("unpriced", None):
                item["priced"] = True  # also when it was free
            if round(float(fields["total_cost"]), 2) != item.get("total_cost"):
                item.pop("price_source", None)
                item.pop("price", None)
        left = fields.get("location", LOCATION_HOME) != LOCATION_HOME and item.pop("place", None)
        if left and item.get("price_source") == "place":  # no longer at that home of mine
            item.pop("price_source")
            item.pop("price", None)
        renamed = "station" in fields and fields["station"] != item.get("station")
        if renamed:
            item.pop("place_rejected", None)
            if item.pop("place_guess", None):  # the guess was for the old name
                item.pop("latitude", None)
                item.pop("longitude", None)
        if "latitude" in fields:
            # a place set or confirmed by hand is no guess any more; an emptied one was wrong
            item.pop("place_guess", None)
            if fields["latitude"] is None:
                item.pop("latitude", None)
                item.pop("longitude", None)
                item["place_rejected"] = True
                self._answer_place(item, None)
            else:
                item.pop("place_rejected", None)
                self._answer_place(item, (fields["latitude"], fields["longitude"]))
        if (litre := fields.get(ATTR_REF_PRICE)) is not None:  # by hand: never written over
            item["ref_price"] = {"price": round(float(litre), 3), "basis": MANUAL}
        day_before = item.get("date")
        for key, value in fields.items():
            if key not in allowed:
                continue
            if key in ("liters", "kwh", "total_cost"):
                if value is None:
                    continue
                value = round(float(value), 2)
                if key == "total_cost" and value != item.get(key):
                    item["priced"] = True
            elif key == "date":
                value = parse_day(value) or item.get("date")
            elif key in ("latitude", "longitude"):
                if value is None:
                    continue
                value = round(float(value), 5)
            elif key in CARD_FIELDS or key == "icon":
                if value in (None, ""):
                    item.pop(key, None)
                    continue
            elif key == "level_after":
                if value is None:
                    item.pop(key, None)
                    continue
                value = round(float(value), 1)
            item[key] = value
        if self.ref_auto and item.get("date") != day_before:
            self.prices.moved(item)
        if item.get("station") and item.pop("ask_station", None):
            item["named_here"] = True  # known from now on, also for the next charge there
        if item["kind"] == KIND_CHARGE:
            if "total_cost" in fields:  # written by hand: it stays
                item.pop("card_cost", None)
                item.pop("penalty", None)
            elif not item.get("image") and (  # a receipt's amount wins
                set(fields) & set(CARD_FIELDS) or ("kwh" in fields and item.get("card_cost"))
            ):
                if item.get("card"):
                    item.update(self._card_fields(item, item.get("station")))
                    # what was really paid wins over what the card would have asked
                    paid = item.get("priced", item.get("source") != SOURCE_AUTO)
                    if item.get("card_cost") or not paid:
                        self._price_by_card(item)
                else:
                    item.pop("card_cost", None)
                    item.pop("penalty", None)
        if item.get("unpriced"):
            if item.get("card_cost"):  # the card says what it costs
                item.pop("unpriced")
            elif waited:
                item["confirm"] = True  # still no cost: still to be confirmed
        self.data["log"].sort(key=lambda e: (e.get("date") or "", e["created"]))
        self._merge_names()
        if old_image and old_image != item.get("image"):
            self._remove_image(old_image, keep_for=item_id)
        self._accrue_reference()
        self._save()
        self._notify()
        return item

    def set_guessed_place(self, item: dict[str, Any], latitude: float, longitude: float) -> None:
        """A position found by the station's name: the app asks whether it is the right place."""
        item.update(_place(latitude, longitude), place_guess=True)
        self._save()
        self._notify()

    def set_exact_place(self, item: dict[str, Any], latitude: float, longitude: float) -> None:
        """Where the station with the charge point's ID is: no guess, nothing to ask."""
        item.update(_place(latitude, longitude), evse_placed=True)
        item.pop("place_guess", None)
        item.pop("place_rejected", None)
        self._save()
        self._notify()

    def _answer_place(self, item: dict[str, Any], spot: tuple[Any, Any] | None) -> None:
        """A place set, confirmed or refused counts for the guesses of the same station too."""
        name = " ".join(str(item.get("station") or "").casefold().split())
        if not name:
            return
        self.data.setdefault("geocache", {})[name] = (
            None if spot is None else [round(float(v), 5) for v in spot]
        )
        for other in self.data["log"]:
            if (
                other is item
                or not other.get("place_guess")
                or other["kind"] != item["kind"]
                or " ".join(str(other.get("station") or "").casefold().split()) != name
            ):
                continue
            other.pop("place_guess")
            if spot is None:
                other.pop("latitude", None)
                other.pop("longitude", None)
                other["place_rejected"] = True
            else:
                other.update(_place(*spot))

    def _remove_image(self, media_id: str, keep_for: str | None = None) -> None:
        """Delete a photo, unless another entry still uses it."""
        if any(e.get("image") == media_id and e["id"] != keep_for for e in self.data["log"]):
            return
        self.hass.async_create_task(self._async_unlink(media_id))

    async def _async_unlink(self, media_id: str) -> None:
        def _job() -> None:
            if (path := image_path(self.hass, media_id)) is not None:
                _unlink(path)

        await self.hass.async_add_executor_job(_job)

    def delete(self, item_id: str) -> bool:
        item = next((e for e in self.data["log"] if e["id"] == item_id), None)
        if item is None:
            return False
        self.data["log"] = [e for e in self.data["log"] if e["id"] != item_id]
        if item.get("image"):
            self._remove_image(item["image"])
        self._accrue_reference()
        self._save()
        self._notify()
        return True

    # --------------------------------------------------------------- summary
    def counted(self) -> list[dict[str, Any]]:
        """The entries that count: not those recognised without a cost and not yet confirmed."""
        return [e for e in self.data["log"] if not e.get("unpriced")]

    def summary(self, today: date | None = None) -> Summary:
        today = today or dt_util.now().date()
        log = self.counted()
        refuels = [e for e in log if e["kind"] == KIND_REFUEL]
        charges = [e for e in log if e["kind"] == KIND_CHARGE]

        days = max(0, (today - self.start_date).days)
        km = self.km_driven()

        fuel_liters = sum(e["liters"] for e in refuels)
        fuel_cost = sum(e["total_cost"] for e in refuels)
        home_kwh = self.data.get("home_kwh", 0.0)
        el_kwh = sum(e["kwh"] for e in charges) + home_kwh
        el_cost = sum(e["total_cost"] for e in charges) + self.data.get("home_cost", 0.0)
        energy_cost = fuel_cost + el_cost
        ref_cost = self.data.get("ref_cost", 0.0)

        new_keys = (CONF_NEW_TAX, CONF_NEW_INSURANCE, CONF_NEW_MAINTENANCE, CONF_NEW_DEPRECIATION)
        ref_keys = (CONF_REF_TAX, CONF_REF_INSURANCE, CONF_REF_MAINTENANCE, CONF_REF_REPAIRS)
        new_fixed = sum(self._num(k) for k in new_keys)  # empty optional values count as 0
        ref_fixed = sum(self._num(k) for k in ref_keys)
        mode = self.compare
        # a reference car without fixed costs of its own: only the energy is compared
        compare_fixed = mode == COMPARE_OLD or (mode == COMPARE_REF and ref_fixed > 0)
        fixed_savings = (ref_fixed - new_fixed) * days / 365 if compare_fixed else 0.0
        card_fees = cards.fees(self.data, self.start_date, today)

        levels = self.levels()
        anchors, rises = self.data.get("anchors", {}), self.data.get("rises", {})
        kept = {k: (anchors.get(k) or {}).get("before") for k in ("fuel", "battery")}
        fuel, electricity = consumption.split(
            log,
            self.vehicle_type,
            consumption.Source(
                capacity=self._num(CONF_TANK_CAPACITY),
                level=self._settled_fuel(levels["fuel"]),
                anchor=anchors.get("fuel"),
                rises=rises.get("fuel", []),
                board=self.board_fuel(),
                price=self.ref_fuel_price,
                frozen=kept["fuel"],
                noise=kmmeter.FUEL_STEP,
            ),
            consumption.Source(
                capacity=self._num(CONF_BATTERY_CAPACITY),
                level=levels["battery"],
                anchor=anchors.get("battery"),
                rises=rises.get("battery", []),
                board=self.data.get("board", {}).get("electric"),
                price=self.electricity_price,
                efficiency=self.efficiency,
                extra=home_kwh,
                extra_cost=self.data.get("home_cost", 0.0),
                extra_by_day=self.data.get("home_daily", {}),
                frozen=kept["battery"],
            ),
            start=self.start_date.isoformat(),
            today=dt_util.now().date().isoformat(),
            km=km,
            start_odometer=self.start_odometer,
            odometer=self.current_odometer(),
        )
        meter = self.data.get(kmmeter.KEY, {}) if self._meter_on() else {}
        book = ledger.build(
            log,
            meter,
            fuel,
            electricity,
            efficiency=self.efficiency,
            home_daily=self.data.get("home_daily", {}),
            home=(home_kwh, self.data.get("home_cost", 0.0)),
            today=dt_util.now().date().isoformat(),
            rises=rises,
            begun=self.start_date.isoformat(),
            tank=self._num(CONF_TANK_CAPACITY),
            battery=self._num(CONF_BATTERY_CAPACITY),
            board=None if self.vehicle_type == TYPE_ELECTRIC else self.board_fuel(),
            km=km,
        )
        self._book = book
        self._say_check(book)
        real_cost = book.real_cost
        home_entries = sum(e["kwh"] for e in charges if e.get("location") == LOCATION_HOME)
        self._keep_before(fuel, electricity)

        # compared with the old car: what the km used, not what is still in the tank
        approximate = False
        if self.ref_auto:
            self._book = book
            events, approximate = self._ref_events(km)
            ref_cost = self._ref_cost_at(km, events)
        energy_savings = ref_cost - real_cost
        total_savings = energy_savings + fixed_savings - card_fees
        if mode == COMPARE_OLD:
            investment = (
                self._num(CONF_PURCHASE_PRICE)
                + self._num(CONF_EXTRA_INVESTMENT)
                - self._num(CONF_OLD_CAR_SALE_PRICE)
            )
        else:  # nothing to recover, unless a purchase is given against the reference car
            investment = self._num(CONF_REF_PURCHASE) if mode == COMPARE_REF else 0.0
        if mode == COMPARE_NONE:
            ref_cost = energy_savings = total_savings = 0.0
        amortization = total_savings / investment * 100 if investment > 0 else None

        break_even: date | None = None
        per_month: float | None = None
        if days >= MIN_DAYS_FOR_FORECAST:
            per_day = total_savings / days
            per_month = per_day * 30.44
            remaining = investment - total_savings
            if investment > 0 and remaining <= 0:
                break_even = today
            elif investment > 0 and per_day > 0:
                days_left = remaining / per_day
                if days_left < 365 * 100:
                    break_even = today + timedelta(days=round(days_left))

        # Electric share of the km: from the km sensors, else measured from the car's readings
        # (kmmeter.py), else estimated from the energy.
        kind = self.vehicle_type
        share: float | None = None
        measured = False
        meter = self._meter_split(km, today, book) if kind != TYPE_COMBUSTION else {}
        if kind != TYPE_COMBUSTION:
            share = self.measured_ev_share()
            if share is None and meter.get("share") is not None:
                share = meter["share"]
            measured = share is not None
            if share is None and kind == TYPE_ELECTRIC:
                share = 1.0
            if share is None and km >= 1:
                share = self._share_by_energy(km, book.fuel.used, book.electricity.used)
        if book.check:  # no date is promised on an account that is to be checked
            break_even = None
        ev_km = None if share is None else km * share
        if share is not None and meter.get("fields"):
            # "since always" tells the same km as the box: with km sensors, theirs
            every = meter["fields"]["km_periods"]["all"]
            if self.measured_ev_share() is not None:
                every["ev_km"], every["petrol_km"] = round(km * share, 1), round(km - km * share, 1)
                every["other_km"] = 0.0
            every["ev_pct"] = round(share * 100)
        petrol_km: float | None = km
        if kind != TYPE_COMBUSTION:
            petrol_km = None if ev_km is None else km - ev_km
        # With an estimated share the electric figures would only repeat the configured consumption.
        real_ev_km = ev_km if measured or kind == TYPE_ELECTRIC else None

        def per100(cost: float) -> float | None:
            return cost / km * 100 if km >= 1 else None

        def per100_of(value: float, distance: float | None) -> float | None:
            if distance is None or distance < MIN_SPLIT_KM:
                return None
            return _round(value / distance * 100)

        return Summary(
            days=days,
            km_driven=round(km, 1),
            fuel_liters=round(fuel_liters, 2),
            fuel_cost=round(fuel_cost, 2),
            electricity_kwh=round(el_kwh, 2),
            electricity_cost=round(el_cost, 2),
            home_kwh=round(home_kwh, 2),
            energy_cost=round(energy_cost, 2),
            cost_per_100km=_round(per100(real_cost)),
            avg_fuel_consumption=_round(book.fuel.used / km * 100 if km >= 50 else None),
            reference_cost=round(ref_cost, 2),
            reference_cost_per_100km=_round(per100(ref_cost)),
            energy_savings=round(energy_savings, 2),
            fixed_cost_savings=round(fixed_savings, 2),
            card_fees=card_fees,
            total_savings=round(total_savings, 2),
            investment=round(investment, 2),
            amortization=_round(amortization),
            break_even_date=break_even,
            savings_per_month=_round(per_month),
            vehicle_type=kind,
            ev_share_pct=None if share is None else round(share * 100, 1),
            ev_share_measured=measured,
            ev_km=_round(ev_km, 1),
            petrol_km=_round(petrol_km, 1),
            petrol_consumption=per100_of(book.fuel.used, petrol_km),
            fuel_cost_per_100km=per100_of(book.fuel.cost, petrol_km),
            electricity_cost_per_100km=per100_of(book.electricity.cost, real_ev_km),
            real_cost=real_cost,
            fuel_used_l=round(book.fuel.used, 2),
            fuel_used_cost=round(book.fuel.cost, 2),
            electricity_used_kwh=round(book.electricity.used, 2),
            electricity_used_cost=round(book.electricity.cost, 2),
            fuel_basis=fuel.basis,
            fuel_board=_round(self.board_fuel()),
            fuel_board_trips=not self.data.get("board", {}).get("fuel")
            and bool(self.data.get("trips")),
            electricity_basis=electricity.basis,
            fuel_since=fuel.since,
            fuel_before_l=_round(fuel.before),
            fuel_before_km=_round(fuel.before_km, 0),
            fuel_before_basis=fuel.before_basis,
            electricity_since=electricity.since,
            electricity_before_kwh=_round(electricity.before),
            electricity_before_km=_round(electricity.before_km, 0),
            electricity_before_basis=electricity.before_basis,
            tank_liters=_round(book.fuel.stored, 1),
            tank_value=book.fuel.stored_value,
            tank_estimated=book.fuel.estimated,
            account_check=book.check,
            **self._price_facts(km, ref_cost, approximate),
            fuel_unassigned_l=round(book.fuel.unassigned, 2),
            ref_fuel_price=None if mode == COMPARE_NONE else self.ref_fuel_price,
            ref_fuel_price_since=None if mode == COMPARE_NONE else self.data.get("ref_price_since"),
            fixed_not_included=mode == COMPARE_OLD
            and not (self._num(CONF_REF_INSURANCE) or self._num(CONF_REF_MAINTENANCE)),
            battery_kwh=_round(book.electricity.stored, 1),
            battery_value=book.electricity.stored_value,
            home_total_kwh=round(home_kwh + home_entries, 2),
            tank_delivered_l=_round(fuel.delivered),
            battery_delivered_kwh=_round(electricity.delivered),
            # one electric consumption in the app: the measured one when there are the readings
            **{
                "electric_consumption": per100_of(book.electricity.used, real_ev_km),
                **meter.get("fields", {}),
            },
        )

    def _keep_before(self, fuel: consumption.Energy, electricity: consumption.Energy) -> None:
        """The average the km before the first reading of the level were estimated with, kept
        the first time (0.5.0rc3: the board's average of today moved that estimate every day)."""
        anchors = self.data.get("anchors", {})
        for key, made in (("fuel", fuel), ("battery", electricity)):
            anchor = anchors.get(key)
            if not anchor or "before" in anchor or not made.before_rate:
                continue
            if made.before_basis == consumption.BEFORE_BOARD:
                anchor["before"] = {"board": round(made.before_rate, 3)}
            elif made.before_basis == consumption.BEFORE_AVERAGE:
                anchor["before"] = {"per_100": round(made.before_rate, 3)}
            else:
                continue
            self._save()

    def _meter_split(self, km: float, today: date, book: ledger.Book) -> dict[str, Any]:
        """The km measured from the car's readings, with those before as estimated once.
        {"share": electric part of all the km, "fields": for the Summary}; {} without readings."""
        meter = self.data.get(kmmeter.KEY, {})
        measured = kmmeter.totals(meter) if self._meter_on() else None
        if measured is None:
            return {}
        before = meter.get("before") or {}
        ev, petrol = measured["ev_km"], measured["petrol_km"]
        known = ev + petrol
        part = ev / known if known > 0 else 1.0
        # the km since the last settled reading go as the others
        rest = max(0.0, km - float(before.get("km") or 0.0) - known)
        all_ev = ev + rest * part
        all_petrol = petrol + rest * (1 - part)
        share = None
        if before.get("ev_km") is not None and km >= 1:
            share = min(1.0, (float(before["ev_km"]) + all_ev) / km)
        elif not before.get("km") and km >= 1:
            share = min(1.0, all_ev / km)
        week = kmmeter.in_days(meter, (today - timedelta(days=6)).isoformat(), today.isoformat())
        month = kmmeter.in_days(meter, today.replace(day=1).isoformat(), today.isoformat())
        # the km before the first reading belong to their month too (0.5.0rc9): by the days of
        # that time that fall in this month
        month_start = today.replace(day=1)
        since_day = date.fromisoformat(str(meter["since_day"]))
        if before.get("ev_km") is not None and since_day >= month_start:
            first = min(self.start_date, since_day)
            span = (since_day - first).days + 1
            inside = (since_day - max(first, month_start)).days + 1
            part_in = min(1.0, max(0, inside) / span)
            month["ev_km"] += float(before["ev_km"]) * part_in
            month["petrol_km"] += float(before["petrol_km"] or 0.0) * part_in

        book_before_l = sum(v["l"] for d, v in book.days.items() if d < str(meter["since_day"]))

        def per(value: float, distance: float) -> float | None:
            return _round(value / distance * 100) if distance >= 10 else None

        ev100 = _ev_per100(measured["kwh"], ev)

        def period(first: date) -> dict[str, Any]:
            """The days of a period from the account (0.5.6b3), and apart the estimate of the
            km before the first reading that fall in it. What is neither electric nor petrol
            is said: "unassigned"."""
            values = book.between(first.isoformat(), today.isoformat())
            ev_km, pe_km = values["ev_km"], values["petrol_km"]
            out: dict[str, Any] = {
                "from": first.isoformat(),
                "ev_km": round(ev_km, 1),
                "petrol_km": round(pe_km, 1),
                "other_km": round(max(0.0, values["km"] - ev_km - pe_km), 1),
                "ev_pct": round(ev_km / (ev_km + pe_km) * 100) if ev_km + pe_km >= 1 else None,
                "kwh": round(values["kwh"] + values["clim_kwh"] + values["idle_kwh"], 2),
                "l": round(values["l"], 2),
                "cost": round(values["cost"], 2),
                "est_ev_km": 0.0,
                "est_petrol_km": 0.0,
            }
            if before.get("ev_km") is not None:
                start_day = min(self.start_date, since_day)
                span = (since_day - start_day).days + 1
                inside = (since_day - max(start_day, first)).days + 1
                part_in = min(1.0, max(0, inside) / span) if since_day >= first else 0.0
                out["est_ev_km"] = round(float(before["ev_km"]) * part_in, 1)
                out["est_petrol_km"] = round(float(before["petrol_km"] or 0.0) * part_in, 1)
            return out

        monday = today - timedelta(days=today.weekday())
        # "since always" is the cost box: the same km, litres, kWh and money
        total_ev = float(before.get("ev_km") or 0.0) + all_ev
        total_petrol = float(before.get("petrol_km") or 0.0) + all_petrol
        since_always = {
            "from": min(self.start_date, since_day).isoformat(),
            "km": round(km, 1),
            "ev_km": round(total_ev, 1),
            "petrol_km": round(total_petrol, 1),
            "other_km": round(max(0.0, km - total_ev - total_petrol), 1),
            "ev_pct": round(total_ev / (total_ev + total_petrol) * 100)
            if total_ev + total_petrol >= 1
            else None,
            "kwh": round(book.electricity.used, 2),
            "l": round(book.fuel.used, 2),
            "cost": book.real_cost,
            # of these km, those estimated from before the first reading
            "est_ev_km": float(before.get("ev_km") or 0.0),
            "est_petrol_km": float(before.get("petrol_km") or 0.0),
            "est_included": True,
        }
        periods = {
            "week": period(monday),
            "month": period(month_start),
            "all": since_always,
        }
        trips = ledger.trips(book, place=self._trip_place)

        return {
            "share": share,
            "fields": {
                "km_measured_since": measured["since"],
                "ev_km_measured": round(all_ev, 1),
                "petrol_km_measured": round(all_petrol, 1),
                "before_km": before.get("km"),
                "before_ev_km": before.get("ev_km"),
                "before_petrol_km": before.get("petrol_km"),
                "ev_kwh_100_measured": ev100,
                "electric_consumption": ev100,
                "petrol_l_100_measured": per(book.fuel.used - float(book_before_l), petrol),
                "idle_kwh": round(measured["idle_kwh"], 2),
                "climate_kwh": round(measured["climate_kwh"], 2),
                "idle_week_kwh": round(week["idle_kwh"], 2),
                "climate_week_kwh": round(week["climate_kwh"], 2),
                "idle_week_cost": round(week["idle_kwh"] * self.electricity_price, 2),
                "month_ev_km": round(month["ev_km"], 1),
                "month_petrol_km": round(month["petrol_km"], 1),
                "km_periods": periods,
                "trips": trips,
            },
        }

    def _price_facts(self, km: float, cost: float, approximate: bool) -> dict[str, Any]:
        if not self.ref_auto:
            return {}
        litres = km * self.prices.per_km
        auto, hand = self.prices.counts()
        return {
            "ref_price_auto": True,
            "ref_price_avg": round(cost / litres, 3) if litres > 0 else None,
            "ref_auto_count": auto,
            "ref_hand_count": hand,
            "ref_price_approx": approximate,
            "ref_key_missing": self.prices.key_missing(),
            "ref_fuel": str(self.opt(CONF_REF_FUEL) or "diesel"),
        }

    def _say_check(self, book: ledger.Book) -> None:
        """A warning with the values, once each time what is wrong changes."""
        if book.check and book.check != self._checked:
            _LOGGER.warning(
                "%s: account to be checked (%s): worked out %s; tank %s L, level %s L, "
                "board %s L/100 km. The levels of the car are used instead",
                self.entry.title,
                ", ".join(book.check),
                book.worked_out,
                self._num(CONF_TANK_CAPACITY),
                _round(book.fuel.stored, 1),
                self.board_fuel(),
            )
        self._checked = book.check

    def _merge_names(self) -> None:
        """One spelling for a place; that of a place of my own wins."""
        names.merge(self.data["log"], [p["name"] for p in homeplaces.held(self.data)])

    def recent(self, limit: int = 50) -> list[dict[str, Any]]:
        return list(reversed(self.data["log"]))[:limit]

    # --------------------------------------------------------------- history
    def _point(self, day: date) -> dict[str, Any]:
        s = self.summary(day)
        reference, savings = s.reference_cost, s.total_savings
        if s.ref_price_auto:  # kept at the fixed price, priced again when read
            reference = round(self.data.get("ref_cost", 0.0), 2)
            savings = round(savings + reference - s.reference_cost, 2)
        return {
            "date": day.isoformat(),
            "km": s.km_driven,
            "energy_cost": s.energy_cost,
            "real_cost": s.real_cost,
            "reference_cost": reference,
            "total_savings": savings,
            "home_kwh": s.home_kwh,
            "home_cost": round(self.data.get("home_cost", 0.0), 2),
        }

    def snapshot(self, day: date | None = None) -> dict[str, Any]:
        """Store (or replace) the totals of one day; at most one point per day."""
        today = dt_util.now().date()
        point = self._point(day or today)
        history = [p for p in self.data.setdefault("history", []) if p["date"] != point["date"]]
        history.append(point)
        history.sort(key=lambda p: p["date"])
        limit = (today - timedelta(days=HISTORY_MAX_DAYS)).isoformat()
        self.data["history"] = [p for p in history if p["date"] >= limit]
        return point

    def _real_points(
        self, daily: list[dict[str, Any]], days: dict[str, dict[str, float]]
    ) -> list[dict[str, Any]]:
        """The past with the true cost of each day (0.5.6b3): no average of today's. `days`:
        of the account, empty without the drives, then the points are kept as saved."""
        result = []
        for point in daily:
            counted = point.get("real_cost", point["energy_cost"])
            real = counted
            if days:
                real = sum(v["cost"] for d, v in days.items() if d <= point["date"])
            result.append(
                {
                    **point,
                    "real_cost": round(real, 2),
                    "total_savings": round(point["total_savings"] + counted - real, 2),
                }
            )
        return result

    def history(self, months: int = 0) -> dict[str, Any]:
        """Monthly aggregates from the log plus the daily series.

        months=0 means everything. The daily series ends with a live point for
        today, which is not stored.
        """
        today = dt_util.now().date()
        live = self._point(today)
        daily = [p for p in self.data.get("history", []) if p["date"] != live["date"]]
        daily.append(live)
        book = self._book
        days = book.days if any(v["km"] > 0 for v in book.days.values()) else {}
        daily = self._real_points(daily, days)
        if self.ref_auto:
            events, _ = self._ref_events(live["km"])
            for point in daily:
                cost = round(self._ref_cost_at(point["km"], events), 2)
                savings = point["total_savings"] + cost - point["reference_cost"]
                point["total_savings"] = round(savings, 2)
                point["reference_cost"] = cost

        buckets: dict[str, dict[str, float]] = {}

        def bucket(day: str) -> dict[str, float]:
            return buckets.setdefault(
                day[:7],
                {
                    "fuel_cost": 0.0,
                    "fuel_liters": 0.0,
                    "public_cost": 0.0,
                    "public_kwh": 0.0,
                    "home_cost": 0.0,
                    "home_kwh": 0.0,
                },
            )

        for e in self.counted():
            b = bucket(e.get("date") or today.isoformat())
            if e["kind"] == KIND_REFUEL:
                b["fuel_cost"] += e["total_cost"]
                b["fuel_liters"] += e["liters"]
            elif e.get("location") == LOCATION_HOME:
                b["home_cost"] += e["total_cost"]
                b["home_kwh"] += e["kwh"]
            else:
                b["public_cost"] += e["total_cost"]
                b["public_kwh"] += e["kwh"]
        for day, v in self.data.get("home_daily", {}).items():
            b = bucket(day)
            b["home_cost"] += v["cost"]
            b["home_kwh"] += v["kwh"]
        card_rows = cards.statistics(self.data, today)
        fees: dict[str, float] = {}
        for item in card_rows:
            if item["fee"]:
                fees[item["month"]] = fees.get(item["month"], 0.0) + item["fee"]
                bucket(item["month"] + "-01")
        bucket(today.isoformat())

        first = min(min(buckets), daily[0]["date"][:7])
        names = _month_range(first, today.isoformat()[:7])
        if months > 0:
            names = names[-months:]

        out: list[dict[str, Any]] = []
        for name in names:
            b = bucket(name + "-01")
            before = [p for p in daily if p["date"][:7] < name]
            upto = [p for p in daily if p["date"][:7] <= name]
            ref_start = before[-1]["reference_cost"] if before else 0.0
            ref_end = upto[-1]["reference_cost"] if upto else 0.0
            energy = b["fuel_cost"] + b["public_cost"] + b["home_cost"]
            fee = fees.get(name, 0.0)
            real_start = before[-1]["real_cost"] if before else 0.0
            real_end = upto[-1]["real_cost"] if upto else 0.0
            out.append(
                {
                    "month": name,
                    **{k: round(v, 2) for k, v in b.items()},
                    "energy_cost": round(energy, 2),
                    "real_cost": round(
                        book.between(f"{name}-01", f"{name}-31")["cost"]
                        if days
                        else max(0.0, real_end - real_start),
                        2,
                    ),
                    "card_fee": round(fee, 2),
                    "reference_cost": round(max(0.0, ref_end - ref_start), 2),
                }
            )
        if months > 0 and out:
            start = out[0]["month"] + "-01"
            daily = [p for p in daily if p["date"] >= start]
        home_daily = [
            {"date": day, "kwh": round(v["kwh"], 2), "cost": round(v["cost"], 2)}
            for day, v in sorted(self.data.get("home_daily", {}).items())
            if months <= 0 or not out or day >= out[0]["month"] + "-01"
        ]
        return {
            "months": out,
            "day_costs": [
                {"date": d, "km": round(v["km"], 1), "cost": round(v["cost"], 2)}
                for d, v in sorted(days.items())
                if months <= 0 or not out or d >= out[0]["month"] + "-01"
            ],
            "daily": daily,
            "home_daily": home_daily,
            "cards": [r for r in card_rows if not out or r["month"] >= out[0]["month"]],
            "investment": self.summary(today).investment,
            # 0.5.0rc3: electric and petrol km, kWh, L and "Climate and stops" measured each day
            "km_days": [
                d
                for d in (ledger.by_day(book) if days else [])
                if months <= 0 or not out or d["date"] >= out[0]["month"] + "-01"
            ],
        }


# what says that an entry is only recognised from the car, gone once the real one is there
ESTIMATE_MARKS = ("confirm", "unpriced", "estimated", "price_source", "price", "reminded")
# what a receipt says about the session: its time and the charge point's ID
SESSION_FIELDS = ("time_start", "time_end", "evse_id", "receipt_no", "receipt_read")
# two amounts this close on one day are asked about
DOUBLE_ALIKE = 0.25

EDITABLE_COMMON = (
    "total_cost",
    "odometer",
    "date",
    "station",
    "note",
    "image",
    "latitude",
    "longitude",
)
EDITABLE_REFUEL = ("liters", "level_after")
EDITABLE_CHARGE = ("kwh", "location", "icon", *SESSION_FIELDS, *CARD_FIELDS)


def _anchor(
    entity_id: str, level: float, odometer: float | None, when: datetime, home_kwh: float | None
) -> dict[str, Any]:
    """The starting point of the measured consumption."""
    return {
        "entity": entity_id,
        "level": level,
        "odometer": odometer,
        "date": when.date().isoformat(),
        "at": dt_util.as_utc(when).isoformat(),
        "home_kwh": home_kwh,
    }


def _plausible(per_100_km: float) -> bool:
    return 0.5 <= per_100_km <= 60


def _ev_per100(kwh: float, ev_km: float) -> float | None:
    """The one electric consumption (0.5 rc 7): the kWh of the driving over the electric km. The
    climate and the stops are not in it. None ("dati ancora pochi") with fewer than 30 km, or a
    value out of 12–60 kWh/100 km."""
    if ev_km < 30:
        return None
    value = kwh / ev_km * 100
    return _round(value) if 12 <= value <= 60 else None


def _same_energy(a: float, b: float) -> bool:
    return abs(a - b) <= 0.10 * max(a, b) + 1e-9


def _amount(entry: dict[str, Any]) -> float:
    return float(entry.get("liters" if entry["kind"] == KIND_REFUEL else "kwh") or 0)


def _like(a: float, b: float, part: float) -> bool:
    return abs(a - b) <= part * max(a, b) + 1e-9


def _days_apart(a: str | None, b: str | None) -> int:
    first, second = dt_util.parse_date(a or ""), dt_util.parse_date(b or "")
    return 9999 if first is None or second is None else abs((first - second).days)


def _place(latitude: float | None, longitude: float | None) -> dict[str, float]:
    if latitude is None or longitude is None:
        return {}
    return {"latitude": round(float(latitude), 5), "longitude": round(float(longitude), 5)}


def _unlink(path: Path) -> None:
    try:
        path.unlink(missing_ok=True)
    except OSError as err:
        _LOGGER.warning("Could not delete %s: %s", path, err)


def _delete_orphans(folder: Path, hass: HomeAssistant, wanted: list[Any], cutoff: float) -> None:
    """In an executor job: the files in use are looked up here, where the disk may be touched."""
    used = {p for p in (image_path(hass, media_id) for media_id in wanted) if p is not None}
    if not folder.is_dir():
        return
    for path in folder.iterdir():
        try:
            if path.is_file() and path.resolve() not in used and path.stat().st_mtime < cutoff:
                _unlink(path)
        except OSError as err:
            _LOGGER.warning("Could not check %s: %s", path, err)


def _month_range(first: str, last: str) -> list[str]:
    y, m = int(first[:4]), int(first[5:7])
    ly, lm = int(last[:4]), int(last[5:7])
    names = []
    while (y, m) <= (ly, lm):
        names.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return names


def _round(value: float | None, digits: int = 2) -> float | None:
    return None if value is None else round(value, digits)


def parse_day(value: Any) -> str | None:
    """Normalise a date/datetime/string to ISO date."""
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    parsed = dt_util.parse_date(str(value)[:10])
    return parsed.isoformat() if parsed else None


__all__ = ["CarCostTracker", "LOCATION_HOME", "Summary", "parse_day"]
