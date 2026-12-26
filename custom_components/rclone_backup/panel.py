"""Sidebar panel registration for the Rclone Cloud Drive Web UI."""

from __future__ import annotations

import hashlib
import inspect
from contextlib import suppress
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import callback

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
    DOMAIN,
    PANEL_URL_PATH,
    STATIC_URL_PATH,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

STATIC_DIR: Final = Path(__file__).parent / "static"
PANEL_ENTRY: Final = "rclone-backup-panel.js"


def _panel_cache_key() -> str | None:
    entry = STATIC_DIR / "panel" / PANEL_ENTRY
    if not entry.is_file():
        return None
    return hashlib.sha256(entry.read_bytes()).hexdigest()[:16]


async def async_sync_panel(hass: HomeAssistant) -> None:
    """Register, update, or remove the Cloud Drive sidebar panel (HA 2026.12+ native)."""
    if getattr(hass, "http", None) is None:
        return

    if not hass.data.get(DATA_STATIC_REGISTERED) and STATIC_DIR.is_dir():
        await hass.http.async_register_static_paths(
            [
                StaticPathConfig(
                    STATIC_URL_PATH,
                    str(STATIC_DIR),
                    cache_headers=True,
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

    cache_key = await hass.async_add_executor_job(_panel_cache_key)
    if cache_key is None:
        return

    show_in_sidebar = active_panel_opts is not None
    title = (
        str(active_panel_opts.get(CONF_PANEL_TITLE, DEFAULT_PANEL_TITLE)).strip()
        if active_panel_opts
        else DEFAULT_PANEL_TITLE
    ) or DEFAULT_PANEL_TITLE
    icon = (
        str(active_panel_opts.get(CONF_PANEL_ICON, DEFAULT_PANEL_ICON)).strip()
        if active_panel_opts
        else DEFAULT_PANEL_ICON
    ) or DEFAULT_PANEL_ICON

    module_url = f"{STATIC_URL_PATH}/panel/{PANEL_ENTRY}?v={cache_key}"
    kwargs: dict[str, Any] = {
        "webcomponent_name": "rclone-drive-panel",
        "frontend_url_path": PANEL_URL_PATH,
        "sidebar_title": title if show_in_sidebar else None,
        "sidebar_icon": icon if show_in_sidebar else None,
        "module_url": module_url,
        "embed_iframe": False,
        "require_admin": True,
        "config_panel_domain": DOMAIN,
        "handle_safe_area": True,
    }
    with suppress(TypeError, ValueError):
        sig = inspect.signature(panel_custom.async_register_panel)
        if not any(
            p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()
        ):
            kwargs = {k: v for k, v in kwargs.items() if k in sig.parameters}

    if not show_in_sidebar:
        if hass.data.get(DATA_PANEL_REGISTERED):
            frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
            hass.data.pop(DATA_PANEL_REGISTERED, None)
        return
    if hass.data.get(DATA_PANEL_REGISTERED):
        frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
    await panel_custom.async_register_panel(hass, **kwargs)
    hass.data[DATA_PANEL_REGISTERED] = True


@callback
def _unused() -> None:
    return None
