"""Repair issue management and automatic diagnostic/fix flows for Rclone Backup."""

from __future__ import annotations

import inspect
from typing import Any

from homeassistant.components.repairs import RepairsFlow
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

from .const import DOMAIN
from .models import RcloneStatusData
from .repairs_flows import (
    ACTION_AUTO_REPAIR as ACTION_AUTO_REPAIR,
)
from .repairs_flows import (
    ACTION_REFRESH_QUOTA as ACTION_REFRESH_QUOTA,
)
from .repairs_flows import (
    ACTION_UPDATE_SETTINGS as ACTION_UPDATE_SETTINGS,
)
from .repairs_flows import (
    ACTION_UPDATE_THRESHOLD as ACTION_UPDATE_THRESHOLD,
)
from .repairs_flows import (
    CONF_REPAIR_ACTION as CONF_REPAIR_ACTION,
)
from .repairs_flows import (
    RcloneConnectionRepairFlow as RcloneConnectionRepairFlow,
)
from .repairs_flows import (
    RcloneLowStorageRepairFlow as RcloneLowStorageRepairFlow,
)
from .repairs_flows import (
    _async_resolve_dns_summary as _async_resolve_dns_summary,
)

ISSUE_CONNECTION_FAILED = "connection_failed"
ISSUE_LOW_STORAGE = "low_storage"
ISSUE_SETUP_FAILED = "setup_failed"

_SUPPORTS_ISSUE_CONFIG_ENTRY_ID = (
    "config_entry_id" in inspect.signature(ir.async_create_issue).parameters
)


def _async_create_issue(
    hass: HomeAssistant,
    domain: str,
    issue_id: str,
    *,
    config_entry_id: str | None = None,
    **kwargs: Any,
) -> None:
    """Create a repair issue compatible with HA <2026.12 and 2026.12+."""
    if _SUPPORTS_ISSUE_CONFIG_ENTRY_ID and config_entry_id is not None:
        kwargs["config_entry_id"] = config_entry_id
    ir.async_create_issue(hass, domain, issue_id, **kwargs)


def async_sync_repair_issues(
    hass: HomeAssistant,
    entry_id: str,
    entry_title: str,
    status: RcloneStatusData | None,
    low_space_threshold_pct: int,
    connection_error: str | None = None,
) -> None:
    """Create or clear repair issues based on current Rclone health and quota."""
    conn_issue_id = f"{ISSUE_CONNECTION_FAILED}_{entry_id}"
    space_issue_id = f"{ISSUE_LOW_STORAGE}_{entry_id}"

    if connection_error:
        _async_create_issue(
            hass,
            DOMAIN,
            conn_issue_id,
            config_entry_id=entry_id,
            data={"entry_id": entry_id},
            is_fixable=True,
            is_persistent=False,
            severity=ir.IssueSeverity.ERROR,
            translation_key=ISSUE_CONNECTION_FAILED,
            translation_placeholders={
                "name": entry_title,
                "error": connection_error,
            },
        )
    else:
        ir.async_delete_issue(hass, DOMAIN, conn_issue_id)

    free_pct = status.quota.free_percent if status and status.quota else None
    if (
        free_pct is not None
        and low_space_threshold_pct > 0
        and free_pct < low_space_threshold_pct
    ):
        _async_create_issue(
            hass,
            DOMAIN,
            space_issue_id,
            config_entry_id=entry_id,
            data={"entry_id": entry_id},
            is_fixable=True,
            is_persistent=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=ISSUE_LOW_STORAGE,
            translation_placeholders={
                "name": entry_title,
                "free_percent": f"{free_pct:.1f}",
                "threshold": str(low_space_threshold_pct),
            },
        )
    else:
        ir.async_delete_issue(hass, DOMAIN, space_issue_id)


def async_report_setup_issue(
    hass: HomeAssistant,
    *,
    issue_id: str,
    error: str,
    entry_id: str | None = None,
    entry_title: str | None = None,
) -> None:
    """Create a repair issue when integration or panel setup fails."""
    _async_create_issue(
        hass,
        DOMAIN,
        issue_id,
        config_entry_id=entry_id,
        is_fixable=False,
        is_persistent=True,
        severity=ir.IssueSeverity.ERROR,
        translation_key=ISSUE_SETUP_FAILED,
        translation_placeholders={
            "name": entry_title or "Rclone Backup",
            "error": error,
        },
    )


def async_clear_setup_issue(hass: HomeAssistant, *, issue_id: str) -> None:
    """Clear a previously reported setup repair issue."""
    ir.async_delete_issue(hass, DOMAIN, issue_id)


def async_clear_repair_issues(hass: HomeAssistant, entry_id: str) -> None:
    """Remove all repair issues associated with a config entry."""
    ir.async_delete_issue(hass, DOMAIN, f"{ISSUE_CONNECTION_FAILED}_{entry_id}")
    ir.async_delete_issue(hass, DOMAIN, f"{ISSUE_LOW_STORAGE}_{entry_id}")
    ir.async_delete_issue(hass, DOMAIN, f"{ISSUE_SETUP_FAILED}_{entry_id}")


def _extract_entry_id(issue_id: str, data: dict[str, Any] | None) -> str:
    if data and isinstance(data.get("entry_id"), str):
        return data["entry_id"]
    for prefix in (f"{ISSUE_CONNECTION_FAILED}_", f"{ISSUE_LOW_STORAGE}_"):
        if issue_id.startswith(prefix):
            return issue_id.removeprefix(prefix)
    return issue_id


class ConfirmRepairFlow(RepairsFlow):
    """Confirm restarting Home Assistant after an integration update."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> Any:
        return await self.async_step_confirm(user_input)

    async def async_step_confirm(self, user_input: dict[str, Any] | None = None) -> Any:
        if user_input is not None:
            await self.hass.services.async_call("homeassistant", "restart")
            return self.async_create_entry(title="", data={})
        return self.async_show_form(step_id="confirm")


async def async_create_fix_flow(
    hass: HomeAssistant,
    issue_id: str,
    data: dict[str, Any] | None,
) -> RepairsFlow:
    """Create a repair flow for Rclone Backup issues."""
    if issue_id.startswith("restart_required_"):
        return ConfirmRepairFlow()
    entry_id = _extract_entry_id(issue_id, data)
    if issue_id.startswith(f"{ISSUE_LOW_STORAGE}_"):
        return RcloneLowStorageRepairFlow(entry_id)
    return RcloneConnectionRepairFlow(entry_id)
