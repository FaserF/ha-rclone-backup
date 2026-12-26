"""DataUpdateCoordinator for Rclone Backup."""

from __future__ import annotations

import json
import logging
import os
from datetime import timedelta
from typing import TYPE_CHECKING

import aiohttp
from homeassistant.components.backup import AgentBackup
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import update_coordinator as _uc
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import RcloneApiClient, RcloneAuthError, RcloneError
from .config_sync import RcloneConfigSyncManager
from .const import (
    CONF_CLIENT_ENCRYPTION_ENABLED,
    CONF_CONFIG_SYNC_ENABLED,
    CONF_CONFIG_SYNC_PASSWORD,
    CONF_CONFIG_SYNC_SOURCE,
    CONF_CONFIG_SYNC_URL,
    CONF_CONFIG_SYNC_USERNAME,
    CONF_CONFIG_TARGET_PATH,
    CONF_ENCRYPTION_PASSWORD,
    CONF_FOLDER_SYNC_ENABLED,
    CONF_LOCAL_SYNC_PATH,
    CONF_LOW_SPACE_THRESHOLD,
    CONF_REMOTE_SYNC_PATH,
    CONF_SCAN_INTERVAL,
    CONF_STREAM_GATEWAY_REMOTE,
    CONF_STREAM_GATEWAY_TRANSCODE,
    CONF_STREAM_GATEWAY_URL,
    CONF_SUPERVISOR_MOUNT_NAME,
    CONF_SYNC_DIRECTION,
    DEFAULT_CLIENT_ENCRYPTION_ENABLED,
    DEFAULT_CONFIG_SYNC_ENABLED,
    DEFAULT_CONFIG_SYNC_SOURCE,
    DEFAULT_CONFIG_SYNC_URL,
    DEFAULT_CONFIG_TARGET_PATH,
    DEFAULT_FOLDER_SYNC_ENABLED,
    DEFAULT_LOCAL_SYNC_PATH,
    DEFAULT_LOW_SPACE_THRESHOLD,
    DEFAULT_REMOTE_SYNC_PATH,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SUPERVISOR_MOUNT_NAME,
    DEFAULT_SYNC_DIRECTION,
    DOMAIN,
)
from .exceptions import format_exception
from .folder_sync import RcloneFolderSyncManager
from .models import (
    ConfigSyncStatus,
    FolderSyncStatus,
    RcloneStatusData,
    StreamGatewayStatus,
)
from .repairs import async_sync_repair_issues

UpdateFailedUnreachable: type[UpdateFailed] = getattr(
    _uc, "UpdateFailedUnreachable", UpdateFailed
)

if TYPE_CHECKING:
    type RcloneConfigEntry = ConfigEntry[RcloneBackupCoordinator]
else:
    type RcloneConfigEntry = ConfigEntry

LOGGER = logging.getLogger(__name__)


class RcloneBackupCoordinator(DataUpdateCoordinator[RcloneStatusData]):
    """Coordinate Rclone quota, backup inventory, and health status."""

    config_entry: RcloneConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: RcloneConfigEntry,
        client: RcloneApiClient,
    ) -> None:
        """Initialize coordinator."""
        scan_seconds = int(
            config_entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        )
        super().__init__(
            hass,
            LOGGER,
            config_entry=config_entry,
            name=f"{DOMAIN}_{config_entry.entry_id}",
            update_interval=timedelta(seconds=max(60, scan_seconds)),
            always_update=False,
        )
        self.client = client
        self._meta_cache: dict[str, tuple[AgentBackup, str, str]] = {}
        self._last_files: dict[str, int] = {}
        opts = config_entry.options
        data = config_entry.data
        self.folder_sync = RcloneFolderSyncManager(
            hass,
            client,
            enabled=bool(
                opts.get(CONF_FOLDER_SYNC_ENABLED, DEFAULT_FOLDER_SYNC_ENABLED)
            ),
            local_path=str(opts.get(CONF_LOCAL_SYNC_PATH, DEFAULT_LOCAL_SYNC_PATH)),
            remote_path=str(opts.get(CONF_REMOTE_SYNC_PATH, DEFAULT_REMOTE_SYNC_PATH)),
            direction=str(opts.get(CONF_SYNC_DIRECTION, DEFAULT_SYNC_DIRECTION)),
            encryption_enabled=bool(
                opts.get(
                    CONF_CLIENT_ENCRYPTION_ENABLED,
                    DEFAULT_CLIENT_ENCRYPTION_ENABLED,
                )
            ),
            encryption_password=str(opts.get(CONF_ENCRYPTION_PASSWORD, "")),
        )
        self.config_sync = RcloneConfigSyncManager(
            hass,
            client,
            enabled=bool(
                opts.get(CONF_CONFIG_SYNC_ENABLED, DEFAULT_CONFIG_SYNC_ENABLED)
            ),
            source=str(opts.get(CONF_CONFIG_SYNC_SOURCE, DEFAULT_CONFIG_SYNC_SOURCE)),
            source_url=str(opts.get(CONF_CONFIG_SYNC_URL, DEFAULT_CONFIG_SYNC_URL)),
            username=opts.get(CONF_CONFIG_SYNC_USERNAME) or None,
            password=opts.get(CONF_CONFIG_SYNC_PASSWORD) or None,
            target_path=str(
                opts.get(CONF_CONFIG_TARGET_PATH, DEFAULT_CONFIG_TARGET_PATH)
            ),
        )
        self._stream_gateway_url = str(
            opts.get(CONF_STREAM_GATEWAY_URL, data.get(CONF_STREAM_GATEWAY_URL, ""))
        ).strip()
        self._stream_gateway_transcode = bool(
            opts.get(
                CONF_STREAM_GATEWAY_TRANSCODE,
                data.get(CONF_STREAM_GATEWAY_TRANSCODE, False),
            )
        )
        self._stream_gateway_remote = (
            str(
                opts.get(
                    CONF_STREAM_GATEWAY_REMOTE,
                    data.get(CONF_STREAM_GATEWAY_REMOTE, ""),
                )
            ).strip()
            or None
        )
        self._supervisor_mount_name = str(
            opts.get(CONF_SUPERVISOR_MOUNT_NAME, DEFAULT_SUPERVISOR_MOUNT_NAME)
        ).strip()

    async def async_sync_folder(self, *, force: bool = True) -> FolderSyncStatus:
        """Trigger folder synchronization and refresh coordinator state."""
        result = await self.folder_sync.async_sync(force=force)
        await self.async_request_refresh()
        return result

    async def async_sync_config(self, *, force: bool = True) -> ConfigSyncStatus:
        """Trigger central rclone.conf synchronization and refresh coordinator state."""
        result = await self.config_sync.async_sync(force=force)
        await self.async_request_refresh()
        return result

    @property
    def low_space_threshold(self) -> int:
        """Return configured low free storage percentage warning threshold."""
        return int(
            self.config_entry.options.get(
                CONF_LOW_SPACE_THRESHOLD, DEFAULT_LOW_SPACE_THRESHOLD
            )
        )

    async def async_list_cached_backups(
        self, *, force_refresh: bool = False
    ) -> list[tuple[AgentBackup, str, str]]:
        """List remote HA backups with incremental metadata caching."""
        files = await self.client.async_list_files()
        self._last_files = files

        meta_files = {
            name: size
            for name, size in files.items()
            if name.endswith(".metadata.json")
        }
        if force_refresh:
            self._meta_cache.clear()

        # Drop deleted entries from cache
        active_backup_ids: set[str] = set()
        results: list[tuple[AgentBackup, str, str]] = []

        # Keep reverse index by metadata filename for quick hit lookup
        by_meta_name = {
            meta_name: (backup, tar_name, meta_name)
            for backup, tar_name, meta_name in self._meta_cache.values()
        }

        for meta_name in sorted(meta_files):
            base_name = meta_name.removesuffix(".metadata.json")
            tar_name = f"{base_name}.tar"
            if tar_name not in files and base_name in files:
                tar_name = base_name
            elif tar_name not in files:
                continue

            cached = by_meta_name.get(meta_name)
            if cached is not None:
                results.append(cached)
                active_backup_ids.add(cached[0].backup_id)
                continue

            try:
                raw_meta = await self.client.async_read_text(meta_name)
                backup = AgentBackup.from_dict(json.loads(raw_meta))
            except (RcloneError, ValueError, KeyError, TypeError) as exc:
                LOGGER.warning(
                    "Skipping invalid metadata file %s: %s",
                    meta_name,
                    format_exception(exc),
                )
                continue

            item = (backup, tar_name, meta_name)
            self._meta_cache[backup.backup_id] = item
            active_backup_ids.add(backup.backup_id)
            results.append(item)

        for stale_id in list(self._meta_cache):
            if stale_id not in active_backup_ids:
                self._meta_cache.pop(stale_id, None)

        return results

    def invalidate_backup(self, backup_id: str) -> None:
        """Invalidate a single cached backup entry."""
        self._meta_cache.pop(backup_id, None)

    def register_uploaded_backup(
        self, backup: AgentBackup, tar_name: str, meta_name: str
    ) -> None:
        """Store newly uploaded backup metadata directly in cache."""
        self._meta_cache[backup.backup_id] = (backup, tar_name, meta_name)

    async def _async_update_data(self) -> RcloneStatusData:
        """Poll WebDAV directory listing and optional Rclone RC quota."""
        try:
            backups = await self.async_list_cached_backups()
            quota = await self.client.async_get_quota()
            version = await self.client.async_get_version()
        except RcloneAuthError as err:
            async_sync_repair_issues(
                self.hass,
                self.config_entry.entry_id,
                self.config_entry.title,
                None,
                self.low_space_threshold,
                connection_error=format_exception(err),
            )
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN,
                translation_key="auth_failed",
                translation_placeholders={"url": self.config_entry.data[CONF_URL]},
            ) from err
        except RcloneError as err:
            err_text = format_exception(err)
            async_sync_repair_issues(
                self.hass,
                self.config_entry.entry_id,
                self.config_entry.title,
                None,
                self.low_space_threshold,
                connection_error=err_text,
            )
            raise UpdateFailedUnreachable(
                translation_domain=DOMAIN,
                translation_key="connection_failed",
                translation_placeholders={"error": err_text},
            ) from err

        backups_size = sum(
            self._last_files.get(tar_name, 0) + self._last_files.get(meta_name, 0)
            for _, tar_name, meta_name in backups
        )
        sorted_backups = sorted(backups, key=lambda item: item[0].date, reverse=True)
        latest_backup = sorted_backups[0][0] if sorted_backups else None

        status_label = "connected"
        if quota and quota.free_percent is not None:
            if quota.free_percent < self.low_space_threshold:
                status_label = "low_space"

        config_sync_status = await self.config_sync.async_sync(force=False)
        folder_sync_status = await self.folder_sync.async_sync(force=False)
        if self._supervisor_mount_name:
            await self._async_ensure_supervisor_mount(self._supervisor_mount_name)
        gateway_status = StreamGatewayStatus(
            configured=bool(self._stream_gateway_url),
            healthy=(
                await self._async_check_stream_gateway(self._stream_gateway_url)
                if self._stream_gateway_url
                else False
            ),
            url=self._stream_gateway_url or None,
            transcode_enabled=self._stream_gateway_transcode,
            rclone_remote=self._stream_gateway_remote,
        )

        status = RcloneStatusData(
            quota=quota,
            backups_count=len(backups),
            backups_size=backups_size,
            latest_backup_date=latest_backup.date if latest_backup else None,
            latest_backup_name=latest_backup.name if latest_backup else None,
            rc_available=quota is not None,
            version=version,
            status=status_label,
            folder_sync=folder_sync_status,
            config_sync=config_sync_status,
            stream_gateway=gateway_status,
        )
        async_sync_repair_issues(
            self.hass,
            self.config_entry.entry_id,
            self.config_entry.title,
            status,
            self.low_space_threshold,
        )
        return status

    async def _async_check_stream_gateway(self, gateway_url: str) -> bool:
        """Check health of a linked NGINX Stream Gateway `/health` endpoint."""
        url = f"{gateway_url.rstrip('/')}/health"
        try:
            timeout = aiohttp.ClientTimeout(total=10)
            async with self.client.session.get(url, timeout=timeout) as resp:
                return resp.status == 200
        except (aiohttp.ClientError, TimeoutError):
            return False

    async def _async_ensure_supervisor_mount(self, mount_name: str) -> None:
        """Reload a Supervisor network mount when disconnected after reboot."""
        token = os.environ.get("SUPERVISOR_TOKEN", "").strip()
        if not token:
            return
        headers = {"Authorization": f"Bearer {token}"}
        timeout = aiohttp.ClientTimeout(total=15)
        try:
            async with self.client.session.get(
                "http://supervisor/mounts", headers=headers, timeout=timeout
            ) as resp:
                if resp.status != 200:
                    return
                payload = await resp.json()
            mounts = payload.get("data", {}).get("mounts", [])
            target = next((m for m in mounts if m.get("name") == mount_name), None)
            if target is None:
                return
            if target.get("state") in ("active", "mounted"):
                return
            LOGGER.info(
                "Supervisor mount '%s' state is '%s'; triggering reload",
                mount_name,
                target.get("state"),
            )
            async with self.client.session.post(
                f"http://supervisor/mounts/{mount_name}/reload",
                headers=headers,
                timeout=timeout,
            ) as rel_resp:
                if rel_resp.status >= 400:
                    LOGGER.warning(
                        "Supervisor mount '%s' reload returned HTTP %s",
                        mount_name,
                        rel_resp.status,
                    )
        except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
            LOGGER.debug(
                "Supervisor mount check failed for '%s': %s",
                mount_name,
                format_exception(exc),
            )
