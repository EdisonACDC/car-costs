"""The "Car" tab of the panel: state, picture, commands and live updates.

These views use Home Assistant's login. The phones have their own in ``phone_api``.
"""

from __future__ import annotations

import json
from typing import Any

import voluptuous as vol
from aiohttp import BodyPartReader, web
from homeassistant.components.websocket_api import async_register_command
from homeassistant.components.websocket_api.connection import ActiveConnection
from homeassistant.components.websocket_api.decorators import websocket_command
from homeassistant.components.websocket_api.messages import event_message
from homeassistant.core import Context, Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.http import HomeAssistantView

from . import charge_qr, places, search, vehicle
from .lang import text
from .receipt import MIME_BY_SUFFIX, async_save_image, image_path
from .tracker import CarCostTracker

MAX_PHOTO = 10 * 1024 * 1024
PHOTO_SUFFIXES = (".jpg", ".jpeg", ".png", ".webp")
ACTIVITY_SHOWN = 15


def panel_state(tracker: CarCostTracker) -> dict[str, Any]:
    """The state plus what only a Home Assistant user sees: control and the activity."""
    return {
        **vehicle.vehicle_state(tracker),
        "can_control": True,
        "activity": tracker.data.get("activity", [])[-ACTIVITY_SHOWN:][::-1],
    }


def parse_command(body: Any) -> tuple[str, Any, str | None]:
    """(command, value, code) of a request body; nothing else is read from it."""
    if not isinstance(body, dict) or not isinstance(body.get("command"), str):
        raise vehicle.CommandError("invalid")
    code = body.get("code")
    if code is not None and (not isinstance(code, str) or len(code) > 32):
        raise vehicle.CommandError("invalid")
    return body["command"], body.get("value"), code or None


async def car_picture(hass: HomeAssistant, tracker: CarCostTracker) -> tuple[bytes, str] | None:
    """The uploaded photo, or what the car's image entity shows."""
    if photo := tracker.data.get("car_photo"):
        path = image_path(hass, photo)
        if path is not None:
            try:
                body = await hass.async_add_executor_job(path.read_bytes)
            except OSError:
                pass
            else:
                return body, MIME_BY_SUFFIX.get(path.suffix.lower(), "image/jpeg")
    entity_id = vehicle.roles_of(tracker).get("image")
    if not entity_id:
        return None
    from homeassistant.components import image  # noqa: PLC0415

    try:
        picture = await image.async_get_image(hass, entity_id)
    except (HomeAssistantError, TimeoutError, KeyError):
        return None
    content_type = picture.content_type or "image/jpeg"
    if not content_type.startswith("image/") or "svg" in content_type:
        return None
    return picture.content, content_type


def map_query(request: web.Request) -> tuple[int, str, bool, tuple[float, float] | None]:
    """(radius, centre, ask again, the place looked at) of a map request."""
    try:
        radius = int(request.query.get("radius", 10))
    except ValueError:
        radius = 10
    center = request.query.get("center")
    place = search.spot(request.query.get("lat"), request.query.get("lon"))
    if center != "home" and not (center == "place" and place):
        center = "car"
    return radius, str(center), request.query.get("force") == "1", place


TILE_HEADERS = {"Cache-Control": "private, max-age=604800", "X-Content-Type-Options": "nosniff"}


class MapView(HomeAssistantView):
    """GET chargers, petrol stations and paid prices around the car or home."""

    url = "/api/car_costs/map"
    name = "api:car_costs:map"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        try:
            tracker = _tracker(hass, request.query.get("config_entry_id"))
        except ServiceValidationError:
            return self.json_message(text(hass, "car_not_found"), 404)
        return self.json(
            await places.map_data(tracker, *map_query(request), wait=places.QUICK_WAIT)
        )


class QrCheckView(HomeAssistantView):
    """GET whether the operator's page of a saved QR still answers (?qr=<id>), after "Start and
    pay": a 404 means the QR on the pillar may have changed."""

    url = "/api/car_costs/qr_check"
    name = "api:car_costs:qr_check"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        try:
            tracker = _tracker(hass, request.query.get("config_entry_id"))
        except ServiceValidationError:
            return self.json_message(text(hass, "car_not_found"), 404)
        qr = request.query.get("qr", "")
        found = await charge_qr.probe(hass, tracker.data, qr)
        found["suggest"] = (await charge_qr.live_points(tracker, [qr]))["suggest"].get(qr)
        return self.json(found)


class PointLiveView(HomeAssistantView):
    """GET what the QR's own page says now of the points of some QR codes (?qr=<id>,<id>):
    their state, plug and price, and the point the car seems plugged in at (0.5.0rc5)."""

    url = "/api/car_costs/point_live"
    name = "api:car_costs:point_live"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        try:
            tracker = _tracker(hass, request.query.get("config_entry_id"))
        except ServiceValidationError:
            return self.json_message(text(hass, "car_not_found"), 404)
        ids = [i for i in request.query.get("qr", "").split(",") if i][:12]
        return self.json(await charge_qr.live_points(tracker, ids))


def phone_spot(request: web.Request) -> tuple[float, float] | None:
    """The phone's own position, sent only when its user allowed it (lat, lon)."""
    try:
        lat, lon = float(request.query["lat"]), float(request.query["lon"])
    except (KeyError, ValueError):
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    return lat, lon


class ArrivalView(HomeAssistantView):
    """GET the charging station the car is parked at, or the phone is at, with its QR codes."""

    url = "/api/car_costs/arrival"
    name = "api:car_costs:arrival"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        try:
            tracker = _tracker(hass, request.query.get("config_entry_id"))
        except ServiceValidationError:
            return self.json_message(text(hass, "car_not_found"), 404)
        return self.json({"arrival": await charge_qr.arrival(tracker, phone_spot(request))})


class PlacesView(HomeAssistantView):
    """POST {q}: places that fit what is being typed (a body, so no log keeps the words)."""

    url = "/api/car_costs/places"
    name = "api:car_costs:places"
    requires_auth = True

    async def post(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        try:
            body = json.loads(await request.text())
        except ValueError:
            return self.json({"error": "invalid", "message": "invalid"}, 422)
        return self.json(await search.answer(hass, body))


class TileView(HomeAssistantView):
    url = "/api/car_costs/tile/{z}/{x}/{y}"
    name = "api:car_costs:tile"
    requires_auth = True

    async def get(self, request: web.Request, z: str, x: str, y: str) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        body = None
        if z.isdigit() and x.isdigit() and y.isdigit() and len(z + x + y) < 20:
            body = await places.tile(hass, int(z), int(x), int(y))
        if body is None:
            return self.json_message("Not found", 404)
        return web.Response(body=body, content_type="image/png", headers=TILE_HEADERS)


def _tracker(hass: HomeAssistant, entry_id: str | None) -> CarCostTracker:
    from . import get_tracker  # noqa: PLC0415

    return get_tracker(hass, entry_id)


class VehicleView(HomeAssistantView):
    url = "/api/car_costs/vehicle"
    name = "api:car_costs:vehicle"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        try:
            tracker = _tracker(hass, request.query.get("config_entry_id"))
        except ServiceValidationError:
            return self.json_message(text(hass, "car_not_found"), 404)
        return self.json(panel_state(tracker))


class VehicleCommandView(HomeAssistantView):
    """POST {config_entry_id, command, value?, code?}: one command of the fixed list.

    It runs as the logged-in user, so Home Assistant's own permissions apply.
    """

    url = "/api/car_costs/vehicle/command"
    name = "api:car_costs:vehicle:command"
    requires_auth = True

    async def post(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        user = request["hass_user"]
        try:
            body = json.loads(await request.text())
        except ValueError:
            return self.json({"error": "invalid", "message": "invalid"}, 422)
        try:
            tracker = _tracker(hass, body.get("config_entry_id") if isinstance(body, dict) else "")
            command, value, code = parse_command(body)
            result = await vehicle.async_command(
                tracker,
                command,
                who=user.name or "Home Assistant",
                value=value,
                code=code,
                context=Context(user_id=user.id),
            )
        except ServiceValidationError:
            return self.json_message(text(hass, "car_not_found"), 404)
        except vehicle.CommandError as err:
            return self.json({"error": err.code, "message": err.detail or err.code}, err.status)
        return self.json(result)


class VehicleImageView(HomeAssistantView):
    url = "/api/car_costs/vehicle/image"
    name = "api:car_costs:vehicle:image"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        try:
            tracker = _tracker(hass, request.query.get("config_entry_id"))
        except ServiceValidationError:
            return self.json_message(text(hass, "car_not_found"), 404)
        picture = await car_picture(hass, tracker)
        if picture is None:
            return self.json_message("Not found", 404)
        return web.Response(
            body=picture[0],
            content_type=picture[1],
            headers={"Cache-Control": "private, no-cache", "X-Content-Type-Options": "nosniff"},
        )


class VehiclePhotoView(HomeAssistantView):
    """POST an own photo of the car (shown instead of the integration's), DELETE removes it."""

    url = "/api/car_costs/vehicle/photo/{entry_id}"
    name = "api:car_costs:vehicle:photo"
    requires_auth = True

    async def post(self, request: web.Request, entry_id: str) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        try:
            tracker = _tracker(hass, entry_id)
        except ServiceValidationError:
            return self.json_message(text(hass, "car_not_found"), 404)
        reader = await request.multipart()
        field = await reader.next()
        if not isinstance(field, BodyPartReader) or field.name != "file":
            return self.json_message(text(hass, "missing_file"), 400)
        filename = (field.filename or "car.jpg").lower()
        if not filename.endswith(PHOTO_SUFFIXES):
            return self.json_message(text(hass, "file_not_allowed", path=filename[-40:]), 415)
        content = bytearray()
        while chunk := await field.read_chunk():
            content.extend(chunk)
            if len(content) > MAX_PHOTO:
                return self.json_message(text(hass, "file_too_large"), 413)
        media_id, _mime = await async_save_image(hass, bytes(content), filename, entry_id)
        tracker.set_car_photo(media_id)
        return self.json({"status": "ok"})

    async def delete(self, request: web.Request, entry_id: str) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        try:
            tracker = _tracker(hass, entry_id)
        except ServiceValidationError:
            return self.json_message(text(hass, "car_not_found"), 404)
        tracker.set_car_photo(None)
        return self.json({"status": "ok"})


@websocket_command(
    {vol.Required("type"): "car_costs/vehicle_subscribe", vol.Optional("config_entry_id"): str}
)
@callback
def ws_vehicle_subscribe(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """The car's state now and after every change of one of its entities (and of no other)."""
    try:
        tracker = _tracker(hass, msg.get("config_entry_id"))
    except ServiceValidationError:
        connection.send_error(msg["id"], "not_found", text(hass, "car_not_found"))
        return

    @callback
    def send() -> None:
        connection.send_message(event_message(msg["id"], panel_state(tracker)))

    @callback
    def changed(_event: Event[EventStateChangedData]) -> None:
        send()

    ids = vehicle.entity_ids(vehicle.roles_of(tracker))
    unsubs = [tracker.async_add_activity_listener(send)]
    if ids:
        unsubs.append(async_track_state_change_event(hass, ids, changed))

    @callback
    def stop() -> None:
        for unsub in unsubs:
            unsub()

    connection.subscriptions[msg["id"]] = stop
    connection.send_result(msg["id"])
    send()


def register(hass: HomeAssistant) -> None:
    for view in (
        VehicleView,
        VehicleCommandView,
        VehicleImageView,
        VehiclePhotoView,
        MapView,
        ArrivalView,
        PlacesView,
        TileView,
        QrCheckView,
        PointLiveView,
    ):
        hass.http.register_view(view())
    async_register_command(hass, ws_vehicle_subscribe)
