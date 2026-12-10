"""Service registration for Rclone Backup."""

from __future__ import annotations

try:
    import probatio as vol
except ImportError:
    import voluptuous as vol  # type: ignore[no-redef]
from homeassistant.const import ATTR_CONFIG_ENTRY_ID
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv

from .const import DATA_COORDINATOR_MAP, DOMAIN

SERVICE_REFRESH = "refresh"
SERVICE_SYNC_FOLDER = "sync_folder"
SERVICE_SYNC_CONFIG = "sync_config"

SERVICE_ENTRY_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_CONFIG_ENTRY_ID): cv.string,
    }
)


async def _run_on_targets(
    hass: HomeAssistant, call: ServiceCall, action: str
) -> None:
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
