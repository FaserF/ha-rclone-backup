"""Tests for central rclone.conf synchronization."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from homeassistant.core import HomeAssistant

from custom_components.rclone_backup.config_sync import (
    RcloneConfigSyncManager,
    count_ini_sections,
    dump_dict_to_ini,
)
from custom_components.rclone_backup.const import CONFIG_SOURCE_RC


def test_dump_dict_to_ini_and_count() -> None:
    """Convert Rclone RC /config/dump JSON to standard rclone.conf INI."""
    payload = {
        "gdrive": {"type": "drive", "scope": "drive"},
        "cloud_pool_crypt": {"type": "crypt", "remote": "gdrive:pool"},
    }
    ini = dump_dict_to_ini(payload)
    assert "[cloud_pool_crypt]" in ini
    assert "[gdrive]" in ini
    assert "type = crypt" in ini
    assert count_ini_sections(ini) == 2


async def test_config_sync_writes_and_skips_unchanged(
    hass: HomeAssistant, tmp_path: Path
) -> None:
    """Verify atomic write on change and in_sync skip when hash matches."""
    target = tmp_path / "rclone" / "rclone.conf"
    client = MagicMock()
    client.async_rc_post = AsyncMock(
        return_value={"cloud_pool_crypt": {"type": "crypt", "remote": "gdrive:pool"}}
    )

    manager = RcloneConfigSyncManager(
        hass,
        client,
        enabled=True,
        source=CONFIG_SOURCE_RC,
        source_url="",
        username=None,
        password=None,
        target_path=str(target),
    )

    first = await manager.async_sync()
    assert first.status == "updated"
    assert first.remotes_count == 1
    assert target.is_file()

    second = await manager.async_sync()
    assert second.status == "in_sync"
    assert second.config_hash == first.config_hash
