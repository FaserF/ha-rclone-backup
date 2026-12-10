"""Data models for the Rclone Backup integration."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RcloneQuotaData:
    """Storage quota metrics returned by Rclone RC `/operations/about`."""

    total: int | None
    used: int | None
    free: int | None
    trashed: int | None
    other: int | None = None

    @property
    def free_percent(self) -> float | None:
        """Return remaining free percentage relative to total storage."""
        if self.total is None or self.free is None or self.total <= 0:
            return None
        return round((self.free / self.total) * 100.0, 2)


@dataclass(frozen=True, slots=True)
class FolderSyncStatus:
    """Status snapshot of local-to-remote encrypted folder synchronization."""

    enabled: bool
    status: str
    local_path: str
    remote_path: str
    direction: str
    encryption_enabled: bool
    files_synced: int = 0
    bytes_synced: int = 0
    last_sync: str | None = None
    last_error: str | None = None


@dataclass(frozen=True, slots=True)
class ConfigSyncStatus:
    """Status snapshot of central rclone.conf synchronization."""

    enabled: bool
    status: str
    source: str
    target_path: str
    remotes_count: int = 0
    config_hash: str | None = None
    last_sync: str | None = None
    last_error: str | None = None


@dataclass(frozen=True, slots=True)
class StreamGatewayStatus:
    """Status snapshot of linked NGINX Stream Gateway."""

    configured: bool
    healthy: bool
    url: str | None = None
    transcode_enabled: bool = False
    rclone_remote: str | None = None


@dataclass(frozen=True, slots=True)
class RcloneStatusData:
    """Snapshot state exposed by the Rclone Backup coordinator."""

    quota: RcloneQuotaData | None
    backups_count: int
    backups_size: int
    latest_backup_date: str | None
    latest_backup_name: str | None
    rc_available: bool
    version: str | None
    status: str
    last_error: str | None = None
    folder_sync: FolderSyncStatus | None = None
    config_sync: ConfigSyncStatus | None = None
    stream_gateway: StreamGatewayStatus | None = None
