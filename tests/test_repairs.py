"""Tests for Rclone Backup repair flows (automatic check & fix)."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from homeassistant.const import CONF_PASSWORD, CONF_URL, CONF_USERNAME, CONF_VERIFY_SSL
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.rclone_backup import ISSUE_DOMAIN_SETUP_FAILED, async_setup
from custom_components.rclone_backup.const import CONF_LOW_SPACE_THRESHOLD, DOMAIN
from custom_components.rclone_backup.models import RcloneQuotaData, RcloneStatusData
from custom_components.rclone_backup.repairs import (
    ACTION_AUTO_REPAIR,
    ACTION_UPDATE_SETTINGS,
    ACTION_UPDATE_THRESHOLD,
    CONF_REPAIR_ACTION,
    ISSUE_CONNECTION_FAILED,
    ISSUE_LOW_STORAGE,
    ISSUE_SETUP_FAILED,
    async_create_fix_flow,
    async_sync_repair_issues,
)


async def test_connection_repair_flow_auto_fixes(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_rclone_client: AsyncMock,
) -> None:
    """Verify connection repair flow automatically verifies and clears issue."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    async_sync_repair_issues(
        hass,
        mock_config_entry.entry_id,
        mock_config_entry.title,
        None,
        10,
        connection_error="SSL handshake failure",
    )

    with patch(
        "custom_components.rclone_backup.repairs_flows.RcloneApiClient",
        autospec=True,
    ) as mock_cls:
        client = mock_cls.return_value
        client.using_ipv4_fallback = True
        client.async_check_connection = AsyncMock(return_value=None)
        client.async_close = AsyncMock(return_value=None)

        flow = await async_create_fix_flow(
            hass,
            f"{ISSUE_CONNECTION_FAILED}_{mock_config_entry.entry_id}",
            {"entry_id": mock_config_entry.entry_id},
        )
        flow.hass = hass
        result = await flow.async_step_init()

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "auto_fixed"
    assert "IPv4 fallback" in result["description_placeholders"]["summary"]

    done = await flow.async_step_auto_fixed(user_input={})
    assert done["type"] is FlowResultType.CREATE_ENTRY


async def test_connection_repair_flow_manual_update_on_failure(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_rclone_client: AsyncMock,
) -> None:
    """Verify connection repair flow shows form on failure and saves updated URL/auth."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    with patch(
        "custom_components.rclone_backup.repairs_flows.RcloneApiClient",
        autospec=True,
    ) as mock_cls:
        client = mock_cls.return_value
        client.using_ipv4_fallback = False
        client.async_check_connection = AsyncMock(
            side_effect=RuntimeError("unreachable")
        )
        client.async_close = AsyncMock(return_value=None)

        flow = await async_create_fix_flow(
            hass,
            f"{ISSUE_CONNECTION_FAILED}_{mock_config_entry.entry_id}",
            None,
        )
        flow.hass = hass
        res_fail = await flow.async_step_init()
        assert res_fail["type"] is FlowResultType.FORM
        assert res_fail["step_id"] == "init"

        # Retry auto-repair still fails
        res_retry = await flow.async_step_init(
            user_input={CONF_REPAIR_ACTION: ACTION_AUTO_REPAIR}
        )
        assert res_retry["type"] is FlowResultType.FORM
        assert res_retry["errors"] == {"base": "unknown"}

        # Update settings succeeds
        client.async_check_connection = AsyncMock(return_value=None)
        res_update = await flow.async_step_init(
            user_input={
                CONF_REPAIR_ACTION: ACTION_UPDATE_SETTINGS,
                CONF_URL: "https://rclone-fixed.example.invalid",
                CONF_USERNAME: "new-user",
                CONF_PASSWORD: "new-password",
                CONF_VERIFY_SSL: True,
            }
        )

    assert res_update["type"] is FlowResultType.FORM
    assert res_update["step_id"] == "auto_fixed"
    assert mock_config_entry.data[CONF_URL] == "https://rclone-fixed.example.invalid"
    assert mock_config_entry.data[CONF_USERNAME] == "new-user"


async def test_low_storage_repair_flow(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_rclone_client: AsyncMock,
) -> None:
    """Verify low storage repair flow can adjust warning threshold."""
    mock_rclone_client.async_get_quota = AsyncMock(
        return_value=RcloneQuotaData(total=1000, used=950, free=50, trashed=0)
    )
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    async_sync_repair_issues(
        hass,
        mock_config_entry.entry_id,
        mock_config_entry.title,
        RcloneStatusData(
            quota=RcloneQuotaData(total=1000, used=950, free=50, trashed=0),
            backups_count=0,
            backups_size=0,
            latest_backup_date=None,
            latest_backup_name=None,
            rc_available=True,
            version="v1.69.1",
            status="low_space",
        ),
        10,
    )

    flow = await async_create_fix_flow(
        hass,
        f"{ISSUE_LOW_STORAGE}_{mock_config_entry.entry_id}",
        {"entry_id": mock_config_entry.entry_id},
    )
    flow.hass = hass
    res_init = await flow.async_step_init()
    assert res_init["type"] is FlowResultType.FORM
    assert res_init["step_id"] == "init"

    res_updated = await flow.async_step_init(
        user_input={
            CONF_REPAIR_ACTION: ACTION_UPDATE_THRESHOLD,
            CONF_LOW_SPACE_THRESHOLD: 3,
        }
    )
    assert res_updated["type"] is FlowResultType.FORM
    assert res_updated["step_id"] == "auto_fixed"
    assert mock_config_entry.options[CONF_LOW_SPACE_THRESHOLD] == 3


async def test_setup_failure_creates_repair_issue_and_clears(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_rclone_client: AsyncMock,
) -> None:
    """Verify domain and panel setup failures create repair issues instead of crashing setup."""
    issue_reg = ir.async_get(hass)

    with patch(
        "custom_components.rclone_backup.async_setup_services",
        side_effect=RuntimeError("boom domain"),
    ):
        assert await async_setup(hass, {}) is True

    issue = issue_reg.async_get_issue(DOMAIN, ISSUE_DOMAIN_SETUP_FAILED)
    assert issue is not None
    assert issue.translation_key == ISSUE_SETUP_FAILED

    assert await async_setup(hass, {}) is True
    assert issue_reg.async_get_issue(DOMAIN, ISSUE_DOMAIN_SETUP_FAILED) is None

    mock_config_entry.add_to_hass(hass)
    entry_issue_id = f"{ISSUE_SETUP_FAILED}_{mock_config_entry.entry_id}"
    with patch(
        "custom_components.rclone_backup.async_sync_panel",
        side_effect=RuntimeError("boom panel"),
    ):
        assert await hass.config_entries.async_setup(mock_config_entry.entry_id) is True
        await hass.async_block_till_done()

    entry_issue = issue_reg.async_get_issue(DOMAIN, entry_issue_id)
    assert entry_issue is not None
    assert entry_issue.translation_key == ISSUE_SETUP_FAILED

    assert await hass.config_entries.async_reload(mock_config_entry.entry_id) is True
    await hass.async_block_till_done()
    assert issue_reg.async_get_issue(DOMAIN, entry_issue_id) is None
