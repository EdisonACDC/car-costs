"""The charging and petrol stations of OpenStreetMap in Europe, as small files the integration
downloads from GitHub instead of asking Overpass every time a map opens (0.5.1b3).

Run by .github/workflows/osm-data.yml once a week (and every night as a retry while something
failed). Asks Overpass for boxes of 4°, in turn on the public instances, with a wait between
queries and again later for what failed; a box that keeps failing is asked as its four squares of
2°. Writes one gzipped GeoJSON per square of 2° (TILE) with only the tags the app reads, and
index.json with the date and the checksum of every square. A square that could not be asked
keeps last week's file. Only the Python standard library.

    python tools/osm_export.py --out data [--force] [--box 44,8,46,10]

© OpenStreetMap contributors, data under the Open Database License (ODbL) 1.0.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

INSTANCES = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
)
USER_AGENT = "car-costs-osm-export/1 (+https://github.com/EdisonACDC/car-costs)"
EUROPE = (26, -32, 72, 46)  # south, west, north, east: Canaries and Azores to the Urals' foot
BOX = 4  # degrees: one query
TILE = 2  # degrees: one file
QUERY_TIMEOUT = 600  # seconds, for the server
PAUSE = 5.0  # seconds between two queries
ROUNDS = 3  # passes over what failed
ROUND_WAIT = 600  # seconds before the next pass
EVERY = timedelta(days=7)
ATTRIBUTION = "© OpenStreetMap contributors"
LICENSE = "ODbL-1.0"
LICENSE_URL = "https://opendatacommons.org/licenses/odbl/1-0/"
FORMAT = 1

# the tags the app reads (custom_components/car_costs/sources/osm.py), nothing else
TAGS = frozenset(
    {
        "amenity",
        "name",
        "operator",
        "network",
        "brand",
        "capacity",
        "fee",
        "charge",
        "opening_hours",
        "access",
        "motorcar",
        "bicycle",
        "hgv",
        "addr:street",
        "addr:housenumber",
        "addr:city",
        "addr:place",
    }
)
PREFIXES = ("socket:", "fuel:")


def tile_name(lat: float, lon: float) -> str:
    """The square of 2° a point is in: "n44_e008" covers 44–46° N, 8–10° E."""
    south = math.floor(lat / TILE + 1e-9) * TILE
    west = math.floor(lon / TILE + 1e-9) * TILE
    return (
        f"{'n' if south >= 0 else 's'}{abs(south):02d}_{'e' if west >= 0 else 'w'}{abs(west):03d}"
    )


def tile_box(name: str) -> tuple[int, int, int, int]:
    """ "n44_e008" -> (44, 8, 46, 10)."""
    lat, lon = name.split("_")
    south = int(lat[1:]) * (1 if lat[0] == "n" else -1)
    west = int(lon[1:]) * (1 if lon[0] == "e" else -1)
    return south, west, south + TILE, west + TILE


def tiles_of_box(south: int, west: int, north: int, east: int) -> list[str]:
    return [
        tile_name(lat + 0.5, lon + 0.5)
        for lat in range(south, north, TILE)
        for lon in range(west, east, TILE)
    ]


def boxes(area: tuple[int, int, int, int], size: int) -> list[tuple[int, int, int, int]]:
    south, west, north, east = area
    return [
        (lat, lon, min(lat + size, north), min(lon + size, east))
        for lat in range(south, north, size)
        for lon in range(west, east, size)
    ]


def query(box: tuple[int, int, int, int]) -> str:
    south, west, north, east = box
    bbox = f"{south},{west},{north},{east}"
    return (
        f"[out:json][timeout:{QUERY_TIMEOUT}][maxsize:1073741824];"
        f'(nwr["amenity"="charging_station"]({bbox});nwr["amenity"="fuel"]({bbox}););'
        "out center tags qt;"
    )


def feature(element: dict[str, Any]) -> dict[str, Any] | None:
    """An Overpass element as a GeoJSON point with the tags the app reads."""
    centre = element.get("center") or {}
    lat = element.get("lat", centre.get("lat"))
    lon = element.get("lon", centre.get("lon"))
    tags = element.get("tags") or {}
    if lat is None or lon is None or tags.get("amenity") not in ("charging_station", "fuel"):
        return None
    kept = {k: str(v)[:120] for k, v in tags.items() if k in TAGS or k.startswith(PREFIXES)}
    return {
        "type": "Feature",
        "id": f"{element.get('type', 'node')}/{element.get('id')}",
        "geometry": {"type": "Point", "coordinates": [round(lon, 6), round(lat, 6)]},
        "properties": kept,
    }


def split(elements: list[dict[str, Any]], tiles: list[str]) -> dict[str, list[dict[str, Any]]]:
    """The features by square; every square of the box is there, empty ones too."""
    out: dict[str, list[dict[str, Any]]] = {t: [] for t in tiles}
    seen: set[str] = set()
    for element in elements:
        found = feature(element)
        if found is None or found["id"] in seen:
            continue
        lon, lat = found["geometry"]["coordinates"]
        name = tile_name(lat, lon)
        if name in out:
            seen.add(found["id"])
            out[name].append(found)
    for features in out.values():
        features.sort(key=lambda f: f["id"])
    return out


def collection(name: str, features: list[dict[str, Any]], generated: str) -> bytes:
    data = {
        "type": "FeatureCollection",
        "tile": name,
        "generated": generated,
        "attribution": ATTRIBUTION,
        "license": LICENSE,
        "license_url": LICENSE_URL,
        "features": features,
    }
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    return gzip.compress(raw, compresslevel=9, mtime=0)  # the same data, the same bytes


class Failed(Exception):
    """An instance did not give the data."""


def post(url: str, body: str) -> list[dict[str, Any]]:
    request = urllib.request.Request(
        url,
        data=urllib.parse.urlencode({"data": body}).encode(),
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=QUERY_TIMEOUT + 60) as response:  # noqa: S310
            raw = response.read()
    except urllib.error.HTTPError as err:
        raise Failed(f"HTTP {err.code}") from None
    except (urllib.error.URLError, TimeoutError, OSError) as err:
        raise Failed(type(err).__name__) from None
    try:
        data = json.loads(raw)
    except ValueError:
        raise Failed("not JSON") from None
    remark = str(data.get("remark") or "") if isinstance(data, dict) else ""
    if not isinstance(data, dict) or not isinstance(data.get("elements"), list):
        raise Failed("no elements")
    if "error" in remark.lower():  # cut short ("runtime error: open64 …"): not all there is
        raise Failed(remark[:120])
    elements: list[dict[str, Any]] = data["elements"]
    return elements


class Asker:
    """The instances in turn, starting from the one that answered last."""

    def __init__(self, instances: tuple[str, ...] = INSTANCES, pause: float = PAUSE) -> None:
        self.instances = instances
        self.pause = pause
        self.good = 0
        self.last = 0.0

    def ask(self, body: str) -> list[dict[str, Any]]:
        said = []
        for n in range(len(self.instances)):
            index = (self.good + n) % len(self.instances)
            wait = self.last + self.pause * (1 + n) - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            url = self.instances[index]
            try:
                elements = post(url, body)
            except Failed as err:
                said.append(f"{urllib.parse.urlsplit(url).hostname}: {err}")
                continue
            finally:
                self.last = time.monotonic()
            self.good = index
            return elements
        raise Failed("; ".join(said))


def run(
    out: Path,
    area: tuple[int, int, int, int] = EUROPE,
    asker: Asker | None = None,
    rounds: int = ROUNDS,
    round_wait: float = ROUND_WAIT,
    force: bool = False,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Asks, writes the squares and index.json; returns the index. Nothing is removed: a
    square that could not be asked keeps its file of last time."""
    asker = asker or Asker()
    now = now or datetime.now(UTC)
    generated = now.isoformat(timespec="seconds")
    out.mkdir(parents=True, exist_ok=True)
    index_path = out / "index.json"
    old: dict[str, Any] = {}
    if index_path.exists():
        old = json.loads(index_path.read_text("utf-8"))
    tiles: dict[str, Any] = dict(old.get("tiles") or {})
    todo = boxes(area, BOX)
    recent = bool(old.get("week")) and now - datetime.fromisoformat(
        old["week"]
    ) < EVERY - timedelta(hours=12)
    week = old["week"] if recent and not force else generated  # when all of Europe was asked
    if recent and not force:
        if not old.get("failed"):
            print(f"Europe asked on {old['week']}: nothing to do")
            return old
        todo = [tile_box(t) for t in old["failed"]]  # only what failed, every night
    failed: list[tuple[int, int, int, int]] = []
    for attempt in range(rounds):
        if attempt:
            print(f"{len(todo)} box(es) failed: again in {round_wait:.0f} s", flush=True)
            time.sleep(round_wait)
        failed = []
        for box in todo:
            try:
                elements = asker.ask(query(box))
            except Failed as err:
                print(f"box {box}: {err}", flush=True)
                if box[2] - box[0] > TILE or box[3] - box[1] > TILE:
                    failed += boxes(box, TILE)  # smaller, next time
                else:
                    failed.append(box)
                continue
            for name, features in split(elements, tiles_of_box(*box)).items():
                tiles[name] = write(out, name, features, generated)
            print(f"box {box}: {len(elements)} elements", flush=True)
        todo = failed
        if not todo:
            break
    lost = sorted({t for box in failed for t in tiles_of_box(*box)})
    index = {
        "format": FORMAT,
        "generated": generated,
        "week": week,
        "attribution": ATTRIBUTION,
        "license": LICENSE,
        "license_url": LICENSE_URL,
        "tile_degrees": TILE,
        "failed": lost,  # asked again the next night; their files are last time's, if any
        "tiles": dict(sorted(tiles.items())),
    }
    index_path.write_text(json.dumps(index, indent=1, sort_keys=False) + "\n", "utf-8")
    return index


def write(out: Path, name: str, features: list[dict[str, Any]], generated: str) -> dict[str, Any]:
    """One square: its file when it has something, and its line of the index."""
    chargers = sum(1 for f in features if f["properties"].get("amenity") == "charging_station")
    line: dict[str, Any] = {"updated": generated, "chargers": chargers}
    line["fuel"] = len(features) - chargers
    path = out / "tiles" / f"{name}.geojson.gz"
    if not features:  # nothing there: no file, the index says so
        path.unlink(missing_ok=True)
        return line | {"bytes": 0, "sha256": None}
    data = collection(name, features, generated)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return line | {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--force", action="store_true", help="even if this week's is there")
    parser.add_argument("--box", help="south,west,north,east in whole degrees (a test)")
    args = parser.parse_args(argv)
    area = tuple(int(v) for v in args.box.split(",")) if args.box else EUROPE
    args.out.mkdir(parents=True, exist_ok=True)
    rounds = int(os.environ.get("OSM_ROUNDS") or ROUNDS)
    wait = float(os.environ.get("OSM_ROUND_WAIT") or ROUND_WAIT)
    index = run(args.out, area, rounds=rounds, round_wait=wait, force=args.force)  # type: ignore[arg-type]
    tiles = index["tiles"]
    total = sum(t["chargers"] for t in tiles.values()), sum(t["fuel"] for t in tiles.values())
    summary = (
        f"OSM data {index['generated']}: {len(tiles)} squares, {total[0]} charging stations, "
        f"{total[1]} petrol stations, {len(index['failed'])} squares failed"
    )
    print(summary)
    if step := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(step, "a", encoding="utf-8") as f:
            f.write(summary + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
