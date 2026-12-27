"""Tests for Rclone integration backup artifact upload and offload policies."""

from __future__ import annotations

import hashlib
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from custom_components.rclone_backup.artifact_backup import (
    async_sync_integration_backups,
    async_upload_backup_artifact,
)
from custom_components.rclone_backup.const import DATA_COORDINATOR_MAP


def _make_coord(entry_id: str = "entry1", *, encrypt: bool = False) -> MagicMock:
    coord = MagicMock()
    coord.config_entry.entry_id = entry_id
    coord.config_entry.options = {
        "client_encryption_enabled": encrypt,
        "encryption_password": "secret" if encrypt else "",
    }
    client = MagicMock()
    client._base_url = "https://example.invalid/dav"
    client.uploaded: dict[str, bytes] = {}

    async def _req(method: str, url: str, **kwargs: object) -> tuple[int, dict, bytes]:
        if method == "MKCOL":
            return 201, {}, b""
        if method == "PROPFIND":
            folder = url.replace("https://example.invalid/dav", "").rstrip("/")
            items = "".join(
                f"<d:response><d:href>{folder}/{name}</d:href>"
                f"<d:propstat><d:prop><d:getcontentlength>{len(data)}</d:getcontentlength></d:prop></d:propstat></d:response>"
                for name, data in client.uploaded.items()
            )
            xml = f'<?xml version="1.0"?><d:multistatus xmlns:d="DAV:">{items}</d:multistatus>'
            return 207, {}, xml.encode("utf-8")
        if method == "DELETE":
            fname = url.rsplit("/", 1)[-1]
            client.uploaded.pop(fname, None)
            return 204, {}, b""
        return 200, {}, b""

    async def _put(path: str, open_stream: object, **kwargs: object) -> int:
        chunks = []
        stream = await open_stream()  # type: ignore[operator]
        async for chunk in stream:
            chunks.append(chunk)
        raw = b"".join(chunks)
        client.uploaded[path.rsplit("/", 1)[-1]] = raw
        return len(raw)

    client.async_request_raw = AsyncMock(side_effect=_req)
    client.async_upload_path_stream = AsyncMock(side_effect=_put)
    coord.client = client
    return coord


@pytest.mark.asyncio
async def test_upload_artifact_rejects_outside_backup_dir(
    hass: HomeAssistant, tmp_path: Path
) -> None:
    hass.config.config_dir = str(tmp_path)
    hass.data[DATA_COORDINATOR_MAP] = {"e1": _make_coord("e1")}
    outside = tmp_path / "secrets.yaml"
    outside.write_text("token: abc", encoding="utf-8")
    with pytest.raises(HomeAssistantError, match="outside HA backup"):
        await async_upload_backup_artifact(hass, file_path=str(outside), domain="openwrt")


@pytest.mark.asyncio
async def test_upload_artifact_smart_offload_and_full_offload(
    hass: HomeAssistant, tmp_path: Path
) -> None:
    hass.config.config_dir = str(tmp_path)
    coord = _make_coord("e1")
    hass.data[DATA_COORDINATOR_MAP] = {"e1": coord}

    bdir = tmp_path / "backups" / "openwrt"
    bdir.mkdir(parents=True)
    f1 = bdir / "router-20260101-010000.tar.gz"
    f2 = bdir / "router-20261226-010000.tar.gz"
    f3 = bdir / "router-20261227-010000.tar.gz"
    for idx, f in enumerate((f1, f2, f3)):
        f.write_bytes(f"data-{idx}".encode())
        import os

        os.utime(f, (1000 + idx * 100, 1000 + idx * 100))

    sha = hashlib.sha256(f3.read_bytes()).hexdigest()
    res = await async_upload_backup_artifact(
        hass,
        file_path=str(f3),
        domain="openwrt",
        mode="smart_offload",
        local_keep_count=2,
        remote_retention_days=90,
        sha256=sha,
    )
    assert res["uploaded"] is True
    assert res["verified"] is True
    assert res["local_pruned"] == [f1.name]
    assert not f1.exists()
    assert f2.exists() and f3.exists()

    res_full = await async_upload_backup_artifact(
        hass,
        file_path=str(f2),
        domain="openwrt",
        mode="full_offload",
    )
    assert res_full["local_pruned"] == [f2.name]
    assert not f2.exists()


@pytest.mark.asyncio
async def test_sync_integration_backups_skips_existing(
    hass: HomeAssistant, tmp_path: Path
) -> None:
    hass.config.config_dir = str(tmp_path)
    coord = _make_coord("e1")
    hass.data[DATA_COORDINATOR_MAP] = {"e1": coord}
    bdir = tmp_path / "backups" / "komodo"
    bdir.mkdir(parents=True)
    snap = bdir / "stack-20261227-020000.json"
    snap.write_text('{"ok": true}', encoding="utf-8")

    first = await async_sync_integration_backups(hass, mode="mirror")
    assert first["uploaded_count"] == 1
    second = await async_sync_integration_backups(hass, mode="mirror")
    assert second["uploaded_count"] == 0
    assert second["skipped_count"] == 1
