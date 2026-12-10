"""Button platform for Rclone Backup."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import RcloneBackupCoordinator, RcloneConfigEntry
from .entity import RcloneBackupEntity

PARALLEL_UPDATES = 0

REFRESH_DESCRIPTION = ButtonEntityDescription(
    key="refresh",
    translation_key="refresh",
    entity_category=EntityCategory.DIAGNOSTIC,
)

SYNC_FOLDER_DESCRIPTION = ButtonEntityDescription(
    key="sync_folder",
    translation_key="sync_folder",
    entity_category=EntityCategory.CONFIG,
)

SYNC_CONFIG_DESCRIPTION = ButtonEntityDescription(
    key="sync_config",
    translation_key="sync_config",
    entity_category=EntityCategory.CONFIG,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: RcloneConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Rclone Backup action buttons."""
    coord = entry.runtime_data
    async_add_entities(
        [
            RcloneRefreshButton(coord),
            RcloneSyncFolderButton(coord),
            RcloneSyncConfigButton(coord),
        ]
    )


class RcloneRefreshButton(RcloneBackupEntity, ButtonEntity):
    """Button triggering an immediate quota and backup inventory refresh."""

    entity_description = REFRESH_DESCRIPTION

    def __init__(self, coordinator: RcloneBackupCoordinator) -> None:
        """Initialize the refresh button."""
        super().__init__(coordinator, REFRESH_DESCRIPTION.key)

    async def async_press(self) -> None:
        """Trigger immediate coordinator refresh."""
        await self.coordinator.async_refresh()


class RcloneSyncFolderButton(RcloneBackupEntity, ButtonEntity):
    """Button triggering immediate encrypted folder synchronization."""

    entity_description = SYNC_FOLDER_DESCRIPTION

    def __init__(self, coordinator: RcloneBackupCoordinator) -> None:
        """Initialize the sync folder button."""
        super().__init__(coordinator, SYNC_FOLDER_DESCRIPTION.key)

    async def async_press(self) -> None:
        """Trigger immediate folder sync."""
        await self.coordinator.async_sync_folder(force=True)


class RcloneSyncConfigButton(RcloneBackupEntity, ButtonEntity):
    """Button triggering immediate central rclone.conf synchronization."""

    entity_description = SYNC_CONFIG_DESCRIPTION

    def __init__(self, coordinator: RcloneBackupCoordinator) -> None:
        """Initialize the sync config button."""
        super().__init__(coordinator, SYNC_CONFIG_DESCRIPTION.key)

    async def async_press(self) -> None:
        """Trigger immediate config sync."""
        await self.coordinator.async_sync_config(force=True)
