"""The web app's files are never served stale (0.3.0b9)."""

from __future__ import annotations

import re
from pathlib import Path

from homeassistant.core import HomeAssistant

from custom_components.car_costs.const import VERSION

from .test_car_costs import _setup

APP_DIR = Path(__file__).parents[1] / "custom_components" / "car_costs" / "frontend" / "app"


def test_every_file_url_carries_the_version() -> None:
    """The ?v= of each import, the page's script and style, and APP_VERSION all equal VERSION."""
    found = 0
    for js in APP_DIR.glob("*.js"):
        if js.name == "sw.js":
            continue
        text = js.read_text(encoding="utf8")
        specifiers = re.findall(r'(?:from |import\()"(\./[^"]+)"', text)
        for spec in specifiers:
            assert spec.endswith(f"?v={VERSION}"), f"{js.name}: {spec}"
            found += 1
    assert found >= 15
    html = (APP_DIR / "index.html").read_text(encoding="utf8")
    assert f'href="app.css?v={VERSION}"' in html
    assert f'src="app.js?v={VERSION}"' in html
    assert 'rel="manifest"' not in html
    assert f'const APP_VERSION = "{VERSION}";' in (APP_DIR / "app.js").read_text(encoding="utf8")
    assert f'const CACHE = "car-costs-{VERSION}";' in (APP_DIR / "sw.js").read_text(encoding="utf8")
    card = APP_DIR.parent / "car-costs-card.js"
    assert f'const CC_VERSION = "{VERSION}";' in card.read_text(encoding="utf8")


async def test_page_is_not_cached_and_version_is_public(
    hass: HomeAssistant, hass_client_no_auth
) -> None:
    await _setup(hass)
    client = await hass_client_no_auth()

    page = await client.get("/car_costs_static/app/index.html")
    assert page.status == 200
    assert page.headers["Cache-Control"] == "no-cache"
    assert f"app.js?v={VERSION}" in await page.text()

    redirect = await client.get("/car-costs?x=1", allow_redirects=False)
    assert redirect.status == 302 and redirect.headers["Cache-Control"] == "no-store"
    assert redirect.headers["Location"].endswith("/app/index.html?x=1")

    version = await client.get("/api/car_costs/app/version")
    assert version.status == 200
    assert await version.json() == {"version": VERSION, "language": "en"}

    # the other files are still served by the static path
    assert (await client.get("/car_costs_static/app/app.js")).status == 200
