"""Soft-trash and restore operations for the Cloud Drive UI."""

from __future__ import annotations

import asyncio
import json
import logging
import posixpath
import time
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from .drive_api import (
    TRASH_ID_RE,
    async_delete_path,
    async_move,
    is_within_path,
    normalize_drive_path,
    probe_entry,
    sanitize_filename,
)
from .exceptions import RcloneError, RcloneNotFoundError, format_exception
from .webdav_xml import (
    webdav_download_bytes,
    webdav_ensure_path,
    webdav_list_dir_entries,
    webdav_upload_bytes,
)

if TYPE_CHECKING:
    from .api import RcloneApiClient

LOGGER = logging.getLogger(__name__)


async def async_soft_delete(
    client: RcloneApiClient,
    path: str,
    *,
    trash_path: str = "/.trash",
) -> dict[str, Any]:
    """Move a file or folder to the soft-trash folder with restore metadata."""
    clean = normalize_drive_path(path)
    clean_trash = normalize_drive_path(trash_path)
    if clean == "/" or is_within_path(clean, clean_trash):
        raise ValueError("Cannot soft-delete root or items already in trash")

    is_dir, size = await probe_entry(client, clean)
    trash_id = f"{int(time.time())}_{uuid4().hex[:8]}"
    basename = posixpath.basename(clean)
    target_dir = f"{clean_trash}/{trash_id}"
    meta_dir = f"{clean_trash}/.meta"
    await webdav_ensure_path(client, target_dir)
    await webdav_ensure_path(client, meta_dir)

    trashed_path = f"{target_dir}/{basename}"
    await async_move(client, clean, trashed_path, overwrite=True)

    record = {
        "id": trash_id,
        "original_path": clean,
        "name": basename,
        "is_dir": is_dir,
        "size": size,
        "deleted_at": datetime.now(UTC).isoformat(),
    }
    meta_bytes = json.dumps(record, indent=2).encode("utf-8")
    await webdav_upload_bytes(client, f"{meta_dir}/{trash_id}.json", meta_bytes)
    return record


async def async_list_trash(
    client: RcloneApiClient,
    *,
    trash_path: str = "/.trash",
) -> list[dict[str, Any]]:
    """List soft-deleted items from `{trash_path}/.meta`."""
    clean_trash = normalize_drive_path(trash_path)
    meta_dir = f"{clean_trash}/.meta"
    entries = await webdav_list_dir_entries(client, meta_dir)
    sem = asyncio.Semaphore(8)

    async def _read_meta(name: str) -> dict[str, Any] | None:
        async with sem:
            try:
                raw = await webdav_download_bytes(client, f"{meta_dir}/{name}")
                parsed = json.loads(raw.decode("utf-8"))
            except (RcloneError, ValueError, UnicodeDecodeError):
                return None
        if not isinstance(parsed, dict) or not parsed.get("id"):
            return None
        return parsed

    tasks = [
        _read_meta(entry.name)
        for entry in entries
        if not entry.is_dir and entry.name.endswith(".json")
    ]
    results = [rec for rec in await asyncio.gather(*tasks) if rec is not None]
    results.sort(key=lambda item: str(item.get("deleted_at", "")), reverse=True)
    return results


async def async_restore_trash(
    client: RcloneApiClient,
    trash_id: str,
    *,
    trash_path: str = "/.trash",
    overwrite: bool = False,
) -> str:
    """Restore a soft-deleted item to its original path (with collision safety)."""
    if not TRASH_ID_RE.match(trash_id):
        raise ValueError("Invalid trash item identifier")
    clean_trash = normalize_drive_path(trash_path)
    meta_path = f"{clean_trash}/.meta/{trash_id}.json"
    raw = await webdav_download_bytes(client, meta_path)
    record = json.loads(raw.decode("utf-8"))
    original_path = normalize_drive_path(str(record["original_path"]))
    basename = sanitize_filename(str(record["name"]))
    trashed_item_path = f"{clean_trash}/{trash_id}/{basename}"

    target_path = original_path
    try:
        await async_move(client, trashed_item_path, target_path, overwrite=overwrite)
    except RcloneError as err:
        if "already exists" not in str(err).lower() or overwrite:
            raise
        stem, ext = posixpath.splitext(original_path)
        target_path = f"{stem} (restored {trash_id}){ext}"
        await async_move(client, trashed_item_path, target_path, overwrite=False)

    await async_delete_path(client, meta_path, trash_path=clean_trash)
    try:
        await async_delete_path(
            client, f"{clean_trash}/{trash_id}", trash_path=clean_trash
        )
    except RcloneError as exc:
        LOGGER.debug(
            "Ignoring trash folder cleanup error for %s/%s: %s",
            clean_trash,
            trash_id,
            format_exception(exc),
        )
    return target_path


async def async_empty_trash(
    client: RcloneApiClient,
    *,
    trash_path: str = "/.trash",
) -> int:
    """Delete all items and metadata inside the soft-trash folder."""
    clean_trash = normalize_drive_path(trash_path)
    entries = await webdav_list_dir_entries(client, clean_trash)
    removed = 0
    for entry in entries:
        child = f"{clean_trash}/{entry.name}"
        try:
            await async_delete_path(client, child, trash_path=clean_trash)
            if entry.name != ".meta":
                removed += 1
        except RcloneNotFoundError:
            continue
    return removed


async def async_delete_trash_item(
    client: RcloneApiClient,
    trash_id: str,
    *,
    trash_path: str = "/.trash",
) -> None:
    """Permanently delete a single soft-trashed item and its metadata sidecar."""
    if not TRASH_ID_RE.match(trash_id):
        raise ValueError("Invalid trash item identifier")
    clean_trash = normalize_drive_path(trash_path)
    await async_delete_path(client, f"{clean_trash}/{trash_id}", trash_path=clean_trash)
    try:
        await async_delete_path(
            client, f"{clean_trash}/.meta/{trash_id}.json", trash_path=clean_trash
        )
    except RcloneNotFoundError as exc:
        LOGGER.debug(
            "Metadata sidecar already absent for trash item %s: %s",
            trash_id,
            format_exception(exc),
        )
