"""Shared request/response helpers for Rclone Backup HTTP views."""

from __future__ import annotations

from typing import Any

from aiohttp import web
from homeassistant.core import HomeAssistant

from .api import RcloneAuthError, RcloneError, RcloneNotFoundError
from .const import (
    CONF_TRASH_ENABLED,
    CONF_TRASH_PATH,
    DATA_COORDINATOR_MAP,
    DEFAULT_TRASH_ENABLED,
    DEFAULT_TRASH_PATH,
)
from .coordinator import RcloneBackupCoordinator
from .drive_api import normalize_drive_path


def require_admin(request: web.Request) -> None:
    """Enforce Home Assistant administrator privileges on drive endpoints."""
    user = request.get("hass_user")
    if user is None or not user.is_admin:
        raise web.HTTPForbidden(text="Administrator access required")


def get_coordinator(hass: HomeAssistant, entry_id: str) -> RcloneBackupCoordinator:
    """Resolve coordinator by config entry ID or raise HTTP 404."""
    coordinators: dict[str, RcloneBackupCoordinator] = hass.data.get(
        DATA_COORDINATOR_MAP, {}
    )
    coord = coordinators.get(entry_id)
    if coord is None:
        raise web.HTTPNotFound(text=f"Unknown entry_id: {entry_id}")
    return coord


def trash_settings(coord: RcloneBackupCoordinator) -> tuple[bool, str]:
    """Return `(trash_enabled, normalized_trash_path)` from config entry options."""
    opts = coord.config_entry.options
    enabled = bool(opts.get(CONF_TRASH_ENABLED, DEFAULT_TRASH_ENABLED))
    trash_path = normalize_drive_path(
        str(opts.get(CONF_TRASH_PATH, DEFAULT_TRASH_PATH))
    )
    return enabled, trash_path


def quota_dict(coord: RcloneBackupCoordinator) -> dict[str, Any] | None:
    """Serialize coordinator quota snapshot if available."""
    quota = coord.data.quota if coord.data else None
    if quota is None:
        return None
    return {
        "total": quota.total,
        "used": quota.used,
        "free": quota.free,
        "trashed": quota.trashed,
        "free_percent": quota.free_percent,
    }


def build_breadcrumbs(path: str) -> list[dict[str, str]]:
    """Build clickable breadcrumb segments for a normalized path."""
    crumbs = [{"name": "My Drive", "path": "/"}]
    if path == "/":
        return crumbs
    acc = ""
    for part in path.strip("/").split("/"):
        acc = f"{acc}/{part}"
        crumbs.append({"name": part, "path": acc})
    return crumbs


async def parse_json_body(request: web.Request) -> dict[str, Any]:
    """Parse JSON request object or raise HTTP 400."""
    try:
        data = await request.json()
    except ValueError as exc:
        raise web.HTTPBadRequest(text="Invalid JSON payload") from exc
    if not isinstance(data, dict):
        raise web.HTTPBadRequest(text="JSON object expected")
    return data


def map_drive_error(exc: Exception) -> web.Response:
    """Translate domain/upstream errors into structured JSON HTTP responses."""
    if isinstance(exc, ValueError):
        return web.json_response({"error": str(exc)}, status=400)
    if isinstance(exc, RcloneNotFoundError):
        return web.json_response({"error": str(exc)}, status=404)
    if isinstance(exc, RcloneAuthError):
        return web.json_response(
            {"error": "Upstream authentication failed"}, status=502
        )
    if isinstance(exc, RcloneError):
        return web.json_response({"error": str(exc)}, status=502)
    return web.json_response({"error": "Unexpected error"}, status=500)
