"""Tests for Supervisor hassio auto-discovery and new services."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.service_info.hassio import HassioServiceInfo
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.rclone_backup.const import (
    CONF_STREAM_GATEWAY_TRANSCODE,
    CONF_STREAM_GATEWAY_URL,
    DOMAIN,
)

from .conftest import MOCK_CONFIG_DATA


async def test_hassio_discovery_creates_entry(hass: HomeAssistant) -> None:
    """Test Supervisor discovery from NGINX add-on creates a linked entry."""
    discovery_info = HassioServiceInfo(
        config={
            "addon": "core_nginx",
            "host": "core-nginx",
            "port": 8097,
            "rclone_enabled": True,
            "rclone_remote": "cloud_pool_crypt:",
            "transcode_enabled": True,
        },
        name="NGINX",
        slug="core_nginx",
        uuid="nginx-uuid-1",
    )

    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_HASSIO},
        data=discovery_info,
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "hassio_confirm"

    with (
        patch(
            "custom_components.rclone_backup.config_flow.RcloneApiClient",
            autospec=True,
        ) as mock_cls,
        patch(
            "custom_components.rclone_backup.async_setup_entry",
            return_value=True,
        ),
    ):
        mock_cls.return_value.async_check_connection = AsyncMock(return_value=None)
        result2 = await hass.config_entries.flow.async_configure(
            result["flow_id"], user_input=MOCK_CONFIG_DATA
        )

    assert result2["type"] is FlowResultType.CREATE_ENTRY
    assert result2["data"][CONF_STREAM_GATEWAY_URL] == "http://core-nginx:8097"
    assert result2["data"][CONF_STREAM_GATEWAY_TRANSCODE] is True


async def test_hassio_discovery_updates_existing_entry(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """Test Supervisor discovery automatically links to an existing entry."""
    mock_config_entry.add_to_hass(hass)
    discovery_info = HassioServiceInfo(
        config={
            "addon": "local_nginx",
            "host": "local-nginx",
            "port": 8097,
            "rclone_remote": "cloud_pool_crypt:",
            "transcode_enabled": False,
        },
        name="NGINX",
        slug="local_nginx",
        uuid="nginx-uuid-2",
    )

    with patch(
        "custom_components.rclone_backup.async_setup_entry",
        return_value=True,
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": config_entries.SOURCE_HASSIO},
            data=discovery_info,
        )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert mock_config_entry.data[CONF_STREAM_GATEWAY_URL] == "http://local-nginx:8097"
