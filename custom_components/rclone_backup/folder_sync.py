"""Encrypted local-to-remote folder synchronization for Home Assistant."""

from __future__ import annotations

import logging
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

from homeassistant.core import HomeAssistant

from .const import (
    SYNC_DIRECTION_BIDIRECTIONAL,
    SYNC_DIRECTION_DOWNLOAD,
    SYNC_DIRECTION_UPLOAD,
)
from .crypto import (
    RcloneCryptoError,
    decrypt_bytes,
    decrypt_relative_path,
    encrypt_bytes,
    encrypt_relative_path,
)
from .models import FolderSyncStatus
from .webdav_xml import (
    webdav_download_bytes,
    webdav_ensure_path,
    webdav_list_dir_entries,
    webdav_upload_bytes,
)

if TYPE_CHECKING:
    from .api import RcloneApiClient
from .exceptions import format_exception

LOGGER = logging.getLogger(__name__)

_ALLOWED_PREFIXES = ("/media", "/share", "/config")


def _scan_local_files(root: Path) -> dict[str, tuple[int, float]]:
    """Return relative POSIX paths mapped to (size, mtime) under `root`."""
    root.mkdir(parents=True, exist_ok=True)
    result: dict[str, tuple[int, float]] = {}
    for current_dir, _, filenames in os.walk(root):
        for fname in filenames:
            if fname.startswith(".rclone_") and fname.endswith(".tmp"):
                continue
            full = Path(current_dir) / fname
            rel = full.relative_to(root).as_posix()
            stat = full.stat()
            result[rel] = (stat.st_size, stat.st_mtime)
    return result


def _read_local_file(path: Path) -> bytes:
    return path.read_bytes()


def _write_local_file(path: Path, data: bytes, mtime: float | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    if mtime and mtime > 0:
        os.utime(path, (mtime, mtime))


class RcloneFolderSyncManager:
    """Synchronizes a Home Assistant folder with a dedicated WebDAV pool path."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: RcloneApiClient,
        *,
        enabled: bool,
        local_path: str,
        remote_path: str,
        direction: str,
        encryption_enabled: bool,
        encryption_password: str,
    ) -> None:
        """Initialize the folder sync manager."""
        self.hass = hass
        self.client = client
        self.enabled = enabled
        self.local_path = local_path.strip()
        self.remote_path = "/" + "/".join(p for p in remote_path.split("/") if p)
        self.direction = direction
        self.encryption_enabled = encryption_enabled
        self.encryption_password = encryption_password
        self._last_status = FolderSyncStatus(
            enabled=enabled,
            status="disabled" if not enabled else "idle",
            local_path=self.local_path,
            remote_path=self.remote_path,
            direction=direction,
            encryption_enabled=encryption_enabled,
        )

    @property
    def last_status(self) -> FolderSyncStatus:
        """Return latest folder sync status snapshot."""
        return self._last_status

    def _validate_local_path(self) -> Path:
        resolved = Path(self.local_path)
        if not any(
            self.local_path == prefix or self.local_path.startswith(f"{prefix}/")
            for prefix in _ALLOWED_PREFIXES
        ):
            raise ValueError(
                f"Local sync path '{self.local_path}' must be inside /media, /share, or /config"
            )
        return resolved

    async def _list_remote_recursive(
        self, prefix: str = ""
    ) -> dict[str, tuple[str, int, float]]:
        """Return {logical_rel_path: (remote_rel_path, size, mtime)}."""
        target_dir = (
            f"{self.remote_path}/{prefix}".rstrip("/") if prefix else self.remote_path
        )
        entries = await webdav_list_dir_entries(self.client, target_dir)
        found: dict[str, tuple[str, int, float]] = {}
        for entry in entries:
            remote_rel = f"{prefix}/{entry.name}".lstrip("/")
            if entry.is_dir:
                sub = await self._list_remote_recursive(remote_rel)
                found.update(sub)
                continue
            if self.encryption_enabled:
                logical = decrypt_relative_path(remote_rel)
                if logical is None:
                    continue
            else:
                logical = remote_rel
            found[logical] = (remote_rel, entry.size, entry.mtime)
        return found

    async def _upload_file(self, root: Path, rel_path: str) -> int:
        raw = await self.hass.async_add_executor_job(_read_local_file, root / rel_path)
        payload = (
            encrypt_bytes(raw, self.encryption_password)
            if self.encryption_enabled
            else raw
        )
        remote_rel = (
            encrypt_relative_path(rel_path) if self.encryption_enabled else rel_path
        )
        remote_full = f"{self.remote_path}/{remote_rel}"
        await webdav_upload_bytes(self.client, remote_full, payload)
        return len(payload)

    async def _download_file(
        self, root: Path, logical_rel: str, remote_rel: str, mtime: float
    ) -> int:
        remote_full = f"{self.remote_path}/{remote_rel}"
        payload = await webdav_download_bytes(self.client, remote_full)
        raw = (
            decrypt_bytes(payload, self.encryption_password)
            if self.encryption_enabled
            else payload
        )
        await self.hass.async_add_executor_job(
            _write_local_file, root / logical_rel, raw, mtime
        )
        return len(raw)

    async def async_sync(self, *, force: bool = False) -> FolderSyncStatus:
        """Synchronize files between local HA directory and remote WebDAV path."""
        if not self.enabled and not force:
            self._last_status = FolderSyncStatus(
                enabled=False,
                status="disabled",
                local_path=self.local_path,
                remote_path=self.remote_path,
                direction=self.direction,
                encryption_enabled=self.encryption_enabled,
            )
            return self._last_status

        now_iso = datetime.now(UTC).isoformat()
        files_synced = 0
        bytes_synced = 0
        try:
            root = self._validate_local_path()
            await webdav_ensure_path(self.client, self.remote_path)
            local_files = await self.hass.async_add_executor_job(
                _scan_local_files, root
            )
            remote_files = await self._list_remote_recursive()

            all_paths = sorted(set(local_files) | set(remote_files))
            for rel_path in all_paths:
                local_info = local_files.get(rel_path)
                remote_info = remote_files.get(rel_path)

                if local_info is not None and remote_info is None:
                    if self.direction in (
                        SYNC_DIRECTION_BIDIRECTIONAL,
                        SYNC_DIRECTION_UPLOAD,
                    ):
                        bytes_synced += await self._upload_file(root, rel_path)
                        files_synced += 1
                elif local_info is None and remote_info is not None:
                    if self.direction in (
                        SYNC_DIRECTION_BIDIRECTIONAL,
                        SYNC_DIRECTION_DOWNLOAD,
                    ):
                        remote_rel, _, r_mtime = remote_info
                        bytes_synced += await self._download_file(
                            root, rel_path, remote_rel, r_mtime
                        )
                        files_synced += 1
                elif local_info is not None and remote_info is not None:
                    _, l_mtime = local_info
                    remote_rel, _, r_mtime = remote_info
                    if (
                        self.direction
                        in (SYNC_DIRECTION_BIDIRECTIONAL, SYNC_DIRECTION_UPLOAD)
                        and l_mtime > r_mtime + 2.0
                    ):
                        bytes_synced += await self._upload_file(root, rel_path)
                        files_synced += 1
                    elif (
                        self.direction
                        in (SYNC_DIRECTION_BIDIRECTIONAL, SYNC_DIRECTION_DOWNLOAD)
                        and r_mtime > l_mtime + 2.0
                    ):
                        bytes_synced += await self._download_file(
                            root, rel_path, remote_rel, r_mtime
                        )
                        files_synced += 1

            self._last_status = FolderSyncStatus(
                enabled=self.enabled,
                status="synced",
                local_path=self.local_path,
                remote_path=self.remote_path,
                direction=self.direction,
                encryption_enabled=self.encryption_enabled,
                files_synced=files_synced,
                bytes_synced=bytes_synced,
                last_sync=now_iso,
            )
        except (OSError, ValueError, RcloneCryptoError, Exception) as exc:  # noqa: BLE001
            err_text = format_exception(exc)
            LOGGER.warning("Folder sync failed: %s", err_text)
            self._last_status = FolderSyncStatus(
                enabled=self.enabled,
                status="error",
                local_path=self.local_path,
                remote_path=self.remote_path,
                direction=self.direction,
                encryption_enabled=self.encryption_enabled,
                files_synced=files_synced,
                bytes_synced=bytes_synced,
                last_sync=now_iso,
                last_error=err_text,
            )
        return self._last_status
