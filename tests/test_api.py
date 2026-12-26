"""Tests for RcloneApiClient WebDAV and RC JSON calls."""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.rclone_backup.api import (
    RcloneApiClient,
    RcloneAuthError,
    RcloneConnectionError,
    RcloneNotFoundError,
    _parse_propfind_files,
)


def test_parse_propfind_files_filters_collections() -> None:
    """Verify PROPFIND XML parsing extracts files and ignores directories."""
    xml = b"""<?xml version="1.0" encoding="utf-8"?>
    <D:multistatus xmlns:D="DAV:">
      <D:response>
        <D:href>/backups/homeassistant/</D:href>
        <D:propstat><D:prop><D:resourcetype><D:collection/></D:resourcetype></D:prop></D:propstat>
      </D:response>
      <D:response>
        <D:href>/backups/homeassistant/Test%20Backup.tar</D:href>
        <D:propstat><D:prop><D:resourcetype/><D:getcontentlength>4096</D:getcontentlength></D:prop></D:propstat>
      </D:response>
      <D:response>
        <D:href>/backups/homeassistant/subdir/</D:href>
        <D:propstat><D:prop><D:resourcetype><D:collection/></D:resourcetype></D:prop></D:propstat>
      </D:response>
    </D:multistatus>"""
    parsed = _parse_propfind_files(xml, "/backups/homeassistant")
    assert parsed == {"Test Backup.tar": 4096}


def test_parse_propfind_trailing_rclone_error() -> None:
    """Handle rclone serve webdav trailing Internal Server Error after </multistatus>."""
    xml = (
        b'<?xml version="1.0" encoding="UTF-8"?>'
        b'<D:multistatus xmlns:D="DAV:">'
        b"<D:response><D:href>/backups/homeassistant/a.tar</D:href>"
        b"<D:propstat><D:prop><D:resourcetype/><D:getcontentlength>123</D:getcontentlength>"
        b"</D:prop></D:propstat></D:response>"
        b"</D:multistatus>Internal Server Error"
    )
    assert _parse_propfind_files(xml, "/backups/homeassistant") == {"a.tar": 123}


def test_parse_propfind_rejects_doctype() -> None:
    """Reject DTD/ENTITY payloads to prevent XML entity expansion."""
    unsafe = b'<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY bar "baz">]><D:multistatus xmlns:D="DAV:"/>'
    with pytest.raises(RcloneConnectionError):
        _parse_propfind_files(unsafe, "/backups")


async def test_api_client_operations(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Verify RC quota, PROPFIND, MKCOL, PUT, GET stream, and DELETE."""
    base = "https://rclone.example.invalid"
    aioclient_mock.post(
        f"{base}/rc/operations/about",
        json={"total": 1000, "used": 250, "free": 750, "trashed": 10},
    )
    aioclient_mock.post(f"{base}/rc/core/version", json={"version": "v1.69.1"})
    aioclient_mock.request(
        "PROPFIND",
        f"{base}/backups/",
        status=207,
        text='<D:multistatus xmlns:D="DAV:"/>',
    )
    aioclient_mock.request("PROPFIND", f"{base}/backups/ha/", status=404)
    aioclient_mock.request("MKCOL", f"{base}/backups/ha/", status=201)
    aioclient_mock.put(f"{base}/backups/ha/meta.json", status=201)
    aioclient_mock.request(
        "PROPFIND",
        f"{base}/backups/ha/",
        status=207,
        text='<D:multistatus xmlns:D="DAV:"/>',
    )
    aioclient_mock.get(f"{base}/backups/ha/test.tar", content=b"hello-backup")
    aioclient_mock.delete(f"{base}/backups/ha/test.tar", status=204)
    aioclient_mock.get(f"{base}/backups/ha/missing.tar", status=404)

    api = RcloneApiClient(
        async_get_clientsession(hass),
        base,
        username="ha",
        password="pw",
        backup_path="/backups/ha",
    )

    quota = await api.async_check_connection()
    assert quota is not None
    assert quota.total == 1000
    assert quota.free_percent == 75.0
    assert await api.async_get_version() == "v1.69.1"
    await api.async_write_bytes("meta.json", b"{}")

    dl_stream = await api.async_open_download_stream("test.tar")
    assert b"".join([c async for c in dl_stream]) == b"hello-backup"

    await api.async_delete("test.tar")

    with pytest.raises(RcloneNotFoundError):
        await api.async_read_text("missing.tar")

    aioclient_mock.clear_requests()
    aioclient_mock.post(f"{base}/rc/operations/about", status=400)
    aioclient_mock.post(
        f"{base}/rc/config/listremotes",
        json={"remotes": ["cloud_pool_crypt"]},
    )
    assert await api.async_get_quota() is None

    explicit_api = RcloneApiClient(
        async_get_clientsession(hass),
        base,
        username="ha",
        password="pw",
        backup_path="/backups/ha",
        remote_name="cloud_pool_crypt:",
    )
    aioclient_mock.clear_requests()
    aioclient_mock.post(
        f"{base}/rc/operations/about",
        json={"total": 2000, "used": 500, "free": 1500, "trashed": 0},
    )
    explicit_quota = await explicit_api.async_get_quota()
    assert explicit_quota is not None
    assert explicit_quota.total == 2000

    aioclient_mock.clear_requests()
    aioclient_mock.post(f"{base}/rc/operations/about", status=401)
    with pytest.raises(RcloneAuthError):
        await api.async_get_quota()


async def test_upload_stream_progress() -> None:
    """Verify async_upload_stream iterates stream chunks and calls on_progress."""
    captured: list[bytes] = []
    progress: list[int] = []

    class _FakeResp:
        status = 201

        async def __aenter__(self) -> _FakeResp:
            return self

        async def __aexit__(self, *_args: object) -> None:
            return None

    class _FakeSession:
        def put(self, _url: str, *, data, headers, timeout):
            self._data = data
            assert headers["Authorization"].startswith("Basic ")
            assert timeout is not None
            return _FakePutCtx(data)

    class _FakePutCtx:
        def __init__(self, gen) -> None:
            self._gen = gen

        async def __aenter__(self) -> _FakeResp:
            async for chunk in self._gen:
                captured.append(chunk)
            return _FakeResp()

        async def __aexit__(self, *_args: object) -> None:
            return None

    api = RcloneApiClient(
        _FakeSession(),  # type: ignore[arg-type]
        "https://rclone.example.invalid",
        username="ha",
        password="pw",
        backup_path="/backups/ha",
    )

    async def _opener():
        async def _gen():
            yield b"hello-"
            yield b"backup"

        return _gen()

    written = await api.async_upload_stream(
        "test.tar",
        _opener,
        on_progress=lambda *, bytes_uploaded: progress.append(bytes_uploaded),
    )
    assert written == 12
    assert b"".join(captured) == b"hello-backup"
    assert progress == [6, 12]


async def test_ipv4_fallback_on_tls_handshake_failure() -> None:
    """Verify dual-stack TLS handshake failure falls back to IPv4 session."""
    import ssl
    from unittest.mock import MagicMock

    import aiohttp

    primary_calls = 0
    ipv4_calls = 0
    closed = False

    class _FakeResp:
        status = 207
        headers: dict[str, str] = {}

        async def read(self) -> bytes:
            return b'<D:multistatus xmlns:D="DAV:"/>'

        async def __aenter__(self) -> _FakeResp:
            return self

        async def __aexit__(self, *_args: object) -> None:
            return None

    class _PrimarySession:
        def request(self, *_args: object, **_kwargs: object):
            nonlocal primary_calls
            primary_calls += 1
            conn_key = MagicMock()
            raise aiohttp.ClientConnectorSSLError(
                conn_key, ssl.SSLError("SSLV3_ALERT_HANDSHAKE_FAILURE")
            )

    class _Ipv4Session:
        closed = False

        def request(self, *_args: object, **_kwargs: object):
            nonlocal ipv4_calls
            ipv4_calls += 1
            return _FakeResp()

        async def close(self) -> None:
            nonlocal closed
            self.closed = True
            closed = True

    api = RcloneApiClient(
        _PrimarySession(),  # type: ignore[arg-type]
        "https://rclone.example.invalid",
        backup_path="/backups/ha",
        ipv4_session_factory=lambda: _Ipv4Session(),  # type: ignore[arg-type,return-value]
    )

    files = await api.async_list_files()
    assert files == {}
    assert primary_calls == 1
    assert ipv4_calls == 1
    assert api.using_ipv4_fallback is True

    # Subsequent calls stay on IPv4 session
    await api.async_list_files()
    assert primary_calls == 1
    assert ipv4_calls == 2

    await api.async_close()
    assert closed is True


async def test_upload_stream_retries_on_transient_error_and_502() -> None:
    """Verify async_upload_stream retries mid-stream errors and 502 responses."""
    from unittest.mock import patch

    import aiohttp

    open_calls = 0
    attempt_num = 0

    class _FakeResp:
        def __init__(self, status: int, body: str = "") -> None:
            self.status = status
            self._body = body

        async def text(self) -> str:
            return self._body

        async def __aenter__(self) -> _FakeResp:
            return self

        async def __aexit__(self, *_args: object) -> None:
            return None

    class _FakePutCtx:
        def __init__(self, gen, attempt: int) -> None:
            self._gen = gen
            self._attempt = attempt

        async def __aenter__(self) -> _FakeResp:
            async for _chunk in self._gen:
                if self._attempt == 1:
                    raise aiohttp.ClientConnectionError("mid-stream reset")
            if self._attempt == 2:
                return _FakeResp(502, "bad gateway")
            return _FakeResp(201)

        async def __aexit__(self, *_args: object) -> None:
            return None

    class _FakeSession:
        def put(self, _url: str, *, data, headers, timeout):
            nonlocal attempt_num
            attempt_num += 1
            return _FakePutCtx(data, attempt_num)

    api = RcloneApiClient(
        _FakeSession(),  # type: ignore[arg-type]
        "https://rclone.example.invalid",
        backup_path="/backups/ha",
    )

    async def _opener():
        nonlocal open_calls
        open_calls += 1

        async def _gen():
            yield b"part1-"
            yield b"part2"

        return _gen()

    with patch("custom_components.rclone_backup.api.asyncio.sleep", return_value=None):
        written = await api.async_upload_stream("retry.tar", _opener)

    assert written == 11
    assert open_calls == 3
    assert attempt_num == 3


async def test_empty_exception_formatting_and_logs(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Ensure bare exceptions like TimeoutError() never produce empty log messages."""
    from unittest.mock import MagicMock, patch

    from custom_components.rclone_backup.exceptions import format_exception

    assert format_exception(TimeoutError()) == "TimeoutError"
    assert (
        format_exception(RcloneConnectionError("boom"))
        == "RcloneConnectionError: boom"
    )

    class _TimeoutSession:
        def request(self, *_args, **_kwargs):
            raise TimeoutError()

    fallback_session = MagicMock()
    fallback_session.closed = True
    fallback_session.request = MagicMock(side_effect=TimeoutError())
    api = RcloneApiClient(
        _TimeoutSession(),  # type: ignore[arg-type]
        "https://rclone.example.invalid",
        backup_path="/backups/ha",
        ipv4_session_factory=lambda: fallback_session,
    )

    with (
        caplog.at_level("WARNING", logger="custom_components.rclone_backup.api"),
        patch("custom_components.rclone_backup.api.asyncio.sleep", return_value=None),
        pytest.raises(RcloneConnectionError, match="TimeoutError"),
    ):
        await api.async_request_raw("PROPFIND", "https://rclone.example.invalid/backups/")

    assert "failed (TimeoutError); falling back to IPv4" in caplog.text
    assert "failed ();" not in caplog.text
    assert "(attempt 2/5): TimeoutError" in caplog.text

