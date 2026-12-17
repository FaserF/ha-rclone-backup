"""Exceptions and response streaming wrappers for Rclone Backup."""

from __future__ import annotations

from collections.abc import AsyncIterator

import aiohttp
from homeassistant.helpers.aiohttp_client import ChunkAsyncStreamIterator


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
