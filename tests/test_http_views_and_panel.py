"""Tests for Rclone Cloud Drive HTTP views and sidebar panel registration."""

from __future__ import annotations

from datetime import timedelta
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from aiohttp import FormData, web
from aiohttp.test_utils import make_mocked_request
from homeassistant.auth.const import GROUP_ID_READ_ONLY
from homeassistant.components.http.auth import async_sign_path
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.rclone_backup.api import RcloneApiClient
from custom_components.rclone_backup.const import (
    CONF_BACKUP_PATH,
    CONF_PANEL_ENABLED,
    CONF_PANEL_ICON,
    CONF_PANEL_TITLE,
    CONF_TRASH_ENABLED,
    DATA_COORDINATOR_MAP,
    DATA_HTTP_REGISTERED,
    DATA_PANEL_REGISTERED,
    DOMAIN,
    PANEL_URL_PATH,
)
from custom_components.rclone_backup.http_common import require_admin
from custom_components.rclone_backup.http_views import async_register_http_views
from custom_components.rclone_backup.models import RcloneQuotaData
from custom_components.rclone_backup.panel import async_sync_panel

from .test_drive_api import FakeWebDavServer


def test_require_admin_rejects_anonymous_and_non_admin(hass: HomeAssistant) -> None:
    """Verify non-admin or unauthenticated requests raise HTTP 403."""
    req_anon = make_mocked_request(
        "GET", "/api/rclone_backup/entries", app={"hass": hass}
    )
    with pytest.raises(web.HTTPForbidden):
        require_admin(req_anon)

    req_user = make_mocked_request(
        "GET", "/api/rclone_backup/entries", app={"hass": hass}
    )
    req_user["hass_user"] = SimpleNamespace(is_admin=False)
    with pytest.raises(web.HTTPForbidden):
        require_admin(req_user)


async def test_http_views_end_to_end_and_non_admin_403(
    hass: HomeAssistant,
    hass_client: Any,
    socket_enabled: Any,
) -> None:
    """Verify all Cloud Drive HTTP views, backup guard, CSP, Range, and upload."""
    assert await async_setup_component(hass, "http", {})
    server = FakeWebDavServer()
    api_client = RcloneApiClient(
        server.as_session(),
        server.base_url,
        backup_path="/backups/homeassistant",
        rc_enabled=True,
        remote_name="pool:",
    )
    entry = MockConfigEntry(
        domain=DOMAIN,
        entry_id="entry_test_1",
        title="Cloud Pool",
        data={"url": server.base_url, CONF_BACKUP_PATH: "/backups/homeassistant"},
        options={CONF_TRASH_ENABLED: True},
    )
    entry.add_to_hass(hass)

    coord = MagicMock()
    coord.config_entry = entry
    coord.client = api_client
    coord.data = SimpleNamespace(
        status="ok",
        quota=RcloneQuotaData(total=1000, used=200, free=800, trashed=0),
    )

    hass.data[DATA_COORDINATOR_MAP] = {entry.entry_id: coord}
    hass.data.pop(DATA_HTTP_REGISTERED, None)
    async_register_http_views(hass)
    client = await hass_client()

    # Non-admin authenticated HA user receives 403 across endpoints
    ro_user = await hass.auth.async_create_user(
        "viewer", group_ids=[GROUP_ID_READ_ONLY]
    )
    ro_rt = await hass.auth.async_create_refresh_token(
        ro_user, client_id="https://example.local"
    )
    ro_token = hass.auth.async_create_access_token(ro_rt)
    ro_headers = {"Authorization": f"Bearer {ro_token}"}
    for ro_resp in (
        await client.get("/api/rclone_backup/entries", headers=ro_headers),
        await client.get(
            f"/api/rclone_backup/{entry.entry_id}/list?path=/", headers=ro_headers
        ),
        await client.post(
            f"/api/rclone_backup/{entry.entry_id}/mkdir",
            json={"path": "/denied"},
            headers=ro_headers,
        ),
    ):
        assert ro_resp.status == 403

    # Entries & listing
    entries_resp = await client.get("/api/rclone_backup/entries")
    assert entries_resp.status == 200
    entries_json = await entries_resp.json()
    assert entries_json["entries"][0]["entry_id"] == entry.entry_id

    list_resp = await client.get(f"/api/rclone_backup/{entry.entry_id}/list?path=/")
    assert list_resp.status == 200
    list_json = await list_resp.json()
    assert any(item["name"] == "hello.txt" for item in list_json["items"])

    # Mkdir & search
    mk_resp = await client.post(
        f"/api/rclone_backup/{entry.entry_id}/mkdir", json={"path": "/paperless"}
    )
    assert mk_resp.status == 201

    search_resp = await client.get(
        f"/api/rclone_backup/{entry.entry_id}/search?q=report"
    )
    assert search_resp.status == 200
    assert (await search_resp.json())["items"][0]["path"] == "/report.pdf"

    # Protected backup_path guard on move & delete
    guard_move = await client.post(
        f"/api/rclone_backup/{entry.entry_id}/move",
        json={"src": "/backups/homeassistant/snap.tar", "dst": "/snap.tar"},
    )
    assert guard_move.status == 400
    assert (await guard_move.json())["requires_protected_confirmation"] is True

    guard_del = await client.post(
        f"/api/rclone_backup/{entry.entry_id}/delete",
        json={"paths": ["/backups/homeassistant/snap.tar"]},
    )
    assert guard_del.status == 400
    assert (await guard_del.json())["requires_protected_confirmation"] is True

    # Soft-trash, list, restore, delete single item, empty
    del_resp = await client.post(
        f"/api/rclone_backup/{entry.entry_id}/delete", json={"paths": ["/hello.txt"]}
    )
    assert del_resp.status == 200
    del_payload = await del_resp.json()
    assert del_payload["results"][0]["mode"] == "trashed"
    trash_id = del_payload["results"][0]["trash"]["id"]

    trash_list = await client.get(f"/api/rclone_backup/{entry.entry_id}/trash")
    assert trash_list.status == 200
    assert len((await trash_list.json())["items"]) == 1

    restore_resp = await client.post(
        f"/api/rclone_backup/{entry.entry_id}/trash/restore", json={"id": trash_id}
    )
    assert restore_resp.status == 200
    assert (await restore_resp.json())["restored_path"] == "/hello.txt"

    del2 = await client.post(
        f"/api/rclone_backup/{entry.entry_id}/delete", json={"paths": ["/hello.txt"]}
    )
    tid2 = (await del2.json())["results"][0]["trash"]["id"]
    single_del = await client.post(
        f"/api/rclone_backup/{entry.entry_id}/trash/delete", json={"id": tid2}
    )
    assert single_del.status == 200
    empty_resp = await client.post(
        f"/api/rclone_backup/{entry.entry_id}/trash/empty", json={}
    )
    assert empty_resp.status == 200

    # Sign + unauthenticated signed-URL playback + XSS HTML neutralization + PDF CSP + Range
    sign_resp = await client.post(
        f"/api/rclone_backup/{entry.entry_id}/sign",
        json={"path": "/evil.html", "download": False},
    )
    assert sign_resp.status == 200
    signed_url = (await sign_resp.json())["url"]
    assert "authSig=" in signed_url

    html_resp = await client.get(
        f"/api/rclone_backup/{entry.entry_id}/file?path=/evil.html&download=0"
    )
    assert html_resp.status == 200
    assert html_resp.headers["Content-Type"].startswith("text/plain")
    assert "sandbox;" in html_resp.headers["Content-Security-Policy"]

    pdf_resp = await client.get(
        f"/api/rclone_backup/{entry.entry_id}/file?path=/report.pdf&download=0"
    )
    assert pdf_resp.status == 200
    assert pdf_resp.headers["Content-Type"] == "application/pdf"
    assert "sandbox" not in pdf_resp.headers["Content-Security-Policy"]
    assert "frame-ancestors 'self'" in pdf_resp.headers["Content-Security-Policy"]

    range_resp = await client.get(
        f"/api/rclone_backup/{entry.entry_id}/file?path=/report.pdf&download=0",
        headers={"Range": "bytes=0-3"},
    )
    assert range_resp.status == 206
    assert await range_resp.read() == b"%PDF"

    # Also validate async_sign_path works when authenticated
    direct_signed = async_sign_path(
        hass,
        f"/api/rclone_backup/{entry.entry_id}/file?path=/report.pdf&download=0",
        timedelta(seconds=60),
    )
    assert "authSig=" in direct_signed

    # Raw + multipart upload + trash rejection
    raw_up = await client.post(
        f"/api/rclone_backup/{entry.entry_id}/upload?dir=/paperless&filename=scan.txt",
        data=b"scanned-doc",
    )
    assert raw_up.status == 201
    assert server.files["/paperless/scan.txt"] == b"scanned-doc"

    form = FormData()
    form.add_field("dir", "/paperless")
    form.add_field("file", b"multi-bytes", filename="form.bin")
    mp_up = await client.post(f"/api/rclone_backup/{entry.entry_id}/upload", data=form)
    assert mp_up.status == 201
    assert server.files["/paperless/form.bin"] == b"multi-bytes"

    trash_up = await client.post(
        f"/api/rclone_backup/{entry.entry_id}/upload?dir=/.trash&filename=bad.txt",
        data=b"no",
    )
    assert trash_up.status == 400


async def test_panel_registration_and_removal(hass: HomeAssistant) -> None:
    """Verify sidebar panel registers static paths, updates, and removes cleanly."""
    hass.http = MagicMock()
    hass.http.async_register_static_paths = AsyncMock()
    entry = MockConfigEntry(
        domain=DOMAIN,
        entry_id="panel_entry",
        options={
            CONF_PANEL_ENABLED: True,
            CONF_PANEL_TITLE: "My Drive",
            CONF_PANEL_ICON: "mdi:cloud",
        },
    )
    entry.add_to_hass(hass)
    coord = MagicMock(config_entry=entry)
    hass.data[DATA_COORDINATOR_MAP] = {entry.entry_id: coord}

    with (
        patch(
            "custom_components.rclone_backup.panel.frontend.async_register_built_in_panel"
        ) as reg_panel,
        patch(
            "custom_components.rclone_backup.panel.frontend.async_remove_panel"
        ) as rem_panel,
    ):
        await async_sync_panel(hass)
        hass.http.async_register_static_paths.assert_awaited_once()
        reg_panel.assert_called_once()
        assert reg_panel.call_args.kwargs["sidebar_title"] == "My Drive"
        assert reg_panel.call_args.kwargs["sidebar_icon"] == "mdi:cloud"
        assert reg_panel.call_args.kwargs["require_admin"] is True
        assert hass.data[DATA_PANEL_REGISTERED] is True

        # Disable panel option -> removes built-in panel
        hass.config_entries.async_update_entry(
            entry, options={CONF_PANEL_ENABLED: False}
        )
        await async_sync_panel(hass)
        rem_panel.assert_called_once_with(hass, PANEL_URL_PATH, warn_if_unknown=False)
        assert not hass.data.get(DATA_PANEL_REGISTERED)

    # Guard when hass.http is absent
    hass.http = None  # type: ignore[assignment]
    await async_sync_panel(hass)
