"""One version for all: manifest.json, written into the files as Home Assistant sends them."""

from __future__ import annotations

import importlib.util
import json
import re
import tomllib
from pathlib import Path

from homeassistant.core import HomeAssistant

from custom_components.car_costs.const import VERSION

from .test_car_costs import _setup

ROOT = Path(__file__).parents[1]
PKG = ROOT / "custom_components" / "car_costs"
APP_DIR = PKG / "frontend" / "app"


def _sources() -> list[Path]:
    return [
        p
        for p in (PKG / "frontend").rglob("*")
        if p.suffix in (".js", ".html", ".css", ".webmanifest") and "vendor" not in p.parts
    ]


def test_the_version_has_one_source() -> None:
    manifest = json.loads((PKG / "manifest.json").read_text("utf-8"))
    project = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))
    assert VERSION == manifest["version"] == project["project"]["version"]
    for path in _sources():
        assert VERSION not in path.read_text("utf-8"), f"{path.name}: write __VERSION__"


def test_every_file_url_carries_the_version() -> None:
    """The ?v= of each import, the page's script, style and icons, and the cache's name."""
    found = 0
    for js in APP_DIR.glob("*.js"):
        text = js.read_text(encoding="utf8")
        for spec in re.findall(r'(?:from |import\()"(\./[^"]+)"', text):
            assert spec.endswith("?v=__VERSION__"), f"{js.name}: {spec}"
            found += 1
    assert found >= 15
    html = (APP_DIR / "index.html").read_text(encoding="utf8")
    assert 'href="app.css?v=__VERSION__"' in html
    assert 'src="app.js?v=__VERSION__"' in html
    assert not re.findall(r'href="[^"]+\.png"', html)
    assert 'rel="manifest"' not in html
    assert 'APP_VERSION = "__VERSION__";' in (APP_DIR / "update.js").read_text("utf8")
    worker = (APP_DIR / "sw.js").read_text(encoding="utf8")
    assert 'const CACHE = "car-costs-__VERSION__";' in worker
    # every script of the app is kept for when Home Assistant is away
    for js in APP_DIR.glob("*.js"):
        assert js.name == "sw.js" or f'"{js.name}"' in worker, js.name


def test_whats_new_comes_from_the_changelog() -> None:
    spec = importlib.util.spec_from_file_location("gen_news", ROOT / "tools" / "gen_news.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    kept = (APP_DIR / "news.json").read_text("utf-8")
    assert kept == module.render(), "run python tools/gen_news.py"
    news = json.loads(kept)
    assert news["version"] == VERSION and all(news[code] for code in ("it", "de", "en", "cs"))


async def test_served_files_carry_the_running_version(
    hass: HomeAssistant, hass_client_no_auth
) -> None:
    await _setup(hass)
    client = await hass_client_no_auth()

    for name in ("index.html", "sw.js", "app.js", "update.js", "app.css"):
        res = await client.get(f"/car_costs_static/app/{name}?v=anything")
        assert res.status == 200, name
        assert res.headers["Cache-Control"] == "no-cache", name
        text = await res.text()
        assert "__VERSION__" not in text, name
    page = await (await client.get("/car_costs_static/app/index.html")).text()
    assert f"app.js?v={VERSION}" in page and f"apple-touch-icon.png?v={VERSION}" in page
    worker = await (await client.get("/car_costs_static/app/sw.js")).text()
    assert f'"car-costs-{VERSION}"' in worker
    manifest = await (await client.get("/car_costs_static/app/manifest.webmanifest")).text()
    assert f"icon-192.png?v={VERSION}" in manifest and "__VERSION__" not in manifest
    for name, text in (("panel.js", "VERSION"), ("car-costs-card.js", "CC_VERSION")):
        body = await (await client.get(f"/car_costs_static/{name}")).text()
        assert f'const {text} = "{VERSION}";' in body

    assert (await client.get("/car_costs_static/app/nothing.js")).status == 404

    redirect = await client.get("/car-costs?x=1", allow_redirects=False)
    assert redirect.status == 302 and redirect.headers["Cache-Control"] == "no-store"
    assert redirect.headers["Location"].endswith("/app/index.html?x=1")

    version = await client.get("/api/car_costs/app/version")
    assert version.status == 200
    assert await version.json() == {"version": VERSION, "language": "en"}

    # pictures are still served by the static path
    assert (await client.get("/car_costs_static/app/icon-192.png")).status == 200
