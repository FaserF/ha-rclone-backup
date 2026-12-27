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
from .artifact_backup import (
    _UPLOADED_KEYS_KEY,
    async_upload_backup_artifact,
)
from .backup import async_notify_backup_listeners
from .const import (
    CONF_AUTO_OFFLOAD_INTEGRATION_BACKUPS,
    CONF_BACKUP_PATH,
    CONF_INTEGRATION_BACKUP_LOCAL_KEEP,
    CONF_INTEGRATION_BACKUP_MODE,
    CONF_INTEGRATION_BACKUP_REMOTE_PATH,
    CONF_INTEGRATION_BACKUP_REMOTE_RETENTION_DAYS,
    CONF_RC_ENABLED,
    CONF_RC_PATH,
    CONF_REMOTE_NAME,
    DATA_COORDINATOR_MAP,
    DEFAULT_AUTO_OFFLOAD_INTEGRATION_BACKUPS,
    DEFAULT_BACKUP_PATH,
    DEFAULT_INTEGRATION_BACKUP_LOCAL_KEEP,
    DEFAULT_INTEGRATION_BACKUP_MODE,
    DEFAULT_INTEGRATION_BACKUP_REMOTE_PATH,
    DEFAULT_INTEGRATION_BACKUP_REMOTE_RETENTION_DAYS,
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
    SERVICE_SYNC_INTEGRATION_BACKUPS,
    SERVICE_UPLOAD_BACKUP_ARTIFACT,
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
    if entry.options.get(
        CONF_AUTO_OFFLOAD_INTEGRATION_BACKUPS, DEFAULT_AUTO_OFFLOAD_INTEGRATION_BACKUPS
    ):
        async def _on_backup_created(event: object) -> None:
            data = getattr(event, "data", None) or {}
            if not isinstance(data, dict) or data.get("cloud_native"):
                return
            fpath = str(data.get("path") or "").strip()
            dom = str(data.get("domain") or "").strip()
            fname = str(data.get("filename") or "").strip()
            sha = str(data.get("sha256") or "").strip()
            if not fpath or not dom:
                return
            dedup_key = f"{dom}:{fname}:{sha[:12]}"
            if dedup_key in hass.data.get(_UPLOADED_KEYS_KEY, set()):
                return
            try:
                await async_upload_backup_artifact(
                    hass,
                    file_path=fpath,
                    domain=dom,
                    entry_id=entry.entry_id,
                    remote_subpath=str(
                        entry.options.get(
                            CONF_INTEGRATION_BACKUP_REMOTE_PATH,
                            DEFAULT_INTEGRATION_BACKUP_REMOTE_PATH,
                        )
                    ),
                    mode=str(
                        entry.options.get(
                            CONF_INTEGRATION_BACKUP_MODE,
                            DEFAULT_INTEGRATION_BACKUP_MODE,
                        )
                    ),
                    local_keep_count=int(
                        entry.options.get(
                            CONF_INTEGRATION_BACKUP_LOCAL_KEEP,
                            DEFAULT_INTEGRATION_BACKUP_LOCAL_KEEP,
                        )
                    ),
                    remote_retention_days=int(
                        entry.options.get(
                            CONF_INTEGRATION_BACKUP_REMOTE_RETENTION_DAYS,
                            DEFAULT_INTEGRATION_BACKUP_REMOTE_RETENTION_DAYS,
                        )
                    ),
                    sha256=sha or None,
                    metadata=data.get("metadata") if isinstance(data.get("metadata"), dict) else None,
                )
            except Exception as err:
                _LOGGER.warning("Auto-offload of %s/%s failed: %s", dom, fname, err)

        entry.async_on_unload(
            hass.bus.async_listen("faserf_backup_created", _on_backup_created)
        )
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
            for svc in (
                SERVICE_REFRESH,
                SERVICE_SYNC_FOLDER,
                SERVICE_SYNC_CONFIG,
                SERVICE_UPLOAD_BACKUP_ARTIFACT,
                SERVICE_SYNC_INTEGRATION_BACKUPS,
            ):
                if hass.services.has_service(DOMAIN, svc):
                    hass.services.async_remove(DOMAIN, svc)
    return unload_ok


async def _async_update_listener(hass: HomeAssistant, entry: RcloneConfigEntry) -> None:
    """Reload config entry when options or config change."""
    await hass.config_entries.async_reload(entry.entry_id)
