"""Rclone RC JSON API helpers extracted from RcloneApiClient."""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable
from typing import Any

from .exceptions import RcloneConnectionError, format_exception
from .models import RcloneQuotaData
from .webdav_xml import to_int_or_none

RequestFn = Callable[..., Awaitable[tuple[int, dict[str, str], bytes]]]


def normalize_rc_prefix(rc_path: str) -> str:
    """Normalize an Rclone RC URL path prefix."""
    stripped = "/".join(part for part in rc_path.split("/") if part)
    return f"/{stripped}" if stripped else ""


async def async_resolve_rc_fs(
    request_fn: RequestFn,
    rc_url_fn: Callable[[str], str],
    remote_name: str,
    resolved_remote: str | None,
) -> str | None:
    """Return configured or auto-discovered Rclone RC filesystem name."""
    if remote_name:
        return remote_name if remote_name.endswith(":") else f"{remote_name}:"
    if resolved_remote:
        return resolved_remote
    status, _, body = await request_fn(
        "POST", rc_url_fn("config/listremotes"), json_body={}
    )
    if status != 200:
        return None
    try:
        remotes = json.loads(body.decode("utf-8")).get("remotes") or []
        if remotes:
            first = str(remotes[0])
            return first if first.endswith(":") else f"{first}:"
    except (ValueError, UnicodeDecodeError):
        return None
    return None


async def async_get_quota(
    request_fn: RequestFn,
    rc_url_fn: Callable[[str], str],
    resolve_fs_fn: Callable[[], Awaitable[str | None]],
    target_fs: str,
) -> RcloneQuotaData | None:
    """Query Rclone RC `/operations/about` JSON API for pool quota metrics."""
    req_body: dict[str, Any] = (
        {"fs": target_fs if target_fs.endswith(":") else f"{target_fs}:"}
        if target_fs
        else {}
    )
    status, _, body = await request_fn(
        "POST", rc_url_fn("operations/about"), json_body=req_body
    )
    if status == 400 and not target_fs:
        discovered = await resolve_fs_fn()
        if discovered:
            status, _, body = await request_fn(
                "POST",
                rc_url_fn("operations/about"),
                json_body={"fs": discovered},
            )
    if status in (400, 404, 405, 501):
        return None
    if status >= 400:
        raise RcloneConnectionError(
            f"Rclone RC operations/about failed with HTTP {status}"
        )
    try:
        payload = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise RcloneConnectionError(
            f"Invalid JSON from Rclone RC operations/about: {format_exception(exc)}"
        ) from exc

    return RcloneQuotaData(
        total=to_int_or_none(payload.get("total")),
        used=to_int_or_none(payload.get("used")),
        free=to_int_or_none(payload.get("free")),
        trashed=to_int_or_none(payload.get("trashed")),
        other=to_int_or_none(payload.get("other")),
    )


async def async_get_version(
    request_fn: RequestFn,
    rc_url_fn: Callable[[str], str],
) -> str | None:
    """Query Rclone RC `/core/version` for Rclone server version string."""
    status, _, body = await request_fn("POST", rc_url_fn("core/version"), json_body={})
    if status != 200:
        return None
    try:
        payload = json.loads(body.decode("utf-8"))
        ver = payload.get("version")
        return str(ver) if ver else None
    except (ValueError, UnicodeDecodeError):
        return None


async def async_rc_post(
    request_fn: RequestFn,
    rc_url_fn: Callable[[str], str],
    endpoint: str,
    json_body: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute an Rclone RC JSON POST call and return the parsed dict."""
    status, _, body = await request_fn(
        "POST", rc_url_fn(endpoint), json_body=json_body or {}
    )
    if status >= 400:
        raise RcloneConnectionError(f"Rclone RC {endpoint} failed with HTTP {status}")
    try:
        payload = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise RcloneConnectionError(
            f"Invalid JSON from Rclone RC {endpoint}: {format_exception(exc)}"
        ) from exc
    if not isinstance(payload, dict):
        raise RcloneConnectionError(f"Unexpected RC {endpoint} response type")
    return payload
