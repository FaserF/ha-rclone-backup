"""Full-remote WebDAV and Rclone RC file operations for the Cloud Drive UI."""

from __future__ import annotations

import logging
import mimetypes
import posixpath
import re
from collections import deque
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from .api import RcloneConnectionError, RcloneError, RcloneNotFoundError
from .exceptions import format_exception
from .webdav_xml import (
    WebDavEntry,
    parse_propfind_entries,
    webdav_ensure_path,
    webdav_list_dir_entries,
)

if TYPE_CHECKING:
    from .api import RcloneApiClient
    from .exceptions import ResponseStreamIterator

LOGGER = logging.getLogger(__name__)
TRASH_ID_RE = re.compile(r"^[0-9]+_[0-9a-f]{8}$")

_IMAGE_EXTS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".webp",
    ".bmp",
    ".svg",
    ".avif",
    ".ico",
}
_VIDEO_EXTS = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".m4v", ".ts", ".ogv"}
_AUDIO_EXTS = {".mp3", ".flac", ".wav", ".ogg", ".m4a", ".aac", ".opus", ".wma"}
_TEXT_EXTS = {
    ".txt",
    ".md",
    ".markdown",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".ini",
    ".cfg",
    ".conf",
    ".log",
    ".csv",
    ".tsv",
    ".py",
    ".js",
    ".ts",
    ".jsx",
    ".tsx",
    ".css",
    ".html",
    ".htm",
    ".xml",
    ".sh",
    ".bash",
    ".sql",
    ".env",
}
_ARCHIVE_EXTS = {".zip", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar"}

_EXTRA_MIME_MAP = {
    ".md": "text/markdown",
    ".markdown": "text/markdown",
    ".yaml": "application/yaml",
    ".yml": "application/yaml",
    ".toml": "application/toml",
    ".log": "text/plain",
    ".ini": "text/plain",
    ".conf": "text/plain",
    ".mkv": "video/x-matroska",
    ".ts": "video/mp2t",
    ".webp": "image/webp",
    ".flac": "audio/flac",
    ".opus": "audio/opus",
}


@dataclass(frozen=True, slots=True)
class DriveItem:
    """Single file or directory item exposed to the Cloud Drive Web UI."""

    name: str
    path: str
    is_dir: bool
    size: int
    mtime: float
    mime_type: str
    category: str
    is_protected: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Serialize item to a JSON-compatible dictionary."""
        return asdict(self)


def normalize_drive_path(path: str) -> str:
    """Validate and normalize a POSIX remote path, rejecting traversal."""
    if not isinstance(path, str):
        raise ValueError("Path must be a string")
    if "\x00" in path or "\\" in path:
        raise ValueError("Invalid path characters")
    if any(ord(ch) < 32 for ch in path):
        raise ValueError("Control characters are not allowed in paths")
    parts: list[str] = []
    for seg in path.split("/"):
        if not seg:
            continue
        if seg in (".", ".."):
            raise ValueError("Path traversal segments are not allowed")
        parts.append(seg)
    return "/" + "/".join(parts) if parts else "/"


def sanitize_filename(filename: str) -> str:
    """Validate a single uploaded filename."""
    cleaned = filename.strip()
    if (
        not cleaned
        or cleaned in (".", "..")
        or "/" in cleaned
        or "\\" in cleaned
        or "\x00" in cleaned
        or any(ord(ch) < 32 for ch in cleaned)
    ):
        raise ValueError("Invalid filename")
    return cleaned


def is_protected_path(path: str, backup_path: str) -> bool:
    """Return True when path is equal to or nested inside backup_path."""
    clean = normalize_drive_path(path)
    clean_backup = normalize_drive_path(backup_path)
    if clean_backup == "/":
        return False
    return clean == clean_backup or clean.startswith(f"{clean_backup}/")


def is_within_path(path: str, base_path: str) -> bool:
    """Return True when path equals or is nested inside base_path."""
    clean = normalize_drive_path(path)
    clean_base = normalize_drive_path(base_path)
    if clean_base == "/":
        return True
    return clean == clean_base or clean.startswith(f"{clean_base}/")


def classify_mime_and_category(filename: str, *, is_dir: bool) -> tuple[str, str]:
    """Infer MIME type and UI category from filename."""
    if is_dir:
        return "inode/directory", "folder"
    ext = posixpath.splitext(filename)[1].lower()
    mime = _EXTRA_MIME_MAP.get(ext) or mimetypes.guess_type(filename)[0]
    if ext in _IMAGE_EXTS:
        return mime or "image/jpeg", "image"
    if ext == ".pdf" or mime == "application/pdf":
        return "application/pdf", "pdf"
    if ext in _VIDEO_EXTS:
        return mime or "video/mp4", "video"
    if ext in _AUDIO_EXTS:
        return mime or "audio/mpeg", "audio"
    if ext in _TEXT_EXTS or (mime is not None and mime.startswith("text/")):
        return mime or "text/plain", "text"
    if ext in _ARCHIVE_EXTS:
        return mime or "application/zip", "archive"
    return mime or "application/octet-stream", "file"


def _entry_to_drive_item(
    entry: WebDavEntry,
    parent_path: str,
    *,
    backup_path: str,
) -> DriveItem:
    child_path = (
        f"/{entry.name}" if parent_path == "/" else f"{parent_path}/{entry.name}"
    )
    mime_type, category = classify_mime_and_category(entry.name, is_dir=entry.is_dir)
    return DriveItem(
        name=entry.name,
        path=child_path,
        is_dir=entry.is_dir,
        size=entry.size,
        mtime=entry.mtime,
        mime_type=mime_type,
        category=category,
        is_protected=is_protected_path(child_path, backup_path),
    )


async def probe_entry(client: RcloneApiClient, clean_path: str) -> tuple[bool, int]:
    """Return (is_dir, size) for an existing WebDAV file or collection."""
    url = f"{client.base_url}{quote(clean_path, safe='/')}"
    status, _, body = await client.async_request_raw(
        "PROPFIND", url, headers={"Depth": "0"}
    )
    if status == 404:
        raise RcloneNotFoundError(f"Remote path not found: {clean_path}")
    if status not in (200, 207):
        raise RcloneConnectionError(
            f"WebDAV PROPFIND {clean_path} failed with HTTP {status}"
        )
    parent = posixpath.dirname(clean_path) or "/"
    entries = parse_propfind_entries(body, parent, error_cls=RcloneConnectionError)
    for entry in entries:
        if entry.name == posixpath.basename(clean_path):
            return entry.is_dir, entry.size
    return clean_path.endswith("/"), 0


async def async_list_directory(
    client: RcloneApiClient,
    path: str,
    *,
    backup_path: str = "/backups/homeassistant",
    trash_path: str = "/.trash",
    include_hidden: bool = False,
) -> list[DriveItem]:
    """List directory contents at `path` across the entire WebDAV remote."""
    clean = normalize_drive_path(path)
    clean_trash = normalize_drive_path(trash_path)
    entries = await webdav_list_dir_entries(client, clean)
    items: list[DriveItem] = []
    for entry in entries:
        child_path = f"/{entry.name}" if clean == "/" else f"{clean}/{entry.name}"
        if not include_hidden:
            if child_path == clean_trash or child_path == f"{clean_trash}/.meta":
                continue
        items.append(_entry_to_drive_item(entry, clean, backup_path=backup_path))
    items.sort(key=lambda item: (not item.is_dir, item.name.lower()))
    return items


async def async_mkdir(client: RcloneApiClient, path: str) -> str:
    """Create a directory at normalized `path` via WebDAV MKCOL."""
    clean = normalize_drive_path(path)
    if clean == "/":
        raise ValueError("Cannot create root directory")
    dir_url = f"{client.base_url}{quote(clean, safe='/')}/"
    probe_status, _, _ = await client.async_request_raw(
        "PROPFIND", dir_url, headers={"Depth": "0"}
    )
    if probe_status in (200, 207):
        raise RcloneError(f"Directory already exists: {clean}")

    parent = posixpath.dirname(clean) or "/"
    if parent != "/":
        await webdav_ensure_path(client, parent)

    status, _, _ = await client.async_request_raw("MKCOL", dir_url)
    if status not in (200, 201, 204):
        raise RcloneConnectionError(f"MKCOL {clean} failed with HTTP {status}")
    return clean


async def async_move(
    client: RcloneApiClient,
    src: str,
    dst: str,
    *,
    overwrite: bool = False,
) -> str:
    """Move or rename a file or directory via WebDAV MOVE."""
    clean_src = normalize_drive_path(src)
    clean_dst = normalize_drive_path(dst)
    if clean_src == "/" or clean_dst == "/":
        raise ValueError("Cannot move root directory")
    if clean_src == clean_dst:
        raise ValueError("Source and destination paths are identical")
    if clean_dst.startswith(f"{clean_src}/"):
        raise ValueError("Cannot move a folder inside itself")

    is_dir, _ = await probe_entry(client, clean_src)
    parent_dst = posixpath.dirname(clean_dst) or "/"
    if parent_dst != "/":
        await webdav_ensure_path(client, parent_dst)

    suffix = "/" if is_dir else ""
    src_url = f"{client.base_url}{quote(clean_src, safe='/')}{suffix}"
    dst_url = f"{client.base_url}{quote(clean_dst, safe='/')}{suffix}"
    status, _, _ = await client.async_request_raw(
        "MOVE",
        src_url,
        headers={
            "Destination": dst_url,
            "Overwrite": "T" if overwrite else "F",
        },
    )
    if status == 404:
        raise RcloneNotFoundError(f"Source path not found: {clean_src}")
    if status == 412:
        raise RcloneError(f"Destination already exists: {clean_dst}")
    if status not in (200, 201, 204):
        raise RcloneConnectionError(
            f"MOVE {clean_src} -> {clean_dst} failed with HTTP {status}"
        )
    return clean_dst


async def async_delete_path(
    client: RcloneApiClient,
    path: str,
    *,
    trash_path: str = "/.trash",
) -> None:
    """Permanently delete a remote file or folder via WebDAV DELETE."""
    clean = normalize_drive_path(path)
    clean_trash = normalize_drive_path(trash_path)
    if clean == "/" or clean == clean_trash:
        raise ValueError("Refusing to delete root or trash root directory")

    url = f"{client.base_url}{quote(clean, safe='/')}"
    status, _, _ = await client.async_request_raw("DELETE", url)
    if status == 404:
        raise RcloneNotFoundError(f"Remote path not found: {clean}")
    if status not in (200, 202, 204):
        raise RcloneConnectionError(f"DELETE {clean} failed with HTTP {status}")


def _parse_rc_mtime(value: Any) -> float:
    if not isinstance(value, str) or not value:
        return 0.0
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


async def async_search(
    client: RcloneApiClient,
    query: str,
    *,
    path: str = "/",
    backup_path: str = "/backups/homeassistant",
    trash_path: str = "/.trash",
    limit: int = 100,
) -> list[DriveItem]:
    """Search files and directories recursively using RC when available or WebDAV BFS."""
    needle = query.strip().lower()
    if not needle:
        return []
    clean_root = normalize_drive_path(path)
    clean_trash = normalize_drive_path(trash_path)
    capped = max(1, min(limit, 500))

    if client.rc_enabled:
        rc_fs = await client.async_resolve_rc_fs()
        if rc_fs:
            try:
                payload = await client.async_rc_post(
                    "operations/list",
                    {
                        "fs": rc_fs,
                        "remote": clean_root.lstrip("/"),
                        "opt": {"recurse": True},
                    },
                )
                raw_items = payload.get("list") or []
                matches: list[DriveItem] = []
                for entry in raw_items:
                    if not isinstance(entry, dict):
                        continue
                    rel = str(entry.get("Path") or entry.get("Name") or "").lstrip("/")
                    if not rel:
                        continue
                    full_path = (
                        f"/{rel}" if clean_root == "/" else f"{clean_root}/{rel}"
                    )
                    if is_within_path(full_path, clean_trash):
                        continue
                    name = str(entry.get("Name") or posixpath.basename(full_path))
                    if needle not in name.lower() and needle not in full_path.lower():
                        continue
                    is_dir = bool(entry.get("IsDir", False))
                    mime_type, category = classify_mime_and_category(
                        name, is_dir=is_dir
                    )
                    matches.append(
                        DriveItem(
                            name=name,
                            path=full_path,
                            is_dir=is_dir,
                            size=int(entry.get("Size") or 0),
                            mtime=_parse_rc_mtime(entry.get("ModTime")),
                            mime_type=mime_type,
                            category=category,
                            is_protected=is_protected_path(full_path, backup_path),
                        )
                    )
                    if len(matches) >= capped:
                        break
                matches.sort(key=lambda item: (not item.is_dir, item.name.lower()))
                return matches
            except RcloneError as exc:
                LOGGER.debug(
                    "RC operations/list search failed; falling back to WebDAV BFS: %s",
                    format_exception(exc),
                )

    # Fallback: depth-limited WebDAV BFS
    results: list[DriveItem] = []
    queue: deque[tuple[str, int]] = deque([(clean_root, 0)])
    scanned_dirs = 0
    while queue and len(results) < capped and scanned_dirs < 40:
        cur_dir, depth = queue.popleft()
        scanned_dirs += 1
        items = await async_list_directory(
            client,
            cur_dir,
            backup_path=backup_path,
            trash_path=clean_trash,
        )
        for item in items:
            if needle in item.name.lower():
                results.append(item)
                if len(results) >= capped:
                    break
            if item.is_dir and depth < 3:
                queue.append((item.path, depth + 1))
    results.sort(key=lambda item: (not item.is_dir, item.name.lower()))
    return results


async def async_open_file_stream(
    client: RcloneApiClient,
    path: str,
    *,
    range_header: str | None = None,
    if_range: str | None = None,
) -> tuple[int, dict[str, str], ResponseStreamIterator]:
    """Open a range-capable streaming download for `path`."""
    clean = normalize_drive_path(path)
    if clean == "/":
        raise ValueError("Cannot stream root directory")
    return await client.async_open_path_stream(
        clean, range_header=range_header, if_range=if_range
    )


async def async_upload_stream_to_path(
    client: RcloneApiClient,
    target_dir: str,
    filename: str,
    open_stream: Any,
    *,
    content_type: str = "application/octet-stream",
) -> tuple[str, int]:
    """Ensure target directory exists and stream bytes to WebDAV PUT."""
    clean_dir = normalize_drive_path(target_dir)
    clean_name = sanitize_filename(filename)
    if clean_dir != "/":
        await webdav_ensure_path(client, clean_dir)
    dest_path = f"/{clean_name}" if clean_dir == "/" else f"{clean_dir}/{clean_name}"
    written = await client.async_upload_path_stream(
        dest_path,
        open_stream,
        content_type=content_type,
        max_attempts=1,
    )
    return dest_path, written
