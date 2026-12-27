"""Constants for the Rclone Backup integration."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Final

from homeassistant.util.hass_dict import HassKey

if TYPE_CHECKING:
    from .coordinator import RcloneBackupCoordinator

DOMAIN: Final = "rclone_backup"
ATTRIBUTION: Final = "Data provided by Rclone WebDAV & RC API"

CONF_BACKUP_PATH: Final = "backup_path"
CONF_RC_ENABLED: Final = "rc_enabled"
CONF_RC_PATH: Final = "rc_path"
CONF_REMOTE_NAME: Final = "remote_name"
CONF_LOW_SPACE_THRESHOLD: Final = "low_space_threshold"
CONF_SCAN_INTERVAL: Final = "scan_interval"

# Folder sync constants
CONF_FOLDER_SYNC_ENABLED: Final = "folder_sync_enabled"
CONF_LOCAL_SYNC_PATH: Final = "local_sync_path"
CONF_REMOTE_SYNC_PATH: Final = "remote_sync_path"
CONF_SYNC_DIRECTION: Final = "sync_direction"
CONF_CLIENT_ENCRYPTION_ENABLED: Final = "client_encryption_enabled"
CONF_ENCRYPTION_PASSWORD: Final = "encryption_password"

# Central rclone.conf sync constants
CONF_CONFIG_SYNC_ENABLED: Final = "config_sync_enabled"
CONF_CONFIG_SYNC_SOURCE: Final = "config_sync_source"
CONF_CONFIG_SYNC_URL: Final = "config_sync_url"
CONF_CONFIG_SYNC_USERNAME: Final = "config_sync_username"
CONF_CONFIG_SYNC_PASSWORD: Final = "config_sync_password"
CONF_CONFIG_TARGET_PATH: Final = "config_target_path"

# NGINX Stream Gateway & Supervisor discovery constants
CONF_STREAM_GATEWAY_URL: Final = "stream_gateway_url"
CONF_STREAM_GATEWAY_TRANSCODE: Final = "stream_gateway_transcode"
CONF_STREAM_GATEWAY_REMOTE: Final = "stream_gateway_remote"
CONF_ADDON_SLUG: Final = "addon_slug"

# Cloud Drive Web UI panel, trash & Supervisor mount constants
CONF_PANEL_ENABLED: Final = "panel_enabled"
CONF_PANEL_TITLE: Final = "panel_title"
CONF_PANEL_ICON: Final = "panel_icon"
CONF_TRASH_ENABLED: Final = "trash_enabled"
CONF_TRASH_PATH: Final = "trash_path"
CONF_SUPERVISOR_MOUNT_NAME: Final = "supervisor_mount_name"

# Integration backup artifact offload constants (opt-in)
CONF_AUTO_OFFLOAD_INTEGRATION_BACKUPS: Final = "auto_offload_integration_backups"
CONF_INTEGRATION_BACKUP_REMOTE_PATH: Final = "integration_backup_remote_path"
CONF_INTEGRATION_BACKUP_MODE: Final = "integration_backup_mode"
CONF_INTEGRATION_BACKUP_LOCAL_KEEP: Final = "integration_backup_local_keep"
CONF_INTEGRATION_BACKUP_REMOTE_RETENTION_DAYS: Final = (
    "integration_backup_remote_retention_days"
)
INTEGRATION_BACKUP_MODE_MIRROR: Final = "mirror"
INTEGRATION_BACKUP_MODE_SMART_OFFLOAD: Final = "smart_offload"
INTEGRATION_BACKUP_MODE_FULL_OFFLOAD: Final = "full_offload"
INTEGRATION_BACKUP_MODES: Final = (
    INTEGRATION_BACKUP_MODE_MIRROR,
    INTEGRATION_BACKUP_MODE_SMART_OFFLOAD,
    INTEGRATION_BACKUP_MODE_FULL_OFFLOAD,
)
DEFAULT_AUTO_OFFLOAD_INTEGRATION_BACKUPS: Final = False
DEFAULT_INTEGRATION_BACKUP_REMOTE_PATH: Final = "/backups/integrations"
DEFAULT_INTEGRATION_BACKUP_MODE: Final = INTEGRATION_BACKUP_MODE_SMART_OFFLOAD
DEFAULT_INTEGRATION_BACKUP_LOCAL_KEEP: Final = 2
DEFAULT_INTEGRATION_BACKUP_REMOTE_RETENTION_DAYS: Final = 90

DEFAULT_NAME: Final = "Rclone Backup"
DEFAULT_BACKUP_PATH: Final = "/backups/homeassistant"
DEFAULT_RC_ENABLED: Final = True
DEFAULT_RC_PATH: Final = "/rc"
DEFAULT_REMOTE_NAME: Final = ""
DEFAULT_VERIFY_SSL: Final = True
DEFAULT_SCAN_INTERVAL: Final = 300
DEFAULT_LOW_SPACE_THRESHOLD: Final = 10

DEFAULT_FOLDER_SYNC_ENABLED: Final = False
DEFAULT_LOCAL_SYNC_PATH: Final = "/media/rclone"
DEFAULT_REMOTE_SYNC_PATH: Final = "/homeassistant/data"
DEFAULT_SYNC_DIRECTION: Final = "bidirectional"
DEFAULT_CLIENT_ENCRYPTION_ENABLED: Final = False

DEFAULT_CONFIG_SYNC_ENABLED: Final = False
DEFAULT_CONFIG_SYNC_SOURCE: Final = "rc"
DEFAULT_CONFIG_SYNC_URL: Final = ""
DEFAULT_CONFIG_TARGET_PATH: Final = "/share/rclone/rclone.conf"

DEFAULT_PANEL_ENABLED: Final = True
DEFAULT_PANEL_TITLE: Final = "Cloud Drive"
DEFAULT_PANEL_ICON: Final = "mdi:google-drive"
DEFAULT_TRASH_ENABLED: Final = True
DEFAULT_TRASH_PATH: Final = "/.trash"
DEFAULT_SUPERVISOR_MOUNT_NAME: Final = ""

PANEL_URL_PATH: Final = "rclone-drive"
STATIC_URL_PATH: Final = "/rclone_backup_static"
PANEL_STATIC_VERSION: Final = "0.2.0"

SYNC_DIRECTION_BIDIRECTIONAL: Final = "bidirectional"
SYNC_DIRECTION_UPLOAD: Final = "upload_only"
SYNC_DIRECTION_DOWNLOAD: Final = "download_only"
SYNC_DIRECTIONS: Final = (
    SYNC_DIRECTION_BIDIRECTIONAL,
    SYNC_DIRECTION_UPLOAD,
    SYNC_DIRECTION_DOWNLOAD,
)

CONFIG_SOURCE_RC: Final = "rc"
CONFIG_SOURCE_URL: Final = "url"
CONFIG_SOURCES: Final = (CONFIG_SOURCE_RC, CONFIG_SOURCE_URL)

UPLOAD_TIMEOUT_SECONDS: Final = 21600
UPLOAD_SOCK_READ_SECONDS: Final = 900
UPLOAD_MAX_ATTEMPTS: Final = 5
REQUEST_TIMEOUT_SECONDS: Final = 60
RETRYABLE_HTTP_STATUSES: Final = frozenset({408, 429, 500, 502, 503, 504})

DATA_BACKUP_AGENT_LISTENERS: HassKey[list[Callable[[], None]]] = HassKey(
    f"{DOMAIN}.backup_agent_listeners"
)
DATA_COORDINATOR_MAP: HassKey[dict[str, RcloneBackupCoordinator]] = HassKey(
    f"{DOMAIN}.coordinators"
)
DATA_HTTP_REGISTERED: HassKey[bool] = HassKey(f"{DOMAIN}.http_registered")
DATA_PANEL_REGISTERED: HassKey[bool] = HassKey(f"{DOMAIN}.panel_registered")
DATA_STATIC_REGISTERED: HassKey[bool] = HassKey(f"{DOMAIN}.static_registered")
