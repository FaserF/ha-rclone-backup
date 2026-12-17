"""Authenticated admin-only HTTP endpoints for the Cloud Drive Web UI."""

from __future__ import annotations

import posixpath
from collections.abc import AsyncIterator
from datetime import timedelta
from typing import Any
from urllib.parse import quote, unquote

from aiohttp import BodyPartReader, web
from homeassistant.components.http import HomeAssistantView
from homeassistant.components.http.auth import async_sign_path
from homeassistant.core import HomeAssistant

from .api import RcloneError
from .const import (
    CONF_STREAM_GATEWAY_URL,
    DATA_COORDINATOR_MAP,
    DATA_HTTP_REGISTERED,
)
from .coordinator import RcloneBackupCoordinator
from .drive_api import (
    async_delete_path,
    async_list_directory,
    async_mkdir,
    async_move,
    async_open_file_stream,
    async_search,
    async_upload_stream_to_path,
    classify_mime_and_category,
    is_protected_path,
    is_within_path,
    normalize_drive_path,
)
from .drive_trash import async_soft_delete
from .http_common import (
    build_breadcrumbs,
    get_coordinator,
    map_drive_error,
    parse_json_body,
    quota_dict,
    require_admin,
    trash_settings,
)
from .http_trash_views import TRASH_VIEWS

_ACTIVE_SCRIPT_MIME_EXTS = {".html", ".htm", ".xhtml", ".js", ".mjs", ".xml"}
_SAFE_INLINE_SANDBOX_CSP = (
    "sandbox; default-src 'none'; img-src 'self' data:; "
    "media-src 'self'; style-src 'unsafe-inline'"
)


class RcloneEntriesView(HomeAssistantView):
    """List configured Rclone Backup entries for the Cloud Drive UI."""

    url = "/api/rclone_backup/entries"
    name = "api:rclone_backup:entries"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        """Return configured entries and storage quota metadata."""
        require_admin(request)
        hass: HomeAssistant = request.app["hass"]
        coordinators: dict[str, RcloneBackupCoordinator] = hass.data.get(
            DATA_COORDINATOR_MAP, {}
        )
        entries = []
        for entry_id, coord in coordinators.items():
            trash_enabled, trash_path = trash_settings(coord)
            gateway_url = str(
                coord.config_entry.options.get(
                    CONF_STREAM_GATEWAY_URL,
                    coord.config_entry.data.get(CONF_STREAM_GATEWAY_URL, ""),
                )
            ).strip()
            entries.append(
                {
                    "entry_id": entry_id,
                    "title": coord.config_entry.title,
                    "backup_path": coord.client.backup_path,
                    "trash_enabled": trash_enabled,
                    "trash_path": trash_path,
                    "rc_enabled": coord.client.rc_enabled,
                    "stream_gateway_url": gateway_url or None,
                    "status": coord.data.status if coord.data else "unknown",
                    "quota": quota_dict(coord),
                }
            )
        return web.json_response({"entries": entries})


class RcloneListView(HomeAssistantView):
    """List files and folders for a given path."""

    url = "/api/rclone_backup/{entry_id}/list"
    name = "api:rclone_backup:list"
    requires_auth = True

    async def get(self, request: web.Request, entry_id: str) -> web.Response:
        """List directory contents."""
        require_admin(request)
        hass: HomeAssistant = request.app["hass"]
        coord = get_coordinator(hass, entry_id)
        trash_enabled, trash_path = trash_settings(coord)
        raw_path = request.query.get("path", "/")
        try:
            clean = normalize_drive_path(raw_path)
            items = await async_list_directory(
                coord.client,
                clean,
                backup_path=coord.client.backup_path,
                trash_path=trash_path,
            )
        except (ValueError, RcloneError) as exc:
            return map_drive_error(exc)
        return web.json_response(
            {
                "path": clean,
                "breadcrumbs": build_breadcrumbs(clean),
                "backup_path": coord.client.backup_path,
                "trash_enabled": trash_enabled,
                "trash_path": trash_path,
                "quota": quota_dict(coord),
                "items": [item.to_dict() for item in items],
            }
        )


class RcloneSearchView(HomeAssistantView):
    """Search files and directories inside the remote pool."""

    url = "/api/rclone_backup/{entry_id}/search"
    name = "api:rclone_backup:search"
    requires_auth = True

    async def get(self, request: web.Request, entry_id: str) -> web.Response:
        """Execute recursive search via RC or WebDAV fallback."""
        require_admin(request)
        hass: HomeAssistant = request.app["hass"]
        coord = get_coordinator(hass, entry_id)
        _, trash_path = trash_settings(coord)
        query = request.query.get("q", "")
        raw_path = request.query.get("path", "/")
        try:
            limit = int(request.query.get("limit", "100"))
            items = await async_search(
                coord.client,
                query,
                path=raw_path,
                backup_path=coord.client.backup_path,
                trash_path=trash_path,
                limit=limit,
            )
        except (ValueError, RcloneError) as exc:
            return map_drive_error(exc)
        return web.json_response(
            {"query": query, "items": [item.to_dict() for item in items]}
        )


class RcloneMkdirView(HomeAssistantView):
    """Create a new remote folder."""

    url = "/api/rclone_backup/{entry_id}/mkdir"
    name = "api:rclone_backup:mkdir"
    requires_auth = True

    async def post(self, request: web.Request, entry_id: str) -> web.Response:
        """Create a directory."""
        require_admin(request)
        hass: HomeAssistant = request.app["hass"]
        coord = get_coordinator(hass, entry_id)
        body = await parse_json_body(request)
        raw_path = str(body.get("path", ""))
        try:
            created = await async_mkdir(coord.client, raw_path)
        except (ValueError, RcloneError) as exc:
            return map_drive_error(exc)
        return web.json_response({"ok": True, "path": created}, status=201)


class RcloneMoveView(HomeAssistantView):
    """Rename or move a remote file or folder."""

    url = "/api/rclone_backup/{entry_id}/move"
    name = "api:rclone_backup:move"
    requires_auth = True

    async def post(self, request: web.Request, entry_id: str) -> web.Response:
        """Move or rename `src` to `dst`."""
        require_admin(request)
        hass: HomeAssistant = request.app["hass"]
        coord = get_coordinator(hass, entry_id)
        body = await parse_json_body(request)
        src = str(body.get("src", ""))
        dst = str(body.get("dst", ""))
        overwrite = bool(body.get("overwrite", False))
        confirm_protected = bool(body.get("confirm_protected", False))
        try:
            clean_src = normalize_drive_path(src)
            clean_dst = normalize_drive_path(dst)
            if (
                is_protected_path(clean_src, coord.client.backup_path)
                or is_protected_path(clean_dst, coord.client.backup_path)
            ) and not confirm_protected:
                return web.json_response(
                    {
                        "error": (
                            "Target is inside protected backup_path; "
                            "explicit confirmation required"
                        ),
                        "requires_protected_confirmation": True,
                    },
                    status=400,
                )
            moved = await async_move(
                coord.client, clean_src, clean_dst, overwrite=overwrite
            )
        except (ValueError, RcloneError) as exc:
            return map_drive_error(exc)
        return web.json_response({"ok": True, "path": moved})


class RcloneDeleteView(HomeAssistantView):
    """Soft-delete or permanently delete remote paths."""

    url = "/api/rclone_backup/{entry_id}/delete"
    name = "api:rclone_backup:delete"
    requires_auth = True

    async def post(self, request: web.Request, entry_id: str) -> web.Response:
        """Delete one or more paths (soft-trash by default when enabled)."""
        require_admin(request)
        hass: HomeAssistant = request.app["hass"]
        coord = get_coordinator(hass, entry_id)
        trash_enabled, trash_path = trash_settings(coord)
        body = await parse_json_body(request)
        raw_paths = body.get("paths")
        if not isinstance(raw_paths, list) or not raw_paths:
            return web.json_response({"error": "paths list is required"}, status=400)
        permanent = bool(body.get("permanent", False))
        confirm_protected = bool(body.get("confirm_protected", False))

        try:
            normalized = [normalize_drive_path(str(p)) for p in raw_paths]
            if (
                any(is_protected_path(p, coord.client.backup_path) for p in normalized)
                and not confirm_protected
            ):
                return web.json_response(
                    {
                        "error": (
                            "Selection includes protected backup_path items; "
                            "explicit confirmation required"
                        ),
                        "requires_protected_confirmation": True,
                    },
                    status=400,
                )
            results: list[dict[str, Any]] = []
            for p in normalized:
                use_trash = (
                    trash_enabled
                    and not permanent
                    and not is_within_path(p, trash_path)
                )
                if use_trash:
                    rec = await async_soft_delete(
                        coord.client, p, trash_path=trash_path
                    )
                    results.append({"path": p, "mode": "trashed", "trash": rec})
                else:
                    await async_delete_path(coord.client, p, trash_path=trash_path)
                    results.append({"path": p, "mode": "deleted"})
        except (ValueError, RcloneError) as exc:
            return map_drive_error(exc)
        return web.json_response({"ok": True, "results": results})


class RcloneSignView(HomeAssistantView):
    """Issue a short-lived signed HA URL for media/PDF/image previews and downloads."""

    url = "/api/rclone_backup/{entry_id}/sign"
    name = "api:rclone_backup:sign"
    requires_auth = True

    async def post(self, request: web.Request, entry_id: str) -> web.Response:
        """Return a 300s HA-signed URL for `/api/rclone_backup/{entry_id}/file`."""
        require_admin(request)
        hass: HomeAssistant = request.app["hass"]
        get_coordinator(hass, entry_id)
        body = await parse_json_body(request)
        raw_path = str(body.get("path", ""))
        download = bool(body.get("download", False))
        try:
            clean = normalize_drive_path(raw_path)
            if clean == "/":
                raise ValueError("Cannot sign root directory")
        except ValueError as exc:
            return map_drive_error(exc)
        dl_flag = "1" if download else "0"
        target = (
            f"/api/rclone_backup/{entry_id}/file"
            f"?path={quote(clean, safe='/')}&download={dl_flag}"
        )
        signed = async_sign_path(hass, target, timedelta(seconds=300))
        return web.json_response({"url": signed, "expires_in": 300})


class RcloneFileView(HomeAssistantView):
    """Stream file previews and downloads with Range support and XSS hardening."""

    url = "/api/rclone_backup/{entry_id}/file"
    name = "api:rclone_backup:file"
    requires_auth = True

    async def get(self, request: web.Request, entry_id: str) -> web.StreamResponse:
        """Stream file bytes from upstream WebDAV."""
        require_admin(request)
        hass: HomeAssistant = request.app["hass"]
        coord = get_coordinator(hass, entry_id)
        raw_path = request.query.get("path", "")
        download = request.query.get("download", "0") == "1"

        try:
            clean = normalize_drive_path(raw_path)
            status, upstream_headers, iterator = await async_open_file_stream(
                coord.client,
                clean,
                range_header=request.headers.get("Range"),
                if_range=request.headers.get("If-Range"),
            )
        except (ValueError, RcloneError) as exc:
            return map_drive_error(exc)

        basename = posixpath.basename(clean) or "download"
        ext = posixpath.splitext(basename)[1].lower()
        guessed_mime, _ = classify_mime_and_category(basename, is_dir=False)
        content_type = upstream_headers.get("Content-Type", guessed_mime)
        if not download and ext in _ACTIVE_SCRIPT_MIME_EXTS:
            content_type = "text/plain; charset=utf-8"

        mime_base = content_type.split(";", 1)[0].strip().lower()
        csp = (
            "default-src 'none'; frame-ancestors 'self'; object-src 'self'"
            if mime_base == "application/pdf" and not download
            else _SAFE_INLINE_SANDBOX_CSP
        )
        headers: dict[str, str] = {
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": csp,
            "Accept-Ranges": upstream_headers.get("Accept-Ranges", "bytes"),
            "Content-Type": content_type,
        }
        disposition = "attachment" if download else "inline"
        headers["Content-Disposition"] = (
            f"{disposition}; filename*=UTF-8''{quote(basename)}"
        )
        for passthrough in (
            "Content-Length",
            "Content-Range",
            "ETag",
            "Last-Modified",
        ):
            if val := upstream_headers.get(passthrough):
                headers[passthrough] = val

        resp = web.StreamResponse(status=status, headers=headers)
        try:
            await resp.prepare(request)
            if status != 416:
                async for chunk in iterator:
                    await resp.write(chunk)
            await resp.write_eof()
        finally:
            iterator.close()
        return resp


class RcloneUploadView(HomeAssistantView):
    """Stream incoming file uploads directly to upstream WebDAV."""

    url = "/api/rclone_backup/{entry_id}/upload"
    name = "api:rclone_backup:upload"
    requires_auth = True

    async def post(self, request: web.Request, entry_id: str) -> web.Response:
        """Accept raw binary stream or multipart upload into target directory."""
        require_admin(request)
        hass: HomeAssistant = request.app["hass"]
        coord = get_coordinator(hass, entry_id)
        _, trash_path = trash_settings(coord)

        raw_dir = request.query.get("dir", "/")
        raw_filename = request.query.get("filename") or unquote(
            request.headers.get("X-Filename", "")
        )

        try:
            target_dir = normalize_drive_path(raw_dir)
            if is_within_path(target_dir, trash_path):
                raise ValueError("Cannot upload directly into the trash directory")

            if request.content_type == "multipart/form-data":
                reader = await request.multipart()
                file_part: BodyPartReader | None = None
                while (part := await reader.next()) is not None:
                    if not isinstance(part, BodyPartReader):
                        continue
                    if part.name == "dir":
                        target_dir = normalize_drive_path(await part.text())
                        if is_within_path(target_dir, trash_path):
                            raise ValueError(
                                "Cannot upload directly into the trash directory"
                            )
                    elif part.name == "file":
                        file_part = part
                        if not raw_filename and part.filename:
                            raw_filename = part.filename
                        break
                if file_part is None:
                    raise ValueError("Multipart upload missing 'file' field")
                selected_part = file_part

                async def _open_multipart() -> AsyncIterator[bytes]:
                    async def _gen() -> AsyncIterator[bytes]:
                        while chunk := await selected_part.read_chunk(65536):
                            yield chunk

                    return _gen()

                dest_path, bytes_written = await async_upload_stream_to_path(
                    coord.client,
                    target_dir,
                    raw_filename,
                    _open_multipart,
                )
            else:

                async def _open_raw() -> AsyncIterator[bytes]:
                    async def _gen() -> AsyncIterator[bytes]:
                        async for chunk in request.content.iter_chunked(65536):
                            yield chunk

                    return _gen()

                dest_path, bytes_written = await async_upload_stream_to_path(
                    coord.client,
                    target_dir,
                    raw_filename,
                    _open_raw,
                    content_type=request.headers.get(
                        "Content-Type", "application/octet-stream"
                    ),
                )
        except (ValueError, RcloneError) as exc:
            return map_drive_error(exc)

        return web.json_response(
            {"ok": True, "path": dest_path, "size": bytes_written},
            status=201,
        )


def async_register_http_views(hass: HomeAssistant) -> None:
    """Register Rclone Backup Cloud Drive HTTP views idempotently."""
    if getattr(hass, "http", None) is None:
        return
    if hass.data.get(DATA_HTTP_REGISTERED):
        return
    view_classes: tuple[type[HomeAssistantView], ...] = (
        RcloneEntriesView,
        RcloneListView,
        RcloneSearchView,
        RcloneMkdirView,
        RcloneMoveView,
        RcloneDeleteView,
        *TRASH_VIEWS,
        RcloneSignView,
        RcloneFileView,
        RcloneUploadView,
    )
    for view_cls in view_classes:
        hass.http.register_view(view_cls())
    hass.data[DATA_HTTP_REGISTERED] = True
