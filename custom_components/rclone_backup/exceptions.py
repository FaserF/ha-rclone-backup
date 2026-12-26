"""Exceptions and response streaming wrappers for Rclone Backup."""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from typing import Any

import aiohttp
from homeassistant.helpers.aiohttp_client import ChunkAsyncStreamIterator

try:
    from homeassistant.components.backup import OnProgressCallback
except ImportError:  # pragma: no cover - HA <2026.x compat
    OnProgressCallback = Callable[..., Any]  # type: ignore[misc,assignment]


def format_exception(exc: BaseException) -> str:
    """Return a non-empty exception string even when str(exc) is blank."""
    msg = str(exc).strip()
    return f"{type(exc).__name__}: {msg}" if msg else type(exc).__name__


class RcloneError(Exception):
    """Base error for Rclone Backup client operations."""


class RcloneAuthError(RcloneError):
    """Authentication or authorization error (401/403)."""


class RcloneConnectionError(RcloneError):
    """Network, TLS, or upstream availability error."""


class RcloneNotFoundError(RcloneError):
    """Target file or collection was not found (404)."""


class ResponseStreamIterator(AsyncIterator[bytes]):
    """Async iterator wrapping an open aiohttp response stream."""

    def __init__(self, response: aiohttp.ClientResponse) -> None:
        self._response = response
        self._chunk_iter = ChunkAsyncStreamIterator(response.content)
        self._closed = False

    def __aiter__(self) -> ResponseStreamIterator:
        return self

    async def __anext__(self) -> bytes:
        try:
            return await self._chunk_iter.__anext__()
        except StopAsyncIteration:
            self.close()
            raise
        except Exception:
            self.close()
            raise

    def close(self) -> None:
        """Release underlying HTTP response when iteration stops."""
        if not self._closed:
            self._closed = True
            self._response.release()


__all__ = [
    "OnProgressCallback",
    "RcloneAuthError",
    "RcloneConnectionError",
    "RcloneError",
    "RcloneNotFoundError",
    "ResponseStreamIterator",
    "format_exception",
]
