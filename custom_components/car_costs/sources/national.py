"""Sources that publish a whole country at once.

The file is downloaded in the background, read piece by piece and kept as a small database on
disk, so a large country does not fill the memory and a restart does not download it again. It is
never fetched more often than the source changes; while it cannot be fetched the old data is used,
with its time. Nothing about the user's position leaves Home Assistant for these sources.
"""

from __future__ import annotations

import asyncio
import json
import logging
import math
import shutil
import sqlite3
import tempfile
import time
from collections.abc import Awaitable, Callable, Iterable, Iterator
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant

from ..const import DOMAIN
from .base import Answer, Loading, SourceError, km

_LOGGER = logging.getLogger(__package__)

FIRST_WAIT = 20.0  # how long the very first download is waited for by the map
BACKOFF = (60, 300, 900, 3600)  # after the first, second, third... failure
# 0.5.2b2: a file that came older than the source should have it is asked again after this long
RETRY_BEHIND = 2 * 3600
STUCK = 30 * 60  # a download still running after this long is stopped and started again
SCHEMA = 1  # raise when the kept items change their shape

_STATE = f"{DOMAIN}_national"

Rows = Iterable[tuple[float, float, dict[str, Any]]]


class Unchanged(Exception):
    """The source has nothing newer than what is kept: nothing was downloaded."""


def folder(hass: HomeAssistant) -> Path:
    return Path(hass.config.path("car_costs_cache"))


def read_meta(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        db = sqlite3.connect(path)
        try:
            meta = {k: json.loads(v) for k, v in db.execute("SELECT key, value FROM meta")}
        finally:
            db.close()
    except (sqlite3.Error, ValueError):
        return None
    return meta if meta.get("schema") == SCHEMA else None


def write(path: Path, rows: Rows, meta: dict[str, Any]) -> int:
    """A new database next to the old one, put in its place only when complete."""
    path.parent.mkdir(parents=True, exist_ok=True)
    new = path.with_suffix(".new")
    new.unlink(missing_ok=True)
    db = sqlite3.connect(new)
    count = 0
    try:
        db.execute("CREATE TABLE station (lat REAL, lon REAL, item TEXT)")
        db.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
        for lat, lon, item in rows:
            db.execute(
                "INSERT INTO station VALUES (?, ?, ?)",
                (lat, lon, json.dumps(item, ensure_ascii=False, separators=(",", ":"))),
            )
            count += 1
        if not count:
            raise SourceError("nothing in the file")  # never replace good data with nothing
        db.execute("CREATE INDEX station_lat ON station (lat)")
        for key, value in {**meta, "schema": SCHEMA, "count": count}.items():
            db.execute("INSERT INTO meta VALUES (?, ?)", (key, json.dumps(value)))
        db.commit()
    finally:
        db.close()
        if not count:
            new.unlink(missing_ok=True)
    new.replace(path)
    return count


def touch(path: Path, fetched: float) -> None:
    """The kept data was looked at again and is still the newest."""
    db = sqlite3.connect(path)
    try:
        db.execute("UPDATE meta SET value = ? WHERE key = 'fetched'", (json.dumps(fetched),))
        db.commit()
    finally:
        db.close()


def query(path: Path, lat: float, lon: float, radius: float) -> list[dict[str, Any]]:
    reach = radius + 1
    dlat = reach / 110.5
    dlon = reach / (111.3 * max(0.1, math.cos(math.radians(lat))))
    db = sqlite3.connect(path)
    try:
        rows = db.execute(
            "SELECT lat, lon, item FROM station WHERE lat BETWEEN ? AND ? AND lon BETWEEN ? AND ?",
            (lat - dlat, lat + dlat, lon - dlon, lon + dlon),
        ).fetchall()
    finally:
        db.close()
    return [
        {**json.loads(item), "lat": y, "lon": x}
        for y, x, item in rows
        if km((lat, lon), y, x) <= reach
    ]


def text_chunks(handle: Any, size: int = 1 << 20) -> Iterator[str]:
    while chunk := handle.read(size):
        yield chunk


def json_array(handle: Any, chunk: int = 1 << 20) -> Iterator[Any]:
    """The objects of a large JSON list, one at a time, without reading the whole file."""
    decoder = json.JSONDecoder()
    parts = text_chunks(handle, chunk)
    buffer, at, opened = "", 0, False
    while True:
        while at < len(buffer) and buffer[at] in " \t\r\n,":
            at += 1
        if at < len(buffer):
            if not opened:
                if buffer[at] != "[":
                    raise SourceError("not a list")
                opened, at = True, at + 1
                continue
            if buffer[at] == "]":
                return
            try:
                item, at = decoder.raw_decode(buffer, at)
            except ValueError:
                pass  # the object is not all here yet
            else:
                yield item
                continue
        more = next(parts, "")
        if not more:
            raise SourceError("the file ends too soon")
        buffer, at = buffer[at:] + more, 0


class National:
    """One country's file: `fetch` downloads into a folder, `parse` reads it (in a thread)."""

    def __init__(
        self,
        source: str,
        fetch: Callable[[HomeAssistant, Path], Awaitable[None]],
        parse: Callable[[Path], tuple[Rows, str | None]],
        due: Callable[[float, float], bool],
        behind: Callable[[str | None, float], bool] | None = None,
        max_keep: float | None = None,
        retry: float = RETRY_BEHIND,
        shown: Callable[[str | None], str | None] | None = None,
        version: int = 1,
    ) -> None:
        self.source = source
        self.fetch = fetch
        self.parse = parse
        self.due = due  # (fetched at, now), both in seconds since 1970
        # 0.5.2b2: (the data's own time, now): older than the source should have by now; then
        # asked again every RETRY_BEHIND, as a file kept somewhere on the way can be an old one
        self.behind = behind
        self.max_keep = max_keep  # never kept longer than this, whatever `due` says
        self.retry = retry
        # 0.5.3: how the data's time is said (MIMIT: the day of the extraction), also for data
        # kept by an older version; a different `version` downloads the file again at once
        self.shown = shown or (lambda at: at)
        self.version = version

    def wanted(self, meta: dict[str, Any] | None, now: float) -> bool:
        """Whether to download again: due, kept too long, or older than it should be."""
        if meta is None or int(meta.get("version") or 1) != self.version:
            return True
        age = now - float(meta.get("fetched") or 0)
        if self.due(float(meta.get("fetched") or 0), now):
            return True
        if self.max_keep is not None and age >= self.max_keep:
            return True
        return bool(self.behind and self.behind(meta.get("at"), now) and age >= self.retry)

    def path(self, hass: HomeAssistant) -> Path:
        return folder(hass) / f"{self.source}.db"

    def state(self, hass: HomeAssistant) -> dict[str, Any]:
        states: dict[str, dict[str, Any]] = hass.data.setdefault(_STATE, {})
        return states.setdefault(
            self.source, {"task": None, "started": 0.0, "failed": 0.0, "fails": 0, "meta": None}
        )

    async def _refresh(self, hass: HomeAssistant) -> None:
        state = self.state(hass)
        work = None
        try:
            base = folder(hass)
            await hass.async_add_executor_job(lambda: base.mkdir(parents=True, exist_ok=True))
            work = Path(await hass.async_add_executor_job(lambda: tempfile.mkdtemp(dir=base)))
            await self.fetch(hass, work)

            def build() -> dict[str, Any]:
                rows, at = self.parse(work)
                meta = {"fetched": time.time(), "at": at, "version": self.version}
                extra = work / "meta.json"  # 0.5.2: what `fetch` kept, e.g. the Last-Modified
                if extra.exists():
                    meta.update(json.loads(extra.read_text("utf-8")))
                write(self.path(hass), rows, meta)
                return {**meta, "schema": SCHEMA}

            state["meta"] = await hass.async_add_executor_job(build)
            state.update(fails=0, failed=0.0)
            if self.behind and self.behind(state["meta"].get("at"), time.time()):
                _LOGGER.info(
                    "The file of %s is still the one of %s: asked again in %d minutes",
                    self.source,
                    state["meta"].get("at"),
                    self.retry // 60,
                )
        except Unchanged:
            now = time.time()
            await hass.async_add_executor_job(touch, self.path(hass), now)
            state["meta"] = await hass.async_add_executor_job(read_meta, self.path(hass))
            state.update(fails=0, failed=0.0)
        except Exception as err:  # a broken file must not break the map
            state.update(fails=state["fails"] + 1, failed=time.time())
            _LOGGER.warning(
                "The data of %s could not be fetched: %s",
                self.source,
                err if isinstance(err, SourceError) else type(err).__name__,
            )
        finally:
            if state["task"] is asyncio.current_task():  # not one started after it was stuck
                state["task"] = None
            if work is not None:
                await hass.async_add_executor_job(lambda: shutil.rmtree(work, True))

    async def ensure(self, hass: HomeAssistant) -> tuple[dict[str, Any], bool]:
        """(what is known about the kept data, whether it is old because fetching failed)."""
        state = self.state(hass)
        meta = state["meta"]
        if meta is None:
            meta = state["meta"] = await hass.async_add_executor_job(read_meta, self.path(hass))
        now = time.time()
        wanted = self.wanted(meta, now)
        running = state["task"]
        if running is not None and now - state["started"] >= STUCK:
            # 0.5.2b2: a download that never ended kept the prices of a week before
            _LOGGER.warning(
                "The download of %s did not end in %d minutes: started again",
                self.source,
                STUCK // 60,
            )
            running.cancel()
            state["task"] = None
        wait = BACKOFF[min(state["fails"], len(BACKOFF)) - 1] if state["fails"] else 0
        if wanted and state["task"] is None and now - state["failed"] >= wait:
            state["started"] = now
            state["task"] = hass.async_create_background_task(
                self._refresh(hass), f"{DOMAIN}_{self.source}", eager_start=False
            )
        if meta is None:
            if state["task"] is None:
                raise SourceError("failed a moment ago")
            await asyncio.wait({state["task"]}, timeout=FIRST_WAIT)
            meta = state["meta"]
            if meta is None:
                if state["task"] is not None:
                    raise Loading("still fetching")
                raise SourceError("fetching failed")
        return meta, wanted and state["fails"] > 0

    async def around(self, hass: HomeAssistant, lat: float, lon: float, radius: int) -> Answer:
        meta, stale = await self.ensure(hass)
        try:
            items = await hass.async_add_executor_job(query, self.path(hass), lat, lon, radius)
        except (sqlite3.Error, ValueError, OSError) as err:
            self.state(hass)["meta"] = None
            raise SourceError(type(err).__name__) from None
        at = self.shown(meta.get("at"))
        for item in items:
            if item.get("price_at"):
                item["price_at"] = self.shown(item["price_at"])
        return Answer(items, at, stale)
