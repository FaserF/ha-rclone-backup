"""Admin-only HTTP views for soft-trash management."""

from __future__ import annotations

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant

from .api import RcloneError
from .drive_trash import (
    async_delete_trash_item,
    async_empty_trash,
    async_list_trash,
    async_restore_trash,
)
from .http_common import (
    get_coordinator,
    map_drive_error,
    parse_json_body,
    require_admin,
    trash_settings,
)


class RcloneTrashView(HomeAssistantView):
    """List soft-deleted items."""

    url = "/api/rclone_backup/{entry_id}/trash"
    name = "api:rclone_backup:trash"
    requires_auth = True

    async def get(self, request: web.Request, entry_id: str) -> web.Response:
        """List items in soft-trash."""
        require_admin(request)
        hass: HomeAssistant = request.app["hass"]
        coord = get_coordinator(hass, entry_id)
        trash_enabled, trash_path = trash_settings(coord)
        try:
            items = await async_list_trash(coord.client, trash_path=trash_path)
        except (ValueError, RcloneError) as exc:
            return map_drive_error(exc)
        return web.json_response(
            {"enabled": trash_enabled, "trash_path": trash_path, "items": items}
        )


class RcloneTrashRestoreView(HomeAssistantView):
    """Restore an item from soft-trash."""

    url = "/api/rclone_backup/{entry_id}/trash/restore"
    name = "api:rclone_backup:trash_restore"
    requires_auth = True

    async def post(self, request: web.Request, entry_id: str) -> web.Response:
        """Restore item by trash ID."""
        require_admin(request)
        hass: HomeAssistant = request.app["hass"]
        coord = get_coordinator(hass, entry_id)
        _, trash_path = trash_settings(coord)
        body = await parse_json_body(request)
        trash_id = str(body.get("id", ""))
        overwrite = bool(body.get("overwrite", False))
        try:
            restored = await async_restore_trash(
                coord.client, trash_id, trash_path=trash_path, overwrite=overwrite
            )
        except (ValueError, RcloneError) as exc:
            return map_drive_error(exc)
        return web.json_response({"ok": True, "restored_path": restored})


class RcloneTrashEmptyView(HomeAssistantView):
    """Permanently empty the soft-trash folder."""

    url = "/api/rclone_backup/{entry_id}/trash/empty"
    name = "api:rclone_backup:trash_empty"
    requires_auth = True

    async def post(self, request: web.Request, entry_id: str) -> web.Response:
        """Delete all soft-trashed items."""
        require_admin(request)
        hass: HomeAssistant = request.app["hass"]
        coord = get_coordinator(hass, entry_id)
        _, trash_path = trash_settings(coord)
        try:
            removed = await async_empty_trash(coord.client, trash_path=trash_path)
        except (ValueError, RcloneError) as exc:
            return map_drive_error(exc)
        return web.json_response({"ok": True, "removed": removed})


class RcloneTrashDeleteView(HomeAssistantView):
    """Permanently delete a single soft-trashed item."""

    url = "/api/rclone_backup/{entry_id}/trash/delete"
    name = "api:rclone_backup:trash_delete"
    requires_auth = True

    async def post(self, request: web.Request, entry_id: str) -> web.Response:
        """Delete one item and its metadata from soft-trash."""
        require_admin(request)
        hass: HomeAssistant = request.app["hass"]
        coord = get_coordinator(hass, entry_id)
        _, trash_path = trash_settings(coord)
        body = await parse_json_body(request)
        trash_id = str(body.get("id", ""))
        try:
            await async_delete_trash_item(coord.client, trash_id, trash_path=trash_path)
        except (ValueError, RcloneError) as exc:
            return map_drive_error(exc)
        return web.json_response({"ok": True})


TRASH_VIEWS: tuple[type[HomeAssistantView], ...] = (
    RcloneTrashView,
    RcloneTrashRestoreView,
    RcloneTrashEmptyView,
    RcloneTrashDeleteView,
)
