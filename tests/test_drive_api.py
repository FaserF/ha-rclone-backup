"""Tests for full-remote Drive API and soft-trash operations."""

from __future__ import annotations

import posixpath
import xml.etree.ElementTree as ET
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from email.utils import format_datetime
from typing import Any
from urllib.parse import unquote, urlparse

import pytest

from custom_components.rclone_backup.api import RcloneApiClient, RcloneError
from custom_components.rclone_backup.drive_api import (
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
    sanitize_filename,
)
from custom_components.rclone_backup.drive_trash import (
    async_delete_trash_item,
    async_empty_trash,
    async_list_trash,
    async_restore_trash,
    async_soft_delete,
)


class _FakeContent:
    def __init__(self, body: bytes) -> None:
        self._body = body
        self._sent = False

    async def readchunk(self) -> tuple[bytes, bool]:
        if self._sent:
            return b"", False
        self._sent = True
        return self._body, True

    async def iter_chunked(self, size: int) -> AsyncIterator[bytes]:
        for idx in range(0, len(self._body), size):
            yield self._body[idx : idx + size]


class _FakeResponse:
    def __init__(
        self, status: int, body: bytes = b"", headers: dict[str, str] | None = None
    ) -> None:
        self.status = status
        self._body = body
        self.headers = headers or {}
        self.content = _FakeContent(body)

    async def read(self) -> bytes:
        return self._body

    async def text(self) -> str:
        return self._body.decode("utf-8", errors="replace")

    def release(self) -> None:
        return None

    async def __aenter__(self) -> _FakeResponse:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None


class _FakeSession:
    def __init__(self, server: FakeWebDavServer) -> None:
        self._server = server

    def request(self, method: str, url: str, **kwargs: Any) -> _FakeResponse:
        return self._dispatch(method, url, **kwargs)

    def get(self, url: str, **kwargs: Any) -> _FakeAwaitableResponse:
        return _FakeAwaitableResponse(self._server, "GET", url, **kwargs)

    def put(self, url: str, **kwargs: Any) -> _FakeAwaitableResponse:
        return _FakeAwaitableResponse(self._server, "PUT", url, **kwargs)

    def _dispatch(self, method: str, url: str, **kwargs: Any) -> _FakeResponse:
        return self._server.handle_sync(method, url, **kwargs)


class _FakeAwaitableResponse:
    def __init__(
        self, server: FakeWebDavServer, method: str, url: str, **kwargs: Any
    ) -> None:
        self._server = server
        self._method = method
        self._url = url
        self._kwargs = kwargs

    def __await__(self) -> Any:
        return self._server.handle_async(
            self._method, self._url, **self._kwargs
        ).__await__()

    async def __aenter__(self) -> _FakeResponse:
        return await self._server.handle_async(self._method, self._url, **self._kwargs)

    async def __aexit__(self, *args: object) -> None:
        return None


class FakeWebDavServer:
    """In-memory fake Rclone WebDAV + RC server with zero TCP sockets."""

    def __init__(self, *, rc_fail: bool = False) -> None:
        self.dirs: set[str] = {"/", "/backups", "/backups/homeassistant"}
        self.files: dict[str, bytes] = {
            "/backups/homeassistant/snap.tar": b"backup-bytes",
            "/hello.txt": b"0123456789abcdef",
            "/evil.html": b"<script>alert(1)</script>",
            "/report.pdf": b"%PDF-1.4\nbody",
        }
        self.mtime = datetime(2026, 5, 1, 12, 0, tzinfo=UTC)
        self.rc_fail = rc_fail
        self.base_url = "https://mock-rclone.local"

    def as_session(self) -> Any:
        """Return an in-memory aiohttp-compatible session."""
        return _FakeSession(self)

    def _norm(self, raw: str) -> str:
        clean = "/" + "/".join(p for p in raw.split("/") if p)
        return clean or "/"

    def _prop_xml(self, path: str, *, is_dir: bool, size: int) -> str:
        href = f"{path}/" if is_dir and path != "/" else path
        res_type = "<D:collection/>" if is_dir else ""
        date_str = format_datetime(self.mtime, usegmt=True)
        return (
            "<D:response>"
            f"<D:href>{href}</D:href>"
            "<D:propstat><D:prop>"
            f"<D:resourcetype>{res_type}</D:resourcetype>"
            f"<D:getcontentlength>{size}</D:getcontentlength>"
            f"<D:getlastmodified>{date_str}</D:getlastmodified>"
            "</D:prop><D:status>HTTP/1.1 200 OK</D:status></D:propstat>"
            "</D:response>"
        )

    async def handle_async(self, method: str, url: str, **kwargs: Any) -> _FakeResponse:
        """Handle async streamed PUT requests."""
        data = kwargs.get("data", b"")
        if hasattr(data, "__aiter__"):
            chunks = [chunk async for chunk in data]
            kwargs = {**kwargs, "data": b"".join(chunks)}
        return self.handle_sync(method, url, **kwargs)

    def handle_sync(self, method: str, url: str, **kwargs: Any) -> _FakeResponse:
        """Dispatch WebDAV/RC HTTP requests in memory."""
        parsed = urlparse(url)
        raw_path = unquote(parsed.path)
        headers: dict[str, str] = kwargs.get("headers") or {}

        if raw_path.startswith("/rc/"):
            return self._handle_rc(raw_path[4:], kwargs.get("json") or {})

        path = self._norm(raw_path)
        if method == "PROPFIND":
            depth = headers.get("Depth", "1")
            if path not in self.dirs and path not in self.files:
                return _FakeResponse(404)
            is_dir = path in self.dirs
            nodes = [
                self._prop_xml(
                    path,
                    is_dir=is_dir,
                    size=0 if is_dir else len(self.files[path]),
                )
            ]
            if depth == "1" and is_dir:
                prefix = "/" if path == "/" else f"{path}/"
                for d in sorted(self.dirs):
                    if d != path and d.startswith(prefix):
                        rest = d[len(prefix) :]
                        if "/" not in rest:
                            nodes.append(self._prop_xml(d, is_dir=True, size=0))
                for f, data in sorted(self.files.items()):
                    if f.startswith(prefix):
                        rest = f[len(prefix) :]
                        if "/" not in rest:
                            nodes.append(
                                self._prop_xml(f, is_dir=False, size=len(data))
                            )
            xml = (
                '<?xml version="1.0" encoding="utf-8"?>'
                '<D:multistatus xmlns:D="DAV:">'
                f"{''.join(nodes)}"
                "</D:multistatus>"
            )
            ET.fromstring(xml)
            return _FakeResponse(
                207, xml.encode("utf-8"), {"Content-Type": "application/xml"}
            )

        if method == "MKCOL":
            if path in self.dirs or path in self.files:
                return _FakeResponse(405)
            self.dirs.add(path)
            return _FakeResponse(201)

        if method == "PUT":
            raw_data = kwargs.get("data") or b""
            parent = posixpath.dirname(path) or "/"
            self.dirs.add(parent)
            self.files[path] = raw_data
            return _FakeResponse(201)

        if method == "GET":
            if path not in self.files:
                return _FakeResponse(404)
            payload = self.files[path]
            mime, _ = classify_mime_and_category(posixpath.basename(path), is_dir=False)
            rng = headers.get("Range")
            if rng and rng.startswith("bytes="):
                spec = rng[6:].split(",", 1)[0]
                start_s, end_s = spec.split("-", 1)
                start = int(start_s) if start_s else 0
                end = int(end_s) if end_s else len(payload) - 1
                end = min(end, len(payload) - 1)
                if start >= len(payload) or start > end:
                    return _FakeResponse(
                        416,
                        b"",
                        {"Content-Range": f"bytes */{len(payload)}"},
                    )
                slice_bytes = payload[start : end + 1]
                return _FakeResponse(
                    206,
                    slice_bytes,
                    {
                        "Content-Type": mime,
                        "Accept-Ranges": "bytes",
                        "Content-Length": str(len(slice_bytes)),
                        "Content-Range": f"bytes {start}-{end}/{len(payload)}",
                    },
                )
            return _FakeResponse(
                200,
                payload,
                {
                    "Content-Type": mime,
                    "Accept-Ranges": "bytes",
                    "Content-Length": str(len(payload)),
                },
            )

        if method == "MOVE":
            dest_hdr = headers.get("Destination", "")
            dst = self._norm(unquote(urlparse(dest_hdr).path))
            overwrite = headers.get("Overwrite", "T").upper() != "F"
            if path not in self.files and path not in self.dirs:
                return _FakeResponse(404)
            if (dst in self.files or dst in self.dirs) and not overwrite:
                return _FakeResponse(412)
            if path in self.files:
                self.files[dst] = self.files.pop(path)
                return _FakeResponse(204)
            new_dirs = {
                d for d in self.dirs if not (d == path or d.startswith(f"{path}/"))
            }
            for d in list(self.dirs):
                if d == path or d.startswith(f"{path}/"):
                    new_dirs.add(dst + d[len(path) :])
            self.dirs = new_dirs
            moved_files: dict[str, bytes] = {}
            for f in list(self.files):
                if f.startswith(f"{path}/"):
                    moved_files[dst + f[len(path) :]] = self.files.pop(f)
            self.files.update(moved_files)
            return _FakeResponse(204)

        if method == "DELETE":
            if path in self.files:
                del self.files[path]
                return _FakeResponse(204)
            if path in self.dirs and path != "/":
                self.dirs = {
                    d for d in self.dirs if not (d == path or d.startswith(f"{path}/"))
                }
                for f in list(self.files):
                    if f.startswith(f"{path}/"):
                        del self.files[f]
                return _FakeResponse(204)
            return _FakeResponse(404)

        return _FakeResponse(405)

    def _handle_rc(self, endpoint: str, body: dict[str, Any]) -> _FakeResponse:
        import json

        if self.rc_fail:
            return _FakeResponse(500, b'{"error":"forced rc error"}')
        if endpoint == "core/stats":
            return _FakeResponse(200, b'{"bytes":0,"transferring":[]}')
        if endpoint == "options/get":
            return _FakeResponse(200, b'{"main":{"WebDAV":true},"rc":{}}')
        if endpoint == "operations/about":
            return _FakeResponse(
                200, b'{"total":10000,"used":2000,"free":8000,"trashed":0}'
            )
        if endpoint == "operations/list":
            root = self._norm("/" + str(body.get("remote", "")))
            items: list[dict[str, Any]] = []
            for d in sorted(self.dirs):
                if d == "/" or d == root:
                    continue
                if root == "/" or d.startswith(f"{root}/"):
                    rel = d.lstrip("/") if root == "/" else d[len(root) + 1 :]
                    items.append(
                        {
                            "Path": rel,
                            "Name": posixpath.basename(d),
                            "IsDir": True,
                            "Size": 0,
                            "ModTime": self.mtime.isoformat(),
                        }
                    )
            for f, data in sorted(self.files.items()):
                if root == "/" or f.startswith(f"{root}/"):
                    rel = f.lstrip("/") if root == "/" else f[len(root) + 1 :]
                    items.append(
                        {
                            "Path": rel,
                            "Name": posixpath.basename(f),
                            "IsDir": False,
                            "Size": len(data),
                            "ModTime": self.mtime.isoformat(),
                        }
                    )
            return _FakeResponse(200, json.dumps({"list": items}).encode("utf-8"))
        return _FakeResponse(404)


def test_path_validation_and_classification() -> None:
    """Reject traversal and control characters while classifying MIME types."""
    assert normalize_drive_path("//docs//a.pdf/") == "/docs/a.pdf"
    assert normalize_drive_path("/") == "/"
    for bad in ("../etc/passwd", "/a/../b", r"docs\file", "bad\x00name", "line\nbreak"):
        with pytest.raises(ValueError):
            normalize_drive_path(bad)

    assert sanitize_filename("  invoice.pdf ") == "invoice.pdf"
    for bad_name in ("", ".", "..", "a/b", r"a\b", "bad\x00"):
        with pytest.raises(ValueError):
            sanitize_filename(bad_name)

    assert is_protected_path("/backups/homeassistant", "/backups/homeassistant")
    assert is_protected_path("/backups/homeassistant/a.tar", "/backups/homeassistant")
    assert not is_protected_path(
        "/backups/homeassistant2/a.tar", "/backups/homeassistant"
    )
    assert not is_protected_path("/docs/a.pdf", "/")
    assert is_within_path("/.trash/123", "/.trash")
    assert not is_within_path("/.trash_other/123", "/.trash")

    assert classify_mime_and_category("folder", is_dir=True) == (
        "inode/directory",
        "folder",
    )
    assert classify_mime_and_category("pic.png", is_dir=False)[1] == "image"
    assert classify_mime_and_category("doc.pdf", is_dir=False) == (
        "application/pdf",
        "pdf",
    )
    assert classify_mime_and_category("clip.mkv", is_dir=False)[1] == "video"
    assert classify_mime_and_category("song.mp3", is_dir=False)[1] == "audio"
    assert classify_mime_and_category("notes.md", is_dir=False)[1] == "text"
    assert classify_mime_and_category("pack.tar.gz", is_dir=False)[1] == "archive"


async def test_list_mkdir_move_and_search() -> None:
    """Verify directory listing, MKCOL, MOVE guards, and RC/WebDAV search."""
    server = FakeWebDavServer()
    client = RcloneApiClient(
        server.as_session(), server.base_url, rc_enabled=True, remote_name="pool:"
    )

    await async_mkdir(client, "/paperless/consume")
    assert "/paperless/consume" in server.dirs

    with pytest.raises(RcloneError, match="already exists"):
        await async_mkdir(client, "/paperless/consume")

    moved = await async_move(client, "/hello.txt", "/paperless/hello.txt")
    assert moved == "/paperless/hello.txt"

    with pytest.raises(ValueError, match="inside itself"):
        await async_move(client, "/paperless", "/paperless/sub")
    with pytest.raises(ValueError, match="identical"):
        await async_move(client, "/paperless/hello.txt", "/paperless/hello.txt")

    server.dirs.update({"/.trash", "/.trash/.meta"})
    root_items = await async_list_directory(client, "/")
    names = {item.name for item in root_items}
    assert ".trash" not in names
    assert "backups" in names
    assert "paperless" in names

    rc_hits = await async_search(client, "hello")
    assert [h.path for h in rc_hits] == ["/paperless/hello.txt"]

    client_no_rc = RcloneApiClient(
        server.as_session(), server.base_url, rc_enabled=False
    )
    bfs_hits = await async_search(client_no_rc, "snap")
    assert [h.path for h in bfs_hits] == ["/backups/homeassistant/snap.tar"]


async def test_soft_trash_restore_collision_and_purge() -> None:
    """Verify soft-trash metadata, collision-safe restore, single delete, and empty."""
    server = FakeWebDavServer()
    client = RcloneApiClient(server.as_session(), server.base_url, rc_enabled=False)

    rec = await async_soft_delete(client, "/hello.txt")
    assert rec["original_path"] == "/hello.txt"
    assert "/hello.txt" not in server.files

    trashed = await async_list_trash(client)
    assert len(trashed) == 1
    assert trashed[0]["id"] == rec["id"]

    server.files["/hello.txt"] = b"new-content"
    restored_path = await async_restore_trash(client, rec["id"])
    assert restored_path.startswith("/hello (restored ")
    assert restored_path.endswith(".txt")
    assert server.files[restored_path] == b"0123456789abcdef"

    rec_a = await async_soft_delete(client, "/evil.html")
    await async_soft_delete(client, "/report.pdf")
    await async_delete_trash_item(client, rec_a["id"])
    remaining = await async_list_trash(client)
    assert len(remaining) == 1

    removed_count = await async_empty_trash(client)
    assert removed_count >= 1
    assert await async_list_trash(client) == []

    with pytest.raises(ValueError, match="Refusing"):
        await async_delete_path(client, "/")


async def test_stream_upload_and_range_download() -> None:
    """Verify chunked streaming upload and 206 partial Range download."""
    server = FakeWebDavServer()
    client = RcloneApiClient(server.as_session(), server.base_url, rc_enabled=False)

    async def _open_upload() -> AsyncIterator[bytes]:
        async def _gen() -> AsyncIterator[bytes]:
            yield b"abc"
            yield b"def"

        return _gen()

    dest, written = await async_upload_stream_to_path(
        client, "/docs/sub", "note.txt", _open_upload, content_type="text/plain"
    )
    assert dest == "/docs/sub/note.txt"
    assert written == 6
    assert server.files[dest] == b"abcdef"

    status, headers, iterator = await async_open_file_stream(
        client, "/hello.txt", range_header="bytes=2-5"
    )
    try:
        chunks = [chunk async for chunk in iterator]
    finally:
        iterator.close()
    assert status == 206
    assert headers["Content-Range"] == "bytes 2-5/16"
    assert b"".join(chunks) == b"2345"
