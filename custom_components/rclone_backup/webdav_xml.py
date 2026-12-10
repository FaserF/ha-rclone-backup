"""WebDAV XML PROPFIND parsing helpers."""

from __future__ import annotations

import posixpath
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from typing import TYPE_CHECKING, Any
from urllib.parse import quote, unquote, urlparse

if TYPE_CHECKING:
    from .api import RcloneApiClient


@dataclass(frozen=True, slots=True)
class WebDavEntry:
    """Single file or directory entry returned by WebDAV PROPFIND."""

    name: str
    is_dir: bool
    size: int
    mtime: float


def to_int_or_none(value: Any) -> int | None:
    """Safely coerce a value to int or return None."""
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _parse_http_mtime(value: str | None) -> float:
    if not value:
        return 0.0
    try:
        return parsedate_to_datetime(value).timestamp()
    except (TypeError, ValueError, IndexError):
        return 0.0


def parse_propfind_entries(
    xml_bytes: bytes, target_dir: str, *, error_cls: type[Exception] = ValueError
) -> list[WebDavEntry]:
    """Safely parse WebDAV PROPFIND multistatus XML without DTD/entity expansion."""
    if b"<!DOCTYPE" in xml_bytes or b"<!ENTITY" in xml_bytes:
        raise error_cls("Rejected unsafe XML payload from WebDAV server")
    end_match = re.search(rb"</(?:[A-Za-z0-9_-]+:)?multistatus>", xml_bytes)
    if end_match is not None:
        xml_bytes = xml_bytes[: end_match.end()]
    try:
        root = ET.fromstring(xml_bytes)  # noqa: S314
    except ET.ParseError as exc:
        raise error_cls(f"Malformed WebDAV PROPFIND XML: {exc}") from exc

    target_norm = target_dir.rstrip("/") or "/"
    entries: list[WebDavEntry] = []
    for resp_el in root.findall(".//{DAV:}response"):
        href_el = resp_el.find("{DAV:}href")
        if href_el is None or not href_el.text:
            continue
        parsed_path = unquote(urlparse(href_el.text).path)
        clean_path = parsed_path.rstrip("/") or "/"
        if clean_path == target_norm.rstrip("/") or (
            target_norm == "/" and clean_path == "/"
        ):
            continue
        is_dir = (
            resp_el.find(".//{DAV:}resourcetype/{DAV:}collection") is not None
            or parsed_path.endswith("/")
        )
        name = posixpath.basename(clean_path)
        if not name:
            continue
        size_el = resp_el.find(".//{DAV:}getcontentlength")
        mtime_el = resp_el.find(".//{DAV:}getlastmodified")
        entries.append(
            WebDavEntry(
                name=name,
                is_dir=is_dir,
                size=to_int_or_none(size_el.text if size_el is not None else None) or 0,
                mtime=_parse_http_mtime(
                    mtime_el.text if mtime_el is not None else None
                ),
            )
        )
    return entries


def parse_propfind_files(
    xml_bytes: bytes, target_dir: str, *, error_cls: type[Exception] = ValueError
) -> dict[str, int]:
    """Return non-directory filenames and byte sizes from WebDAV PROPFIND XML."""
    return {
        entry.name: entry.size
        for entry in parse_propfind_entries(xml_bytes, target_dir, error_cls=error_cls)
        if not entry.is_dir
    }


def _clean_path(path: str) -> str:
    cleaned = "/" + "/".join(part for part in path.split("/") if part and part != ".")
    return cleaned if cleaned != "/" else "/"


async def webdav_ensure_path(client: RcloneApiClient, remote_path: str) -> None:
    """Ensure an arbitrary WebDAV directory path exists recursively."""
    from .api import RcloneConnectionError

    segments = [seg for seg in remote_path.split("/") if seg]
    current = ""
    for seg in segments:
        current = f"{current}/{seg}"
        seg_url = f"{client.base_url}{quote(current, safe='/')}/"
        status, _, _ = await client.async_request_raw(
            "PROPFIND", seg_url, headers={"Depth": "0"}
        )
        if status in (200, 207):
            continue
        if status in (404, 405, 409):
            mk_status, _, _ = await client.async_request_raw("MKCOL", seg_url)
            if mk_status not in (200, 201, 204, 301, 405):
                raise RcloneConnectionError(
                    f"Failed to create directory {current} (HTTP {mk_status})"
                )
            continue
        raise RcloneConnectionError(
            f"Unexpected HTTP {status} probing directory {current}"
        )


async def webdav_list_dir_entries(
    client: RcloneApiClient, remote_path: str
) -> list[WebDavEntry]:
    """List files and subdirectories in an arbitrary WebDAV directory."""
    from .api import RcloneConnectionError

    clean = _clean_path(remote_path)
    dir_url = f"{client.base_url}{quote(clean.rstrip('/'), safe='/')}/"
    propfind_xml = (
        '<?xml version="1.0" encoding="utf-8" ?>'
        '<D:propfind xmlns:D="DAV:">'
        "<D:prop><D:resourcetype/><D:getcontentlength/><D:getlastmodified/></D:prop>"
        "</D:propfind>"
    )
    status, _, body = await client.async_request_raw(
        "PROPFIND",
        dir_url,
        headers={"Depth": "1", "Content-Type": "application/xml; charset=utf-8"},
        data=propfind_xml.encode("utf-8"),
    )
    if status == 404:
        return []
    if status not in (200, 207):
        raise RcloneConnectionError(
            f"WebDAV PROPFIND {clean} failed with HTTP {status}"
        )
    return parse_propfind_entries(body, clean, error_cls=RcloneConnectionError)


async def webdav_upload_bytes(
    client: RcloneApiClient, remote_full_path: str, content: bytes
) -> None:
    """Upload raw bytes to an arbitrary WebDAV path, creating parent dirs."""
    from .api import RcloneConnectionError

    clean = _clean_path(remote_full_path)
    parent = clean.rsplit("/", 1)[0] or "/"
    if parent != "/":
        await webdav_ensure_path(client, parent)
    url = f"{client.base_url}{quote(clean, safe='/')}"
    status, _, _ = await client.async_request_raw(
        "PUT",
        url,
        headers={"Content-Type": "application/octet-stream"},
        data=content,
    )
    if status not in (200, 201, 204):
        raise RcloneConnectionError(f"PUT {clean} failed with HTTP {status}")


async def webdav_download_bytes(
    client: RcloneApiClient, remote_full_path: str
) -> bytes:
    """Download raw bytes from an arbitrary WebDAV path."""
    from .api import RcloneConnectionError, RcloneNotFoundError

    clean = _clean_path(remote_full_path)
    url = f"{client.base_url}{quote(clean, safe='/')}"
    status, _, body = await client.async_request_raw("GET", url)
    if status == 404:
        raise RcloneNotFoundError(f"Remote file not found: {clean}")
    if status >= 400:
        raise RcloneConnectionError(f"GET {clean} failed with HTTP {status}")
    return body
