"""Service registration for Rclone Backup."""

from __future__ import annotations

from typing import Any

try:
    import probatio as vol
except ImportError:
    import voluptuous as vol  # type: ignore[no-redef]
from homeassistant.const import ATTR_CONFIG_ENTRY_ID
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv

from .artifact_backup import (
    async_sync_integration_backups,
    async_upload_backup_artifact,
)
from .const import (
    DATA_COORDINATOR_MAP,
    DEFAULT_INTEGRATION_BACKUP_LOCAL_KEEP,
    DEFAULT_INTEGRATION_BACKUP_MODE,
    DEFAULT_INTEGRATION_BACKUP_REMOTE_PATH,
    DEFAULT_INTEGRATION_BACKUP_REMOTE_RETENTION_DAYS,
    DOMAIN,
    INTEGRATION_BACKUP_MODES,
)

SERVICE_REFRESH = "refresh"
SERVICE_SYNC_FOLDER = "sync_folder"
SERVICE_SYNC_CONFIG = "sync_config"
SERVICE_UPLOAD_BACKUP_ARTIFACT = "upload_backup_artifact"
SERVICE_SYNC_INTEGRATION_BACKUPS = "sync_integration_backups"

SERVICE_ENTRY_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_CONFIG_ENTRY_ID): cv.string,
    }
)

SERVICE_UPLOAD_ARTIFACT_SCHEMA = vol.Schema(
    {
        vol.Required("file_path"): cv.string,
        vol.Required("domain"): cv.string,
        vol.Optional(ATTR_CONFIG_ENTRY_ID): cv.string,
        vol.Optional("remote_subpath", default=DEFAULT_INTEGRATION_BACKUP_REMOTE_PATH): cv.string,
        vol.Optional("mode", default=DEFAULT_INTEGRATION_BACKUP_MODE): vol.In(INTEGRATION_BACKUP_MODES),
        vol.Optional("local_keep_count", default=DEFAULT_INTEGRATION_BACKUP_LOCAL_KEEP): vol.All(vol.Coerce(int), vol.Range(min=0, max=50)),
        vol.Optional("remote_retention_days", default=DEFAULT_INTEGRATION_BACKUP_REMOTE_RETENTION_DAYS): vol.All(vol.Coerce(int), vol.Range(min=0, max=3650)),
        vol.Optional("sha256"): cv.string,
        vol.Optional("metadata"): dict,
    }
)

SERVICE_SYNC_ARTIFACTS_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_CONFIG_ENTRY_ID): cv.string,
        vol.Optional("domains"): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional("remote_subpath", default=DEFAULT_INTEGRATION_BACKUP_REMOTE_PATH): cv.string,
        vol.Optional("mode", default=DEFAULT_INTEGRATION_BACKUP_MODE): vol.In(INTEGRATION_BACKUP_MODES),
        vol.Optional("local_keep_count", default=DEFAULT_INTEGRATION_BACKUP_LOCAL_KEEP): vol.All(vol.Coerce(int), vol.Range(min=0, max=50)),
        vol.Optional("remote_retention_days", default=DEFAULT_INTEGRATION_BACKUP_REMOTE_RETENTION_DAYS): vol.All(vol.Coerce(int), vol.Range(min=0, max=3650)),
    }
)


async def _run_on_targets(hass: HomeAssistant, call: ServiceCall, action: str) -> None:
    coordinators = hass.data.get(DATA_COORDINATOR_MAP, {})
    target_id = call.data.get(ATTR_CONFIG_ENTRY_ID)
    if target_id:
        coord = coordinators.get(target_id)
        if coord is None:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="entry_not_found",
                translation_placeholders={"entry_id": target_id},
            )
        targets = [coord]
    else:
        targets = list(coordinators.values())

    for coord in targets:
        if action == SERVICE_REFRESH:
            await coord.async_refresh()
        elif action == SERVICE_SYNC_FOLDER:
            await coord.async_sync_folder(force=True)
        elif action == SERVICE_SYNC_CONFIG:
            await coord.async_sync_config(force=True)


async def async_setup_services(hass: HomeAssistant) -> None:
    """Register domain services."""
    if hass.services.has_service(DOMAIN, SERVICE_REFRESH):
        return

    async def _handle_refresh(call: ServiceCall) -> None:
        await _run_on_targets(hass, call, SERVICE_REFRESH)

    async def _handle_sync_folder(call: ServiceCall) -> None:
        await _run_on_targets(hass, call, SERVICE_SYNC_FOLDER)

    async def _handle_sync_config(call: ServiceCall) -> None:
        await _run_on_targets(hass, call, SERVICE_SYNC_CONFIG)

    for service_name, handler in (
        (SERVICE_REFRESH, _handle_refresh),
        (SERVICE_SYNC_FOLDER, _handle_sync_folder),
        (SERVICE_SYNC_CONFIG, _handle_sync_config),
    ):
        hass.services.async_register(
            DOMAIN,
            service_name,
            handler,
            schema=SERVICE_ENTRY_SCHEMA,
        )

    async def _handle_upload_artifact(call: ServiceCall) -> dict[str, Any]:
        return await async_upload_backup_artifact(
            hass,
            file_path=str(call.data["file_path"]),
            domain=str(call.data["domain"]),
            entry_id=call.data.get(ATTR_CONFIG_ENTRY_ID),
            remote_subpath=str(call.data["remote_subpath"]),
            mode=str(call.data["mode"]),
            local_keep_count=int(call.data["local_keep_count"]),
            remote_retention_days=int(call.data["remote_retention_days"]),
            sha256=call.data.get("sha256"),
            metadata=call.data.get("metadata"),
        )

    async def _handle_sync_artifacts(call: ServiceCall) -> dict[str, Any]:
        return await async_sync_integration_backups(
            hass,
            domains=call.data.get("domains"),
            entry_id=call.data.get(ATTR_CONFIG_ENTRY_ID),
            remote_subpath=str(call.data["remote_subpath"]),
            mode=str(call.data["mode"]),
            local_keep_count=int(call.data["local_keep_count"]),
            remote_retention_days=int(call.data["remote_retention_days"]),
        )

    hass.services.async_register(
        DOMAIN,
        SERVICE_UPLOAD_BACKUP_ARTIFACT,
        _handle_upload_artifact,
        schema=SERVICE_UPLOAD_ARTIFACT_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SYNC_INTEGRATION_BACKUPS,
        _handle_sync_artifacts,
        schema=SERVICE_SYNC_ARTIFACTS_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
