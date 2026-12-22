"""Config flow for the Rclone Backup integration."""

from __future__ import annotations

import logging
import socket
from collections.abc import Mapping
from typing import Any

try:
    import probatio as vol
except ImportError:
    import voluptuous as vol  # type: ignore[no-redef]
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import (
    CONF_NAME,
    CONF_PASSWORD,
    CONF_URL,
    CONF_USERNAME,
    CONF_VERIFY_SSL,
)
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import (
    async_create_clientsession,
    async_get_clientsession,
)
from homeassistant.helpers.service_info.hassio import HassioServiceInfo

from .api import RcloneApiClient, RcloneAuthError, RcloneConnectionError
from .config_flow_base import (
    BaseConfigFlow,
    BaseOptionsFlow,
    build_password_selector,
    build_url_selector,
)
from .const import (
    CONF_ADDON_SLUG,
    CONF_BACKUP_PATH,
    CONF_CLIENT_ENCRYPTION_ENABLED,
    CONF_CONFIG_SYNC_ENABLED,
    CONF_CONFIG_SYNC_PASSWORD,
    CONF_CONFIG_SYNC_SOURCE,
    CONF_CONFIG_SYNC_URL,
    CONF_CONFIG_SYNC_USERNAME,
    CONF_CONFIG_TARGET_PATH,
    CONF_ENCRYPTION_PASSWORD,
    CONF_FOLDER_SYNC_ENABLED,
    CONF_LOCAL_SYNC_PATH,
    CONF_LOW_SPACE_THRESHOLD,
    CONF_PANEL_ENABLED,
    CONF_PANEL_ICON,
    CONF_PANEL_TITLE,
    CONF_RC_ENABLED,
    CONF_RC_PATH,
    CONF_REMOTE_NAME,
    CONF_REMOTE_SYNC_PATH,
    CONF_SCAN_INTERVAL,
    CONF_STREAM_GATEWAY_REMOTE,
    CONF_STREAM_GATEWAY_TRANSCODE,
    CONF_STREAM_GATEWAY_URL,
    CONF_SUPERVISOR_MOUNT_NAME,
    CONF_SYNC_DIRECTION,
    CONF_TRASH_ENABLED,
    CONF_TRASH_PATH,
    CONFIG_SOURCES,
    DEFAULT_BACKUP_PATH,
    DEFAULT_CLIENT_ENCRYPTION_ENABLED,
    DEFAULT_CONFIG_SYNC_ENABLED,
    DEFAULT_CONFIG_SYNC_SOURCE,
    DEFAULT_CONFIG_SYNC_URL,
    DEFAULT_CONFIG_TARGET_PATH,
    DEFAULT_FOLDER_SYNC_ENABLED,
    DEFAULT_LOCAL_SYNC_PATH,
    DEFAULT_LOW_SPACE_THRESHOLD,
    DEFAULT_NAME,
    DEFAULT_PANEL_ENABLED,
    DEFAULT_PANEL_ICON,
    DEFAULT_PANEL_TITLE,
    DEFAULT_RC_ENABLED,
    DEFAULT_RC_PATH,
    DEFAULT_REMOTE_NAME,
    DEFAULT_REMOTE_SYNC_PATH,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SUPERVISOR_MOUNT_NAME,
    DEFAULT_SYNC_DIRECTION,
    DEFAULT_TRASH_ENABLED,
    DEFAULT_TRASH_PATH,
    DEFAULT_VERIFY_SSL,
    DOMAIN,
    SYNC_DIRECTIONS,
)

LOGGER = logging.getLogger(__name__)


def _build_user_schema(defaults: Mapping[str, Any] | None = None) -> vol.Schema:
    src = defaults or {}
    return vol.Schema(
        {
            vol.Required(CONF_NAME, default=src.get(CONF_NAME, DEFAULT_NAME)): str,
            vol.Required(CONF_URL, default=src.get(CONF_URL, "")): build_url_selector(),
            vol.Optional(CONF_USERNAME, default=src.get(CONF_USERNAME, "")): str,
            vol.Optional(
                CONF_PASSWORD, default=src.get(CONF_PASSWORD, "")
            ): build_password_selector(),
            vol.Required(
                CONF_BACKUP_PATH,
                default=src.get(CONF_BACKUP_PATH, DEFAULT_BACKUP_PATH),
            ): str,
            vol.Required(
                CONF_RC_ENABLED,
                default=src.get(CONF_RC_ENABLED, DEFAULT_RC_ENABLED),
            ): bool,
            vol.Optional(
                CONF_RC_PATH, default=src.get(CONF_RC_PATH, DEFAULT_RC_PATH)
            ): str,
            vol.Optional(
                CONF_REMOTE_NAME,
                default=src.get(CONF_REMOTE_NAME, DEFAULT_REMOTE_NAME),
            ): str,
            vol.Required(
                CONF_VERIFY_SSL,
                default=src.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL),
            ): bool,
        }
    )


def _normalize_unique_id(url: str, backup_path: str) -> str:
    clean_url = url.strip().rstrip("/").lower()
    clean_path = "/" + "/".join(p for p in backup_path.split("/") if p)
    return f"{clean_url}{clean_path}"


class RcloneBackupConfigFlow(BaseConfigFlow, domain=DOMAIN):
    """Handle config flow for Rclone Backup."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize config flow state."""
        self._discovered_gateway: dict[str, Any] = {}

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: ConfigEntry,
    ) -> RcloneBackupOptionsFlow:
        """Create the options flow."""
        return RcloneBackupOptionsFlow()

    async def _async_validate_input(self, user_input: dict[str, Any]) -> None:
        verify_ssl = bool(user_input.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL))
        session = async_get_clientsession(self.hass, verify_ssl=verify_ssl)
        client = RcloneApiClient(
            session=session,
            base_url=user_input[CONF_URL].strip(),
            username=user_input.get(CONF_USERNAME) or None,
            password=user_input.get(CONF_PASSWORD) or None,
            backup_path=user_input.get(CONF_BACKUP_PATH, DEFAULT_BACKUP_PATH),
            rc_enabled=bool(user_input.get(CONF_RC_ENABLED, DEFAULT_RC_ENABLED)),
            rc_path=user_input.get(CONF_RC_PATH, DEFAULT_RC_PATH),
            remote_name=str(user_input.get(CONF_REMOTE_NAME, DEFAULT_REMOTE_NAME)),
            ipv4_session_factory=lambda: async_create_clientsession(
                self.hass, verify_ssl=verify_ssl, family=socket.AF_INET
            ),
        )
        try:
            await client.async_check_connection()
        finally:
            await client.async_close()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle initial setup step."""
        errors: dict[str, str] = {}
        if user_input is not None:
            unique_id = _normalize_unique_id(
                user_input[CONF_URL],
                user_input.get(CONF_BACKUP_PATH, DEFAULT_BACKUP_PATH),
            )
            await self.async_set_unique_id(unique_id)
            self._abort_if_unique_id_configured()

            try:
                await self._async_validate_input(user_input)
            except RcloneAuthError:
                errors["base"] = "invalid_auth"
            except RcloneConnectionError:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                LOGGER.exception("Unexpected error during Rclone connection check")
                errors["base"] = "unknown"
            else:
                cleaned = {
                    **user_input,
                    CONF_URL: user_input[CONF_URL].strip().rstrip("/"),
                }
                return self.async_create_entry(
                    title=user_input.get(CONF_NAME, DEFAULT_NAME),
                    data=cleaned,
                )

        return self.async_show_form(
            step_id="user",
            data_schema=_build_user_schema(user_input),
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Handle reauthentication trigger."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle reauthentication form submission."""
        reauth_entry = self._get_reauth_entry()
        errors: dict[str, str] = {}

        if user_input is not None:
            candidate = {**reauth_entry.data, **user_input}
            try:
                await self._async_validate_input(candidate)
            except RcloneAuthError:
                errors["base"] = "invalid_auth"
            except RcloneConnectionError:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                LOGGER.exception("Unexpected error during Rclone reauthentication")
                errors["base"] = "unknown"
            else:
                return self.async_update_reload_and_abort(
                    reauth_entry,
                    data_updates=user_input,
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {
                    vol.Optional(
                        CONF_USERNAME,
                        default=reauth_entry.data.get(CONF_USERNAME, ""),
                    ): str,
                    vol.Optional(CONF_PASSWORD, default=""): str,
                    vol.Required(
                        CONF_VERIFY_SSL,
                        default=reauth_entry.data.get(
                            CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL
                        ),
                    ): bool,
                }
            ),
            description_placeholders={"url": reauth_entry.data.get(CONF_URL, "")},
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle reconfiguration of server URL, paths, or credentials."""
        reconf_entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}

        if user_input is not None:
            new_unique = _normalize_unique_id(
                user_input[CONF_URL],
                user_input.get(CONF_BACKUP_PATH, DEFAULT_BACKUP_PATH),
            )
            await self.async_set_unique_id(new_unique)
            self._abort_if_unique_id_mismatch()

            try:
                await self._async_validate_input(user_input)
            except RcloneAuthError:
                errors["base"] = "invalid_auth"
            except RcloneConnectionError:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                LOGGER.exception("Unexpected error during Rclone reconfiguration")
                errors["base"] = "unknown"
            else:
                cleaned = {
                    **user_input,
                    CONF_URL: user_input[CONF_URL].strip().rstrip("/"),
                }
                return self.async_update_reload_and_abort(
                    reconf_entry,
                    data_updates=cleaned,
                )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_build_user_schema(user_input or reconf_entry.data),
            errors=errors,
        )

    async def async_step_hassio(
        self, discovery_info: HassioServiceInfo
    ) -> ConfigFlowResult:
        """Handle Supervisor auto-discovery from the NGINX add-on Stream Gateway."""
        config = getattr(discovery_info, "config", None) or {}
        slug = str(config.get("addon") or getattr(discovery_info, "slug", "") or "")
        host = str(config.get("host") or slug.replace("_", "-"))
        port = int(config.get("port", 8097))
        gateway_url = f"http://{host}:{port}" if host else ""
        transcode = bool(config.get("transcode_enabled", False))
        remote = str(config.get("rclone_remote", "")).strip()

        if not gateway_url:
            return self.async_abort(reason="not_supported")

        discovered_data = {
            CONF_ADDON_SLUG: slug,
            CONF_STREAM_GATEWAY_URL: gateway_url,
            CONF_STREAM_GATEWAY_TRANSCODE: transcode,
            CONF_STREAM_GATEWAY_REMOTE: remote,
        }

        current_entries = self._async_current_entries()
        if current_entries:
            entry = current_entries[0]
            if (
                entry.data.get(CONF_STREAM_GATEWAY_URL) != gateway_url
                or entry.data.get(CONF_STREAM_GATEWAY_TRANSCODE) != transcode
                or entry.data.get(CONF_STREAM_GATEWAY_REMOTE) != remote
            ):
                self.hass.config_entries.async_update_entry(
                    entry,
                    data={**entry.data, **discovered_data},
                )
                self.hass.async_create_task(
                    self.hass.config_entries.async_reload(entry.entry_id)
                )
            return self.async_abort(reason="already_configured")

        self._discovered_gateway = discovered_data
        await self.async_set_unique_id(f"hassio_{slug}_{port}")
        self._abort_if_unique_id_configured()
        return await self.async_step_hassio_confirm()

    async def async_step_hassio_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm Supervisor discovery and set up Rclone Backup with NGINX link."""
        errors: dict[str, str] = {}
        if user_input is not None:
            merged = {**self._discovered_gateway, **user_input}
            unique_id = _normalize_unique_id(
                merged[CONF_URL],
                merged.get(CONF_BACKUP_PATH, DEFAULT_BACKUP_PATH),
            )
            await self.async_set_unique_id(unique_id)
            self._abort_if_unique_id_configured()
            try:
                await self._async_validate_input(merged)
            except RcloneAuthError:
                errors["base"] = "invalid_auth"
            except RcloneConnectionError:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                LOGGER.exception("Unexpected error during Hassio discovery setup")
                errors["base"] = "unknown"
            else:
                cleaned = {
                    **merged,
                    CONF_URL: merged[CONF_URL].strip().rstrip("/"),
                }
                return self.async_create_entry(
                    title=merged.get(CONF_NAME, DEFAULT_NAME),
                    data=cleaned,
                )

        return self.async_show_form(
            step_id="hassio_confirm",
            data_schema=_build_user_schema(user_input),
            description_placeholders={
                "gateway_url": self._discovered_gateway.get(
                    CONF_STREAM_GATEWAY_URL, ""
                ),
                "addon": self._discovered_gateway.get(CONF_ADDON_SLUG, "nginx"),
            },
            errors=errors,
        )


class RcloneBackupOptionsFlow(BaseOptionsFlow):
    """Handle Rclone Backup options."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage integration options."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)

        opts = self.config_entry.options
        data = self.config_entry.data
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_SCAN_INTERVAL,
                        default=opts.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                    ): vol.All(vol.Coerce(int), vol.Range(min=60, max=3600)),
                    vol.Required(
                        CONF_LOW_SPACE_THRESHOLD,
                        default=opts.get(
                            CONF_LOW_SPACE_THRESHOLD, DEFAULT_LOW_SPACE_THRESHOLD
                        ),
                    ): vol.All(vol.Coerce(int), vol.Range(min=0, max=50)),
                    vol.Optional(
                        CONF_FOLDER_SYNC_ENABLED,
                        default=opts.get(
                            CONF_FOLDER_SYNC_ENABLED, DEFAULT_FOLDER_SYNC_ENABLED
                        ),
                    ): bool,
                    vol.Optional(
                        CONF_LOCAL_SYNC_PATH,
                        default=opts.get(CONF_LOCAL_SYNC_PATH, DEFAULT_LOCAL_SYNC_PATH),
                    ): str,
                    vol.Optional(
                        CONF_REMOTE_SYNC_PATH,
                        default=opts.get(
                            CONF_REMOTE_SYNC_PATH, DEFAULT_REMOTE_SYNC_PATH
                        ),
                    ): str,
                    vol.Optional(
                        CONF_SYNC_DIRECTION,
                        default=opts.get(CONF_SYNC_DIRECTION, DEFAULT_SYNC_DIRECTION),
                    ): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=list(SYNC_DIRECTIONS),
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        )
                    ),
                    vol.Optional(
                        CONF_CLIENT_ENCRYPTION_ENABLED,
                        default=opts.get(
                            CONF_CLIENT_ENCRYPTION_ENABLED,
                            DEFAULT_CLIENT_ENCRYPTION_ENABLED,
                        ),
                    ): bool,
                    vol.Optional(
                        CONF_ENCRYPTION_PASSWORD,
                        default=opts.get(CONF_ENCRYPTION_PASSWORD, ""),
                    ): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.PASSWORD
                        )
                    ),
                    vol.Optional(
                        CONF_CONFIG_SYNC_ENABLED,
                        default=opts.get(
                            CONF_CONFIG_SYNC_ENABLED, DEFAULT_CONFIG_SYNC_ENABLED
                        ),
                    ): bool,
                    vol.Optional(
                        CONF_CONFIG_SYNC_SOURCE,
                        default=opts.get(
                            CONF_CONFIG_SYNC_SOURCE, DEFAULT_CONFIG_SYNC_SOURCE
                        ),
                    ): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=list(CONFIG_SOURCES),
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        )
                    ),
                    vol.Optional(
                        CONF_CONFIG_SYNC_URL,
                        default=opts.get(CONF_CONFIG_SYNC_URL, DEFAULT_CONFIG_SYNC_URL),
                    ): str,
                    vol.Optional(
                        CONF_CONFIG_SYNC_USERNAME,
                        default=opts.get(CONF_CONFIG_SYNC_USERNAME, ""),
                    ): str,
                    vol.Optional(
                        CONF_CONFIG_SYNC_PASSWORD,
                        default=opts.get(CONF_CONFIG_SYNC_PASSWORD, ""),
                    ): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.PASSWORD
                        )
                    ),
                    vol.Optional(
                        CONF_CONFIG_TARGET_PATH,
                        default=opts.get(
                            CONF_CONFIG_TARGET_PATH, DEFAULT_CONFIG_TARGET_PATH
                        ),
                    ): str,
                    vol.Optional(
                        CONF_STREAM_GATEWAY_URL,
                        default=opts.get(
                            CONF_STREAM_GATEWAY_URL,
                            data.get(CONF_STREAM_GATEWAY_URL, ""),
                        ),
                    ): str,
                    vol.Optional(
                        CONF_STREAM_GATEWAY_TRANSCODE,
                        default=opts.get(
                            CONF_STREAM_GATEWAY_TRANSCODE,
                            data.get(CONF_STREAM_GATEWAY_TRANSCODE, False),
                        ),
                    ): bool,
                    vol.Optional(
                        CONF_PANEL_ENABLED,
                        default=opts.get(CONF_PANEL_ENABLED, DEFAULT_PANEL_ENABLED),
                    ): bool,
                    vol.Optional(
                        CONF_PANEL_TITLE,
                        default=opts.get(CONF_PANEL_TITLE, DEFAULT_PANEL_TITLE),
                    ): str,
                    vol.Optional(
                        CONF_PANEL_ICON,
                        default=opts.get(CONF_PANEL_ICON, DEFAULT_PANEL_ICON),
                    ): selector.IconSelector(),
                    vol.Optional(
                        CONF_TRASH_ENABLED,
                        default=opts.get(CONF_TRASH_ENABLED, DEFAULT_TRASH_ENABLED),
                    ): bool,
                    vol.Optional(
                        CONF_TRASH_PATH,
                        default=opts.get(CONF_TRASH_PATH, DEFAULT_TRASH_PATH),
                    ): str,
                    vol.Optional(
                        CONF_SUPERVISOR_MOUNT_NAME,
                        default=opts.get(
                            CONF_SUPERVISOR_MOUNT_NAME, DEFAULT_SUPERVISOR_MOUNT_NAME
                        ),
                    ): str,
                }
            ),
        )
