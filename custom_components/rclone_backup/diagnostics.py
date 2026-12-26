"""Diagnostics support for Rclone Backup."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_PASSWORD, CONF_URL, CONF_USERNAME
from homeassistant.core import HomeAssistant

from .const import (
    CONF_CONFIG_SYNC_PASSWORD,
    CONF_CONFIG_SYNC_URL,
    CONF_CONFIG_SYNC_USERNAME,
    CONF_ENCRYPTION_PASSWORD,
    CONF_STREAM_GATEWAY_URL,
)
from .coordinator import RcloneConfigEntry

TO_REDACT = {
    CONF_PASSWORD,
    CONF_USERNAME,
    CONF_URL,
    CONF_ENCRYPTION_PASSWORD,
    CONF_CONFIG_SYNC_URL,
    CONF_CONFIG_SYNC_USERNAME,
    CONF_CONFIG_SYNC_PASSWORD,
    CONF_STREAM_GATEWAY_URL,
    "github_token",
    "token",
    "email",
    "host",
    "ip",
    "remote",
}
ISSUE_KEYS_TO_REDACT = {
    "token",
    "password",
    "username",
    "url",
    "host",
    "ip",
    "mac",
    "email",
    "entry_title",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: RcloneConfigEntry,
) -> dict[str, Any]:
    """Return redacted diagnostics for an Rclone Backup config entry."""
    coordinator = entry.runtime_data
    status = asdict(coordinator.data) if coordinator.data else None
    return {
        "entry": {
            "entry_id": entry.entry_id,
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "options": async_redact_data(dict(entry.options), TO_REDACT),
        },
        "status": async_redact_data(status, TO_REDACT) if status is not None else None,
        "last_update_success": coordinator.last_update_success,
    }
