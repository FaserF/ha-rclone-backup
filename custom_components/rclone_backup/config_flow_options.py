"""Options flow for the Rclone Backup integration."""

from __future__ import annotations

from typing import Any

try:
    import probatio as vol
except ImportError:
    import voluptuous as vol  # type: ignore[no-redef]
from homeassistant.config_entries import ConfigFlowResult
from homeassistant.helpers import selector

from .config_flow_base import BaseOptionsFlow
from .const import (
    CONF_AUTO_OFFLOAD_INTEGRATION_BACKUPS,
    CONF_CLIENT_ENCRYPTION_ENABLED,
    CONF_CONFIG_SYNC_ENABLED,
    CONF_CONFIG_SYNC_PASSWORD,
    CONF_CONFIG_SYNC_SOURCE,
    CONF_CONFIG_SYNC_URL,
    CONF_CONFIG_SYNC_USERNAME,
    CONF_CONFIG_TARGET_PATH,
    CONF_ENCRYPTION_PASSWORD,
    CONF_FOLDER_SYNC_ENABLED,
    CONF_INTEGRATION_BACKUP_LOCAL_KEEP,
    CONF_INTEGRATION_BACKUP_MODE,
    CONF_INTEGRATION_BACKUP_REMOTE_PATH,
    CONF_INTEGRATION_BACKUP_REMOTE_RETENTION_DAYS,
    CONF_LOCAL_SYNC_PATH,
    CONF_LOW_SPACE_THRESHOLD,
    CONF_PANEL_ENABLED,
    CONF_PANEL_ICON,
    CONF_PANEL_TITLE,
    CONF_REMOTE_SYNC_PATH,
    CONF_SCAN_INTERVAL,
    CONF_STREAM_GATEWAY_TRANSCODE,
    CONF_STREAM_GATEWAY_URL,
    CONF_SUPERVISOR_MOUNT_NAME,
    CONF_SYNC_DIRECTION,
    CONF_TRASH_ENABLED,
    CONF_TRASH_PATH,
    CONFIG_SOURCES,
    DEFAULT_AUTO_OFFLOAD_INTEGRATION_BACKUPS,
    DEFAULT_CLIENT_ENCRYPTION_ENABLED,
    DEFAULT_CONFIG_SYNC_ENABLED,
    DEFAULT_CONFIG_SYNC_SOURCE,
    DEFAULT_CONFIG_SYNC_URL,
    DEFAULT_CONFIG_TARGET_PATH,
    DEFAULT_FOLDER_SYNC_ENABLED,
    DEFAULT_INTEGRATION_BACKUP_LOCAL_KEEP,
    DEFAULT_INTEGRATION_BACKUP_MODE,
    DEFAULT_INTEGRATION_BACKUP_REMOTE_PATH,
    DEFAULT_INTEGRATION_BACKUP_REMOTE_RETENTION_DAYS,
    DEFAULT_LOCAL_SYNC_PATH,
    DEFAULT_LOW_SPACE_THRESHOLD,
    DEFAULT_PANEL_ENABLED,
    DEFAULT_PANEL_ICON,
    DEFAULT_PANEL_TITLE,
    DEFAULT_REMOTE_SYNC_PATH,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SUPERVISOR_MOUNT_NAME,
    DEFAULT_SYNC_DIRECTION,
    DEFAULT_TRASH_ENABLED,
    DEFAULT_TRASH_PATH,
    INTEGRATION_BACKUP_MODES,
    SYNC_DIRECTIONS,
)


class RcloneBackupOptionsFlow(BaseOptionsFlow):
    """Handle Rclone Backup options."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage integration options."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)

        opts = self.config_entry.options
        data = self.config_entry.data
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_SCAN_INTERVAL,
                        default=opts.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                    ): vol.All(vol.Coerce(int), vol.Range(min=60, max=3600)),
                    vol.Required(
                        CONF_LOW_SPACE_THRESHOLD,
                        default=opts.get(
                            CONF_LOW_SPACE_THRESHOLD, DEFAULT_LOW_SPACE_THRESHOLD
                        ),
                    ): vol.All(vol.Coerce(int), vol.Range(min=0, max=50)),
                    vol.Optional(
                        CONF_FOLDER_SYNC_ENABLED,
                        default=opts.get(
                            CONF_FOLDER_SYNC_ENABLED, DEFAULT_FOLDER_SYNC_ENABLED
                        ),
                    ): bool,
                    vol.Optional(
                        CONF_LOCAL_SYNC_PATH,
                        default=opts.get(CONF_LOCAL_SYNC_PATH, DEFAULT_LOCAL_SYNC_PATH),
                    ): str,
                    vol.Optional(
                        CONF_REMOTE_SYNC_PATH,
                        default=opts.get(
                            CONF_REMOTE_SYNC_PATH, DEFAULT_REMOTE_SYNC_PATH
                        ),
                    ): str,
                    vol.Optional(
                        CONF_SYNC_DIRECTION,
                        default=opts.get(CONF_SYNC_DIRECTION, DEFAULT_SYNC_DIRECTION),
                    ): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=list(SYNC_DIRECTIONS),
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        )
                    ),
                    vol.Optional(
                        CONF_CLIENT_ENCRYPTION_ENABLED,
                        default=opts.get(
                            CONF_CLIENT_ENCRYPTION_ENABLED,
                            DEFAULT_CLIENT_ENCRYPTION_ENABLED,
                        ),
                    ): bool,
                    vol.Optional(
                        CONF_ENCRYPTION_PASSWORD,
                        default=opts.get(CONF_ENCRYPTION_PASSWORD, ""),
                    ): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.PASSWORD
                        )
                    ),
                    vol.Optional(
                        CONF_CONFIG_SYNC_ENABLED,
                        default=opts.get(
                            CONF_CONFIG_SYNC_ENABLED, DEFAULT_CONFIG_SYNC_ENABLED
                        ),
                    ): bool,
                    vol.Optional(
                        CONF_CONFIG_SYNC_SOURCE,
                        default=opts.get(
                            CONF_CONFIG_SYNC_SOURCE, DEFAULT_CONFIG_SYNC_SOURCE
                        ),
                    ): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=list(CONFIG_SOURCES),
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        )
                    ),
                    vol.Optional(
                        CONF_CONFIG_SYNC_URL,
                        default=opts.get(CONF_CONFIG_SYNC_URL, DEFAULT_CONFIG_SYNC_URL),
                    ): str,
                    vol.Optional(
                        CONF_CONFIG_SYNC_USERNAME,
                        default=opts.get(CONF_CONFIG_SYNC_USERNAME, ""),
                    ): str,
                    vol.Optional(
                        CONF_CONFIG_SYNC_PASSWORD,
                        default=opts.get(CONF_CONFIG_SYNC_PASSWORD, ""),
                    ): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.PASSWORD
                        )
                    ),
                    vol.Optional(
                        CONF_CONFIG_TARGET_PATH,
                        default=opts.get(
                            CONF_CONFIG_TARGET_PATH, DEFAULT_CONFIG_TARGET_PATH
                        ),
                    ): str,
                    vol.Optional(
                        CONF_STREAM_GATEWAY_URL,
                        default=opts.get(
                            CONF_STREAM_GATEWAY_URL,
                            data.get(CONF_STREAM_GATEWAY_URL, ""),
                        ),
                    ): str,
                    vol.Optional(
                        CONF_STREAM_GATEWAY_TRANSCODE,
                        default=opts.get(
                            CONF_STREAM_GATEWAY_TRANSCODE,
                            data.get(CONF_STREAM_GATEWAY_TRANSCODE, False),
                        ),
                    ): bool,
                    vol.Optional(
                        CONF_PANEL_ENABLED,
                        default=opts.get(CONF_PANEL_ENABLED, DEFAULT_PANEL_ENABLED),
                    ): bool,
                    vol.Optional(
                        CONF_PANEL_TITLE,
                        default=opts.get(CONF_PANEL_TITLE, DEFAULT_PANEL_TITLE),
                    ): str,
                    vol.Optional(
                        CONF_PANEL_ICON,
                        default=opts.get(CONF_PANEL_ICON, DEFAULT_PANEL_ICON),
                    ): selector.IconSelector(),
                    vol.Optional(
                        CONF_TRASH_ENABLED,
                        default=opts.get(CONF_TRASH_ENABLED, DEFAULT_TRASH_ENABLED),
                    ): bool,
                    vol.Optional(
                        CONF_TRASH_PATH,
                        default=opts.get(CONF_TRASH_PATH, DEFAULT_TRASH_PATH),
                    ): str,
                    vol.Optional(
                        CONF_SUPERVISOR_MOUNT_NAME,
                        default=opts.get(
                            CONF_SUPERVISOR_MOUNT_NAME, DEFAULT_SUPERVISOR_MOUNT_NAME
                        ),
                    ): str,
                    vol.Optional(
                        CONF_AUTO_OFFLOAD_INTEGRATION_BACKUPS,
                        default=opts.get(
                            CONF_AUTO_OFFLOAD_INTEGRATION_BACKUPS,
                            DEFAULT_AUTO_OFFLOAD_INTEGRATION_BACKUPS,
                        ),
                    ): bool,
                    vol.Optional(
                        CONF_INTEGRATION_BACKUP_REMOTE_PATH,
                        default=opts.get(
                            CONF_INTEGRATION_BACKUP_REMOTE_PATH,
                            DEFAULT_INTEGRATION_BACKUP_REMOTE_PATH,
                        ),
                    ): str,
                    vol.Optional(
                        CONF_INTEGRATION_BACKUP_MODE,
                        default=opts.get(
                            CONF_INTEGRATION_BACKUP_MODE,
                            DEFAULT_INTEGRATION_BACKUP_MODE,
                        ),
                    ): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=list(INTEGRATION_BACKUP_MODES),
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        )
                    ),
                    vol.Optional(
                        CONF_INTEGRATION_BACKUP_LOCAL_KEEP,
                        default=opts.get(
                            CONF_INTEGRATION_BACKUP_LOCAL_KEEP,
                            DEFAULT_INTEGRATION_BACKUP_LOCAL_KEEP,
                        ),
                    ): vol.All(vol.Coerce(int), vol.Range(min=0, max=50)),
                    vol.Optional(
                        CONF_INTEGRATION_BACKUP_REMOTE_RETENTION_DAYS,
                        default=opts.get(
                            CONF_INTEGRATION_BACKUP_REMOTE_RETENTION_DAYS,
                            DEFAULT_INTEGRATION_BACKUP_REMOTE_RETENTION_DAYS,
                        ),
                    ): vol.All(vol.Coerce(int), vol.Range(min=0, max=3650)),
                }
            ),
        )
