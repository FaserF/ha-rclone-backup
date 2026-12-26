"""The Rclone Backup integration."""

from __future__ import annotations

import logging
import socket

from homeassistant.const import (
    CONF_PASSWORD,
    CONF_URL,
    CONF_USERNAME,
    CONF_VERIFY_SSL,
    Platform,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import (
    async_create_clientsession,
    async_get_clientsession,
)
from homeassistant.helpers.typing import ConfigType

from .api import RcloneApiClient
from .backup import async_notify_backup_listeners
from .const import (
    CONF_BACKUP_PATH,
    CONF_RC_ENABLED,
    CONF_RC_PATH,
    CONF_REMOTE_NAME,
    DATA_COORDINATOR_MAP,
    DEFAULT_BACKUP_PATH,
    DEFAULT_RC_ENABLED,
    DEFAULT_RC_PATH,
    DEFAULT_REMOTE_NAME,
    DEFAULT_VERIFY_SSL,
    DOMAIN,
)
from .coordinator import RcloneBackupCoordinator, RcloneConfigEntry
from .http_views import async_register_http_views
from .panel import async_sync_panel
from .pii_migration import async_sanitize_entry_and_registry
from .repairs import (
    ISSUE_SETUP_FAILED,
    async_clear_repair_issues,
    async_clear_setup_issue,
    async_report_setup_issue,
)
from .services import (
    SERVICE_REFRESH,
    SERVICE_SYNC_CONFIG,
    SERVICE_SYNC_FOLDER,
    async_setup_services,
)

_LOGGER = logging.getLogger(__name__)
ISSUE_DOMAIN_SETUP_FAILED = f"{ISSUE_SETUP_FAILED}_domain"

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.SENSOR,
    Platform.UPDATE,
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the Rclone Backup domain services."""
    try:
        await async_setup_services(hass)
    except Exception as err:
        _LOGGER.exception("Failed to set up Rclone Backup domain services")
        async_report_setup_issue(
            hass,
            issue_id=ISSUE_DOMAIN_SETUP_FAILED,
            error=str(err),
        )
        return True
    async_clear_setup_issue(hass, issue_id=ISSUE_DOMAIN_SETUP_FAILED)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: RcloneConfigEntry) -> bool:
    """Set up Rclone Backup from a config entry."""
    await async_sanitize_entry_and_registry(hass, entry, "Rclone Backup")
    entry_setup_issue_id = f"{ISSUE_SETUP_FAILED}_{entry.entry_id}"
    try:
        await async_setup_services(hass)
    except Exception as err:
        _LOGGER.exception("Failed to set up Rclone Backup services for %s", entry.title)
        async_report_setup_issue(
            hass,
            issue_id=entry_setup_issue_id,
            error=str(err),
            entry_id=entry.entry_id,
            entry_title=entry.title,
        )
        return True

    verify_ssl = bool(entry.data.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL))
    session = async_get_clientsession(hass, verify_ssl=verify_ssl)
    client = RcloneApiClient(
        session=session,
        base_url=entry.data[CONF_URL],
        username=entry.data.get(CONF_USERNAME),
        password=entry.data.get(CONF_PASSWORD),
        backup_path=entry.data.get(CONF_BACKUP_PATH, DEFAULT_BACKUP_PATH),
        rc_enabled=bool(entry.data.get(CONF_RC_ENABLED, DEFAULT_RC_ENABLED)),
        rc_path=entry.data.get(CONF_RC_PATH, DEFAULT_RC_PATH),
        remote_name=str(entry.data.get(CONF_REMOTE_NAME, DEFAULT_REMOTE_NAME)),
        ipv4_session_factory=lambda: async_create_clientsession(
            hass, verify_ssl=verify_ssl, family=socket.AF_INET
        ),
    )

    coordinator = RcloneBackupCoordinator(hass, entry, client)

    entry.runtime_data = coordinator
    coordinators = hass.data.setdefault(DATA_COORDINATOR_MAP, {})
    coordinators[entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    try:
        async_register_http_views(hass)
        await async_sync_panel(hass)
    except Exception as err:
        _LOGGER.exception("Failed to initialize Rclone Backup UI for %s", entry.title)
        async_report_setup_issue(
            hass,
            issue_id=entry_setup_issue_id,
            error=str(err),
            entry_id=entry.entry_id,
            entry_title=entry.title,
        )
    else:
        async_clear_setup_issue(hass, issue_id=entry_setup_issue_id)
    async_notify_backup_listeners(hass)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    entry.async_create_background_task(
        hass,
        coordinator.async_refresh(),
        f"{DOMAIN}_first_refresh_{entry.entry_id}",
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: RcloneConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        coordinators = hass.data.get(DATA_COORDINATOR_MAP, {})
        coordinator = coordinators.pop(entry.entry_id, None)
        if coordinator is not None:
            await coordinator.client.async_close()
        async_clear_repair_issues(hass, entry.entry_id)
        await async_sync_panel(hass)
        async_notify_backup_listeners(hass)
        if not coordinators:
            for svc in (SERVICE_REFRESH, SERVICE_SYNC_FOLDER, SERVICE_SYNC_CONFIG):
                if hass.services.has_service(DOMAIN, svc):
                    hass.services.async_remove(DOMAIN, svc)
    return unload_ok


async def _async_update_listener(hass: HomeAssistant, entry: RcloneConfigEntry) -> None:
    """Reload config entry when options or config change."""
    await hass.config_entries.async_reload(entry.entry_id)
