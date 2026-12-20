"""Repair issue management and automatic diagnostic/fix flows for Rclone Backup."""

from __future__ import annotations

import inspect
import socket
from typing import TYPE_CHECKING, Any
from urllib.parse import urlparse

try:
    import probatio as vol
except ImportError:
    import voluptuous as vol  # type: ignore[no-redef]
from homeassistant.components.repairs import RepairsFlow

if TYPE_CHECKING:
    from homeassistant.components.repairs import RepairsFlowResult
else:
    try:
        from homeassistant.components.repairs import RepairsFlowResult
    except ImportError:
        from homeassistant.data_entry_flow import FlowResult as RepairsFlowResult
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    CONF_PASSWORD,
    CONF_URL,
    CONF_USERNAME,
    CONF_VERIFY_SSL,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import (
    async_create_clientsession,
    async_get_clientsession,
)
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .api import RcloneApiClient, RcloneAuthError, RcloneConnectionError
from .const import (
    CONF_BACKUP_PATH,
    CONF_LOW_SPACE_THRESHOLD,
    CONF_RC_ENABLED,
    CONF_RC_PATH,
    CONF_REMOTE_NAME,
    DATA_COORDINATOR_MAP,
    DEFAULT_BACKUP_PATH,
    DEFAULT_LOW_SPACE_THRESHOLD,
    DEFAULT_RC_ENABLED,
    DEFAULT_RC_PATH,
    DEFAULT_REMOTE_NAME,
    DEFAULT_VERIFY_SSL,
    DOMAIN,
)
from .models import RcloneStatusData

ISSUE_CONNECTION_FAILED = "connection_failed"
ISSUE_LOW_STORAGE = "low_storage"
ISSUE_SETUP_FAILED = "setup_failed"

CONF_REPAIR_ACTION = "action"
ACTION_AUTO_REPAIR = "auto_repair"
ACTION_UPDATE_SETTINGS = "update_settings"
ACTION_REFRESH_QUOTA = "refresh_quota"
ACTION_UPDATE_THRESHOLD = "update_threshold"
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


async def async_create_fix_flow(
    hass: HomeAssistant,
    issue_id: str,
    data: dict[str, Any] | None,
) -> RepairsFlow:
    """Create a repair flow for Rclone Backup issues."""
    entry_id = _extract_entry_id(issue_id, data)
    if issue_id.startswith(f"{ISSUE_LOW_STORAGE}_"):
        return RcloneLowStorageRepairFlow(entry_id)
    return RcloneConnectionRepairFlow(entry_id)


async def _async_resolve_dns_summary(hass: HomeAssistant, base_url: str) -> str:
    """Resolve IPv4/IPv6 addresses for diagnostic display."""
    parsed = urlparse(base_url)
    host = parsed.hostname
    if not host:
        return "invalid URL host"
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    try:
        infos = await hass.loop.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except (OSError, RuntimeError) as exc:
        return f"DNS lookup failed ({exc})"
    ipv4 = sorted({str(info[4][0]) for info in infos if info[0] == socket.AF_INET})
    ipv6 = sorted({str(info[4][0]) for info in infos if info[0] == socket.AF_INET6})
    parts = []
    if ipv4:
        parts.append(f"IPv4: {', '.join(ipv4)}")
    if ipv6:
        parts.append(f"IPv6: {', '.join(ipv6)}")
    return " | ".join(parts) if parts else "no addresses resolved"


class RcloneConnectionRepairFlow(RepairsFlow):
    """Automatic check and interactive repair flow for connection_failed issues."""

    def __init__(self, entry_id: str) -> None:
        """Initialize connection repair flow."""
        self._entry_id = entry_id
        self._last_summary = ""
        self._last_error = ""

    def _get_entry(self) -> ConfigEntry | None:
        return self.hass.config_entries.async_get_entry(self._entry_id)

    async def _async_diagnose_and_test(
        self, candidate_data: dict[str, Any]
    ) -> tuple[bool, bool, str, str, str | None]:
        """Run DNS diagnostics and endpoint connectivity check with IPv4 fallback."""
        base_url = str(candidate_data.get(CONF_URL, "")).strip().rstrip("/")
        dns_summary = await _async_resolve_dns_summary(self.hass, base_url)
        verify_ssl = bool(candidate_data.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL))
        session = async_get_clientsession(self.hass, verify_ssl=verify_ssl)
        client = RcloneApiClient(
            session=session,
            base_url=base_url,
            username=candidate_data.get(CONF_USERNAME) or None,
            password=candidate_data.get(CONF_PASSWORD) or None,
            backup_path=candidate_data.get(CONF_BACKUP_PATH, DEFAULT_BACKUP_PATH),
            rc_enabled=bool(candidate_data.get(CONF_RC_ENABLED, DEFAULT_RC_ENABLED)),
            rc_path=candidate_data.get(CONF_RC_PATH, DEFAULT_RC_PATH),
            remote_name=str(candidate_data.get(CONF_REMOTE_NAME, DEFAULT_REMOTE_NAME)),
            ipv4_session_factory=lambda: async_create_clientsession(
                self.hass, verify_ssl=verify_ssl, family=socket.AF_INET
            ),
        )
        try:
            await client.async_check_connection()
            return True, client.using_ipv4_fallback, dns_summary, "", None
        except RcloneAuthError as exc:
            return (
                False,
                client.using_ipv4_fallback,
                dns_summary,
                str(exc),
                "invalid_auth",
            )
        except RcloneConnectionError as exc:
            return (
                False,
                client.using_ipv4_fallback,
                dns_summary,
                str(exc),
                "cannot_connect",
            )
        except Exception as exc:  # noqa: BLE001
            return False, client.using_ipv4_fallback, dns_summary, str(exc), "unknown"
        finally:
            await client.async_close()

    async def _async_refresh_or_reload(self, entry: ConfigEntry) -> None:
        coordinator = self.hass.data.get(DATA_COORDINATOR_MAP, {}).get(entry.entry_id)
        if coordinator is not None:
            await coordinator.async_request_refresh()
        else:
            await self.hass.config_entries.async_reload(entry.entry_id)

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> RepairsFlowResult:
        """Automatically test & repair, or prompt for updated settings if needed."""
        entry = self._get_entry()
        if entry is None:
            return self.async_abort(reason="entry_not_found")

        errors: dict[str, str] = {}
        current_data = dict(entry.data)

        if (
            user_input is None
            or user_input.get(CONF_REPAIR_ACTION) == ACTION_AUTO_REPAIR
        ):
            (
                ok,
                used_ipv4,
                dns_summary,
                err_msg,
                err_key,
            ) = await self._async_diagnose_and_test(current_data)
            if ok:
                await self._async_refresh_or_reload(entry)
                mode = "IPv4 fallback" if used_ipv4 else "primary connection"
                self._last_summary = f"DNS ({dns_summary}); verified via {mode}."
                return await self.async_step_auto_fixed()

            self._last_error = err_msg
            self._last_summary = dns_summary
            if user_input is not None and err_key:
                errors["base"] = err_key
        else:
            candidate = {
                **current_data,
                CONF_URL: str(user_input[CONF_URL]).strip().rstrip("/"),
                CONF_USERNAME: user_input.get(CONF_USERNAME, ""),
                CONF_VERIFY_SSL: bool(
                    user_input.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL)
                ),
            }
            if user_input.get(CONF_PASSWORD):
                candidate[CONF_PASSWORD] = user_input[CONF_PASSWORD]

            (
                ok,
                used_ipv4,
                dns_summary,
                err_msg,
                err_key,
            ) = await self._async_diagnose_and_test(candidate)
            if ok:
                self.hass.config_entries.async_update_entry(entry, data=candidate)
                await self.hass.config_entries.async_reload(entry.entry_id)
                mode = "IPv4 fallback" if used_ipv4 else "primary connection"
                self._last_summary = (
                    f"Settings saved; DNS ({dns_summary}); verified via {mode}."
                )
                return await self.async_step_auto_fixed()

            self._last_error = err_msg
            self._last_summary = dns_summary
            if err_key:
                errors["base"] = err_key
            current_data = candidate

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_REPAIR_ACTION, default=ACTION_AUTO_REPAIR
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=[
                            SelectOptionDict(
                                value=ACTION_AUTO_REPAIR,
                                label="Run automatic check & repair",
                            ),
                            SelectOptionDict(
                                value=ACTION_UPDATE_SETTINGS,
                                label="Save updated settings & repair",
                            ),
                        ],
                        mode=SelectSelectorMode.LIST,
                        translation_key="repair_connection_action",
                    )
                ),
                vol.Required(CONF_URL, default=current_data.get(CONF_URL, "")): str,
                vol.Optional(
                    CONF_USERNAME, default=current_data.get(CONF_USERNAME, "")
                ): str,
                vol.Optional(CONF_PASSWORD, default=""): str,
                vol.Required(
                    CONF_VERIFY_SSL,
                    default=current_data.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL),
                ): bool,
            }
        )
        return self.async_show_form(
            step_id="init",
            data_schema=schema,
            description_placeholders={
                "name": entry.title,
                "diagnostics": self._last_summary,
                "error": self._last_error,
            },
            errors=errors,
        )

    async def async_step_auto_fixed(
        self, user_input: dict[str, Any] | None = None
    ) -> RepairsFlowResult:
        """Confirm automatic repair result and close the issue."""
        if user_input is not None:
            return self.async_create_entry(data={})
        entry = self._get_entry()
        return self.async_show_form(
            step_id="auto_fixed",
            data_schema=vol.Schema({}),
            description_placeholders={
                "name": entry.title if entry else self._entry_id,
                "summary": self._last_summary,
            },
        )


class RcloneLowStorageRepairFlow(RepairsFlow):
    """Automatic quota re-check and threshold adjustment flow for low_storage."""

    def __init__(self, entry_id: str) -> None:
        """Initialize low storage repair flow."""
        self._entry_id = entry_id
        self._summary = ""

    def _get_entry(self) -> ConfigEntry | None:
        return self.hass.config_entries.async_get_entry(self._entry_id)

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> RepairsFlowResult:
        """Refresh quota or adjust low space threshold."""
        entry = self._get_entry()
        if entry is None:
            return self.async_abort(reason="entry_not_found")

        coordinator = self.hass.data.get(DATA_COORDINATOR_MAP, {}).get(entry.entry_id)
        threshold = int(
            entry.options.get(CONF_LOW_SPACE_THRESHOLD, DEFAULT_LOW_SPACE_THRESHOLD)
        )

        if (
            user_input is None
            or user_input.get(CONF_REPAIR_ACTION) == ACTION_REFRESH_QUOTA
        ):
            if coordinator is not None:
                await coordinator.async_request_refresh()
                status = coordinator.data
                free_pct = (
                    status.quota.free_percent if status and status.quota else None
                )
                if free_pct is not None and (threshold == 0 or free_pct >= threshold):
                    self._summary = (
                        f"Free space is {free_pct:.1f}% (threshold {threshold}%)."
                    )
                    return await self.async_step_auto_fixed()
                free_label = f"{free_pct:.1f}%" if free_pct is not None else "unknown"
            else:
                free_label = "unknown"
        else:
            new_threshold = int(user_input[CONF_LOW_SPACE_THRESHOLD])
            new_options = {**entry.options, CONF_LOW_SPACE_THRESHOLD: new_threshold}
            self.hass.config_entries.async_update_entry(entry, options=new_options)
            await self.hass.config_entries.async_reload(entry.entry_id)
            self._summary = f"Updated low space threshold to {new_threshold}%."
            return await self.async_step_auto_fixed()

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_REPAIR_ACTION, default=ACTION_REFRESH_QUOTA
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=[
                            SelectOptionDict(
                                value=ACTION_REFRESH_QUOTA,
                                label="Re-check storage quota now",
                            ),
                            SelectOptionDict(
                                value=ACTION_UPDATE_THRESHOLD,
                                label="Save new warning threshold",
                            ),
                        ],
                        mode=SelectSelectorMode.LIST,
                        translation_key="repair_storage_action",
                    )
                ),
                vol.Required(
                    CONF_LOW_SPACE_THRESHOLD,
                    default=threshold,
                ): vol.All(vol.Coerce(int), vol.Range(min=0, max=50)),
            }
        )
        return self.async_show_form(
            step_id="init",
            data_schema=schema,
            description_placeholders={
                "name": entry.title,
                "free_percent": free_label.removesuffix("%"),
                "threshold": str(threshold),
            },
        )

    async def async_step_auto_fixed(
        self, user_input: dict[str, Any] | None = None
    ) -> RepairsFlowResult:
        """Confirm quota recovery or threshold update."""
        if user_input is not None:
            return self.async_create_entry(data={})
        entry = self._get_entry()
        return self.async_show_form(
            step_id="auto_fixed",
            data_schema=vol.Schema({}),
            description_placeholders={
                "name": entry.title if entry else self._entry_id,
                "summary": self._summary,
            },
        )
