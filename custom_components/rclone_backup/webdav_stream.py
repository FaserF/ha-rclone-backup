"""Streaming WebDAV upload and range-capable download helpers."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator, Callable, Coroutine
from typing import Any

import aiohttp

from .const import (
    RETRYABLE_HTTP_STATUSES,
    UPLOAD_MAX_ATTEMPTS,
    UPLOAD_SOCK_READ_SECONDS,
    UPLOAD_TIMEOUT_SECONDS,
)
from .exceptions import (
    OnProgressCallback,
    RcloneAuthError,
    RcloneConnectionError,
    RcloneNotFoundError,
    ResponseStreamIterator,
    format_exception,
)

LOGGER = logging.getLogger(__name__)


async def async_put_stream(
    session_getter: Callable[[], aiohttp.ClientSession],
    ipv4_fallback_cb: Callable[[BaseException], bool],
    auth_header: str | None,
    url: str,
    label: str,
    open_stream: Callable[[], Coroutine[Any, Any, AsyncIterator[bytes]]],
    *,
    on_progress: OnProgressCallback | None = None,
    content_type: str = "application/octet-stream",
    max_attempts: int = UPLOAD_MAX_ATTEMPTS,
) -> int:
    """Stream bytes to a WebDAV PUT URL with progress reporting and retries."""
    uploaded = 0

    async def _chunk_generator() -> AsyncIterator[bytes]:
        nonlocal uploaded
        stream = await open_stream()
        async for chunk in stream:
            if not chunk:
                continue
            uploaded += len(chunk)
            if on_progress is not None:
                on_progress(bytes_uploaded=uploaded)
            yield chunk

    timeout = aiohttp.ClientTimeout(
        total=UPLOAD_TIMEOUT_SECONDS,
        sock_connect=30,
        sock_read=UPLOAD_SOCK_READ_SECONDS,
    )
    put_headers = {"Content-Type": content_type}
    if auth_header:
        put_headers["Authorization"] = auth_header
    for attempt in range(max_attempts):
        uploaded = 0
        try:
            async with session_getter().put(
                url,
                data=_chunk_generator(),
                headers=put_headers,
                timeout=timeout,
            ) as resp:
                if resp.status in (401, 403):
                    raise RcloneAuthError(
                        f"Authentication failed ({resp.status}) uploading {label}"
                    )
                if resp.status not in (200, 201, 204):
                    text = await resp.text()
                    if (
                        resp.status in RETRYABLE_HTTP_STATUSES
                        and attempt + 1 < max_attempts
                    ):
                        LOGGER.warning(
                            "Transient HTTP %s uploading %s (attempt %s/%s); retrying",
                            resp.status,
                            label,
                            attempt + 1,
                            max_attempts,
                        )
                        await asyncio.sleep(min(60, 5 * (2**attempt)))
                        continue
                    raise RcloneConnectionError(
                        f"WebDAV PUT {label} failed ({resp.status}): {text[:200]}"
                    )
                return uploaded
        except (RcloneAuthError, RcloneConnectionError):
            raise
        except (aiohttp.ClientError, TimeoutError) as exc:
            if attempt == 0 and uploaded == 0 and ipv4_fallback_cb(exc):
                continue
            if attempt + 1 < max_attempts:
                LOGGER.warning(
                    "Upload stream interrupted for %s at %s bytes (attempt %s/%s): %s",
                    label,
                    uploaded,
                    attempt + 1,
                    max_attempts,
                    format_exception(exc),
                )
                await asyncio.sleep(min(60, 5 * (2**attempt)))
                continue
            raise RcloneConnectionError(
                f"Upload stream failed for {label}: {format_exception(exc)}"
            ) from exc
    return uploaded


async def async_open_url_stream(
    session_getter: Callable[[], aiohttp.ClientSession],
    ipv4_fallback_cb: Callable[[BaseException], bool],
    auth_header: str | None,
    url: str,
    label: str,
    *,
    range_header: str | None = None,
    if_range: str | None = None,
) -> tuple[int, dict[str, str], ResponseStreamIterator]:
    """Open a streamed GET response for an arbitrary WebDAV URL."""
    timeout = aiohttp.ClientTimeout(
        total=UPLOAD_TIMEOUT_SECONDS, sock_connect=30, sock_read=300
    )
    get_headers: dict[str, str] = {}
    if auth_header:
        get_headers["Authorization"] = auth_header
    if range_header:
        get_headers["Range"] = range_header
    if if_range:
        get_headers["If-Range"] = if_range
    resp: aiohttp.ClientResponse | None = None
    for attempt in range(2):
        try:
            resp = await session_getter().get(
                url, headers=get_headers or None, timeout=timeout
            )
            break
        except (aiohttp.ClientError, TimeoutError) as exc:
            if attempt == 0 and ipv4_fallback_cb(exc):
                continue
            raise RcloneConnectionError(
                f"Download stream failed for {label}: {format_exception(exc)}"
            ) from exc
    assert resp is not None

    if resp.status in (401, 403):
        resp.release()
        raise RcloneAuthError(
            f"Authentication failed ({resp.status}) downloading {label}"
        )
    if resp.status == 404:
        resp.release()
        raise RcloneNotFoundError(f"Remote file not found: {label}")
    if resp.status >= 400 and resp.status != 416:
        resp.release()
        raise RcloneConnectionError(
            f"WebDAV GET {label} failed with HTTP {resp.status}"
        )
    return resp.status, dict(resp.headers), ResponseStreamIterator(resp)
