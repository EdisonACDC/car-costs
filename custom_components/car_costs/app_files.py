"""The files of the web app, the panel and the card, stamped with the running version.

The version has one source, ``manifest.json``. The files say ``__VERSION__`` where it belongs (every
address of a file, the app's own version, the name of the service worker's cache) and are sent with
it filled in. They are read once, when Home Assistant starts: what is served is always the app of
the integration that is running, never half of an update that still waits for its restart.
"""

from __future__ import annotations

import json
from pathlib import Path

from aiohttp import web
from homeassistant.core import HomeAssistant
from homeassistant.helpers.http import HomeAssistantView

from .const import FRONTEND_URL, VERSION
from .lang import language, text

FRONTEND_DIR = Path(__file__).parent / "frontend"
PLACEHOLDER = "__VERSION__"
CONTENT_TYPES = {
    ".html": "text/html",
    ".js": "text/javascript",
    ".css": "text/css",
    ".json": "application/json",
}
# Asked again every time: a phone gets the new files as soon as Home Assistant has restarted.
HEADERS = {"Cache-Control": "no-cache", "X-Content-Type-Options": "nosniff"}
_FILES = "car_costs_app_files"


def stamp(content: str) -> str:
    return content.replace(PLACEHOLDER, VERSION)


def _read_all() -> dict[str, bytes]:
    return {
        path.relative_to(FRONTEND_DIR).as_posix(): stamp(path.read_text("utf-8")).encode()
        for path in FRONTEND_DIR.rglob("*")
        if path.suffix in CONTENT_TYPES and path.is_file()
    }


class AppFileView(HomeAssistantView):
    """The pages, scripts and styles. Registered before the static files, so it wins for them."""

    url = FRONTEND_URL + r"/{path:.+\.(?:html|js|css|json)}"
    name = "car_costs:app_file"
    requires_auth = False

    async def get(self, request: web.Request, path: str) -> web.Response:
        files: dict[str, bytes] = request.app["hass"].data[_FILES]
        body = files.get(path)  # only names that were found at start: no way out of the folder
        if body is None:
            return web.Response(status=404, text="Not found")
        kind = CONTENT_TYPES[Path(path).suffix]
        return web.Response(body=body, content_type=kind, charset="utf-8", headers=HEADERS)


class ManifestView(HomeAssistantView):
    """The web app's manifest, with the app's name in Home Assistant's language."""

    url = f"{FRONTEND_URL}/app/manifest.webmanifest"
    name = "car_costs:app_manifest"
    requires_auth = False

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        path = FRONTEND_DIR / "app" / "manifest.webmanifest"
        manifest = json.loads(stamp(await hass.async_add_executor_job(path.read_text, "utf-8")))
        manifest["name"] = manifest["short_name"] = text(hass, "app_name")
        manifest["lang"] = language(hass)
        return web.Response(
            text=json.dumps(manifest, ensure_ascii=False),
            content_type="application/manifest+json",
            headers=HEADERS,
        )


async def async_register(hass: HomeAssistant) -> None:
    hass.data[_FILES] = await hass.async_add_executor_job(_read_all)
    hass.http.register_view(ManifestView())
    hass.http.register_view(AppFileView())
