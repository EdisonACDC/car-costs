"""The price of the other car's fuel, from the market (0.5.7b1).

Only with the option on "automatic": every refuel and every charge keeps in `ref_price` what a
litre of the other car's fuel cost then and there, the median of the stations around. The other
car's cost is made from these entries and the km between them, never from a running total, so
correcting one entry changes only its km. The sources give the prices of now: an entry that is
not of now never gets one, and a price written by hand on an entry is never written over.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from statistics import median
from typing import Any

from homeassistant.util import dt as dt_util

from . import sources, vehicle
from .const import (
    CONF_REF_CONSUMPTION,
    CONF_REF_FUEL,
    CONF_REF_FUEL_PRICE,
    CONF_REF_FUEL_PRICE_ENTITY,
    CONF_TANKERKOENIG_KEY,
    DOMAIN,
)
from .sources.base import km
from .sources.countries import country_of

_LOGGER = logging.getLogger(__name__)

RADII = (10, 25)
ENOUGH = 3  # stations with a price, else the wider circle
FRESH = timedelta(hours=48)  # older data is not counted
RETRY = timedelta(hours=24)  # after this the price is not the one of that moment any more
RECENT = timedelta(days=14)  # the last price of the same country still stands in
LOW, HIGH = 0.3, 4.0  # per litre or kg: anything else is a mistake of the source
AWAY = 0.35  # this far from the median of the others, too
GRADES = {"diesel": ("diesel",), "petrol": ("e5", "e10"), "lpg": ("lpg",), "cng": ("cng",)}
MARKET, LAST, SENSOR, FIXED, MANUAL = "market", "last", "sensor", "fixed", "manual"
AUTOMATIC = (MARKET, LAST, SENSOR)


def _moment(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    if parsed := dt_util.parse_datetime(value):
        return dt_util.as_utc(parsed)
    day = dt_util.parse_date(value)
    return dt_util.as_utc(dt_util.start_of_local_day(day)) if day else None


def _known_at(value: Any) -> datetime | None:
    """A time with no hour is a day's data (MIMIT: the day of the file): it counts to its end."""
    at = _moment(value)
    if at and isinstance(value, str) and (value[10:11] == "" or value[11:19] == "00:00:00"):
        at += timedelta(days=1)
    return at


def station_median(
    items: list[dict[str, Any]], fuel: str, country: str | None, currency: str, now: datetime
) -> tuple[float, int, list[dict[str, Any]]] | None:
    """(median, stations, their items): possible and recent prices only, never the cheapest."""
    found: list[tuple[float, dict[str, Any]]] = []
    for item in items:
        if country and item.get("country") not in (None, country):
            continue  # near a border: the prices of the country the car is in
        if (item.get("currency") or "EUR") != currency:
            continue
        prices = item.get("prices") or {}
        value = next((prices[g] for g in GRADES.get(fuel, ()) if prices.get(g)), None)
        at = _known_at(item.get("price_at"))
        if value is None or not LOW <= value <= HIGH or at is None or now - at > FRESH:
            continue
        found.append((float(value), item))
    if not found:
        return None
    middle = median(v for v, _ in found)
    kept = [(v, i) for v, i in found if abs(v - middle) <= AWAY * middle]
    return round(median(v for v, _ in kept), 3), len(kept), [i for _, i in kept]


async def market(tracker: Any, lat: float, lon: float) -> dict[str, Any] | None:
    """The average price around a position now, from the sources of the app; None: none."""
    fuel = str(tracker.opt(CONF_REF_FUEL) or "diesel")
    country = country_of(lat, lon)
    best = None
    for radius in RADII:
        items = (await sources.collect(tracker, "fuel", lat, lon, radius))[0]
        near = [
            i for i in items if i.get("lat") is None or km((i["lat"], i["lon"]), lat, lon) <= radius
        ]
        best = station_median(near, fuel, country, tracker.currency, dt_util.utcnow()) or best
        if best and best[1] >= ENOUGH:
            break
    if best is None:
        return None
    price, stations, used = best
    providers = list(dict.fromkeys(str(i.get("provider")) for i in used))
    return {
        "price": price,
        "at": dt_util.utcnow().isoformat(timespec="seconds"),
        "country": country,
        "source": ",".join(providers),
        "attribution": " · ".join(
            sources.BY_ID[p].attribution for p in providers if p in sources.BY_ID
        ),
        "stations": stations,
        "basis": MARKET,
    }


def cost_at(km: float, events: list[tuple[float, float]], hand: float, per_km: float) -> float:
    """What the other car spent up to `km`. Each event's price holds until the next one, the
    first also for the km before it; `events` are (km, price) in order."""
    if not events:
        return km * per_km * hand
    total, start, price = 0.0, 0.0, events[0][1]
    for at, next_price in events:
        step = min(max(at, start), km)
        total += (step - start) * price
        start, price = step, next_price
    return (total + max(0.0, km - start) * price) * per_km


class RefPrices:
    """The prices of one car's entries."""

    def __init__(self, tracker: Any) -> None:
        self.tracker = tracker
        self._asking: set[str] = set()

    @property
    def per_km(self) -> float:
        return float(self.tracker.opt(CONF_REF_CONSUMPTION) or 0) / 100

    def hand(self) -> float:
        return float(self.tracker.opt(CONF_REF_FUEL_PRICE) or 0)

    # ---------------------------------------------------------- what an entry has
    def _in_force(self, day: str) -> float:
        """The fixed price of a past day, as it was counted then (from the daily totals)."""
        if day < dt_util.now().date().isoformat() and self.per_km:
            before: dict[str, Any] | None = None
            for point in self.tracker.data.get("history", []):
                if before and point["date"] >= day and point["km"] - before["km"] >= 20:
                    spent = point["reference_cost"] - before["reference_cost"]
                    price = spent / (point["km"] - before["km"]) / self.per_km
                    if LOW <= price <= HIGH:
                        return round(float(price), 3)
                before = point
        return self.hand() or self.tracker.ref_fuel_price

    @staticmethod
    def _fresh(item: dict[str, Any]) -> bool:
        """Is the entry of now? The sources only know the prices of now."""
        if started := _moment(item.get("start_date")):
            return dt_util.utcnow() - started <= RETRY
        return item.get("date") == dt_util.now().date().isoformat()

    def _last(self, country: str | None, when: datetime) -> dict[str, Any] | None:
        known = [
            (at, p)
            for e in self.tracker.data["log"]
            if (p := e.get("ref_price"))
            and p.get("basis") == MARKET
            and p.get("country") == country
            if (at := _moment(p.get("at"))) and timedelta(0) <= when - at < RECENT
        ]
        return max(known, key=lambda k: k[0])[1] if known else None

    def _position(self, item: dict[str, Any]) -> tuple[float, float] | None:
        if item.get("latitude") is not None and item.get("longitude") is not None:
            return float(item["latitude"]), float(item["longitude"])
        tracker = self.tracker
        if vehicle.has_car(tracker):
            here = vehicle.position(tracker.hass, vehicle.roles_of(tracker)) or {}
            if "lat" in here:
                return float(here["lat"]), float(here["lon"])
        return None

    def stand_in(self, item: dict[str, Any]) -> dict[str, Any]:
        """Without a market price: the last one of the same country, the sensor, the hand one."""
        day = str(item.get("date") or dt_util.now().date().isoformat())
        if not self._fresh(item):
            return {"price": self._in_force(day), "basis": FIXED}
        where = self._position(item)
        country = country_of(*where) if where else None
        when = dt_util.utcnow()
        if country and (last := self._last(country, when)):
            return {**last, "basis": LAST}
        sensor = self.tracker._entity_value(CONF_REF_FUEL_PRICE_ENTITY)
        if sensor is not None:
            return {"price": sensor, "basis": SENSOR, "country": country}
        return {"price": self.hand(), "basis": FIXED, "country": country}

    def stamp(self, item: dict[str, Any]) -> None:
        """A new entry gets its price; one of now is then asked to the sources."""
        known = item.get("ref_price") or {}
        fresh = self._fresh(item)
        if fresh and item.get("odometer") is None and (odo := self.tracker.current_odometer()):
            item["ref_odometer"] = odo
        if known.get("basis") in (MARKET, MANUAL):
            return  # asked when the charge started, or written by hand
        item["ref_price"] = self.stand_in(item)
        if fresh and (where := self._position(item)):
            item["ref_price"] |= {
                "pending": dt_util.utcnow().isoformat(timespec="seconds"),
                "where": [round(where[0], 3), round(where[1], 3)],
            }
            self._ask_later(item["id"])

    def stamp_missing(self) -> bool:
        """Entries from before the option: the fixed price of their day, never today's."""
        missing = [e for e in self.tracker.data["log"] if not e.get("ref_price")]
        for item in missing:
            day = str(item.get("date") or dt_util.now().date().isoformat())
            item["ref_price"] = {"price": self._in_force(day), "basis": FIXED}
        return bool(missing)

    def moved(self, item: dict[str, Any]) -> None:
        """The date of an entry was changed: what was seen at the old one does not hold."""
        item.pop("ref_odometer", None)
        if (item.get("ref_price") or {}).get("basis") != MANUAL:
            day = str(item.get("date"))
            item["ref_price"] = {"price": self._in_force(day), "basis": FIXED}

    # ---------------------------------------------------------- asking
    def _ask_later(self, item_id: str) -> None:
        self.tracker.entry.async_create_background_task(
            self.tracker.hass, self.ask(item_id), f"{DOMAIN} price {item_id}"
        )

    def refresh(self, _now: Any = None) -> None:
        """Every hour: entries still waiting for their price are asked again, for a day."""
        for item in self.tracker.data["log"]:
            price = item.get("ref_price") or {}
            if not (since := _moment(price.get("pending"))):
                continue
            if dt_util.utcnow() - since >= RETRY:
                price.pop("pending")
                price.pop("where", None)
                self.tracker._save()
            else:
                self._ask_later(item["id"])

    async def ask(self, item_id: str) -> None:
        item = next((e for e in self.tracker.data["log"] if e["id"] == item_id), None)
        waiting = (item or {}).get("ref_price") or {}
        if item_id in self._asking or "pending" not in waiting:
            return
        self._asking.add(item_id)
        try:
            found = await market(self.tracker, *waiting["where"])
        except Exception:  # a price is never worth an error for the user
            _LOGGER.warning("The market price could not be worked out", exc_info=True)
            found = None
        finally:
            self._asking.discard(item_id)
        # the entry may have been changed or deleted while the sources answered
        item = next((e for e in self.tracker.data["log"] if e["id"] == item_id), None)
        if found and item and "pending" in (item.get("ref_price") or {}):
            item["ref_price"] = found
            self.tracker._save()
            self.tracker._notify()

    # ---------------------------------------------------------- the cost
    def events(self, km: float, by_day: dict[str, float]) -> tuple[list[tuple[float, float]], bool]:
        """(km of each priced entry, its price) and whether some km is divided by the date.
        `by_day`: km driven up to the end of a day."""
        start = self.tracker.start_odometer
        days = sorted(by_day)
        result: list[tuple[float, float]] = []
        approximate, at = False, 0.0
        for item in sorted(
            self.tracker.counted(), key=lambda e: (e.get("date") or "", e.get("created") or "")
        ):
            price = (item.get("ref_price") or {}).get("price")
            if not price:
                continue
            odometer = item.get("odometer") or item.get("ref_odometer")
            if odometer and start:
                here = float(odometer) - start
            else:
                approximate = True
                day = str(item.get("date") or "")
                here = next((by_day[d] for d in reversed(days) if d < day), 0.0)
            at = min(max(here, at), km)
            result.append((at, float(price)))
        return result, approximate

    def counts(self) -> tuple[int, int]:
        """Entries with an automatic price, and with one written by hand."""
        bases = [(e.get("ref_price") or {}).get("basis") for e in self.tracker.counted()]
        auto = sum(b in AUTOMATIC for b in bases)
        return auto, sum(b in (FIXED, MANUAL) for b in bases)

    def key_missing(self) -> bool:
        """In Germany the prices need a Tankerkönig key."""
        where = None
        for item in reversed(self.tracker.data["log"]):
            if where := self._position(item):
                break
        if not where or country_of(*where) != "DE":
            return False
        state = next(
            (s["state"] for s in sources.status(self.tracker) if s["id"] == "tankerkoenig"), None
        )
        return not str(self.tracker.opt(CONF_TANKERKOENIG_KEY) or "").strip() or state == "refused"
