"""Sidebar panel registration for the Rclone Cloud Drive Web UI."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant

from .const import (
    CONF_PANEL_ENABLED,
    CONF_PANEL_ICON,
    CONF_PANEL_TITLE,
    DATA_COORDINATOR_MAP,
    DATA_PANEL_REGISTERED,
    DATA_STATIC_REGISTERED,
    DEFAULT_PANEL_ENABLED,
    DEFAULT_PANEL_ICON,
    DEFAULT_PANEL_TITLE,
    PANEL_STATIC_VERSION,
    PANEL_URL_PATH,
    STATIC_URL_PATH,
)

FRONTEND_DIR = Path(__file__).parent / "frontend"


async def async_sync_panel(hass: HomeAssistant) -> None:
    """Register, update, or remove the Cloud Drive sidebar panel."""
    if getattr(hass, "http", None) is None:
        return

    if not hass.data.get(DATA_STATIC_REGISTERED) and FRONTEND_DIR.is_dir():
        await hass.http.async_register_static_paths(
            [
                StaticPathConfig(
                    STATIC_URL_PATH,
                    str(FRONTEND_DIR),
                    cache_headers=False,
                )
            ]
        )
        hass.data[DATA_STATIC_REGISTERED] = True

    coordinators = hass.data.get(DATA_COORDINATOR_MAP, {})
    active_panel_opts = None
    for coord in coordinators.values():
        opts = coord.config_entry.options
        if bool(opts.get(CONF_PANEL_ENABLED, DEFAULT_PANEL_ENABLED)):
            active_panel_opts = opts
            break

    if active_panel_opts is None:
        if hass.data.pop(DATA_PANEL_REGISTERED, False):
            frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
        return

    title = (
        str(active_panel_opts.get(CONF_PANEL_TITLE, DEFAULT_PANEL_TITLE)).strip()
        or DEFAULT_PANEL_TITLE
    )
    icon = (
        str(active_panel_opts.get(CONF_PANEL_ICON, DEFAULT_PANEL_ICON)).strip()
        or DEFAULT_PANEL_ICON
    )
    frontend.async_register_built_in_panel(
        hass,
        component_name="custom",
        sidebar_title=title,
        sidebar_icon=icon,
        frontend_url_path=PANEL_URL_PATH,
        config={
            "_panel_custom": {
                "name": "rclone-drive-panel",
                "module_url": (
                    f"{STATIC_URL_PATH}/rclone-drive-panel.js?v={PANEL_STATIC_VERSION}"
                ),
                "embed_iframe": False,
            }
        },
        require_admin=True,
        update=True,
    )
    hass.data[DATA_PANEL_REGISTERED] = True
