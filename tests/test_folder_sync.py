"""Tests for encrypted local-to-remote folder synchronization."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.core import HomeAssistant

from custom_components.rclone_backup.const import SYNC_DIRECTION_BIDIRECTIONAL
from custom_components.rclone_backup.crypto import decrypt_bytes, encrypt_relative_path
from custom_components.rclone_backup.folder_sync import RcloneFolderSyncManager
from custom_components.rclone_backup.webdav_xml import WebDavEntry


async def test_folder_sync_encrypted_upload_and_download(
    hass: HomeAssistant, tmp_path: Path
) -> None:
    """Verify encrypted upload of local file and decrypted download of remote file."""
    local_dir = tmp_path / "media" / "rclone"
    local_dir.mkdir(parents=True)
    local_file = local_dir / "note.txt"
    local_file.write_bytes(b"local-secret-note")

    uploaded: dict[str, bytes] = {}

    async def _fake_upload(
        _client: MagicMock, remote_full_path: str, content: bytes
    ) -> None:
        uploaded[remote_full_path] = content

    remote_enc_name = encrypt_relative_path("from_cloud.txt")
    client = MagicMock()

    with (
        patch(
            "custom_components.rclone_backup.folder_sync._ALLOWED_PREFIXES",
            (str(tmp_path),),
        ),
        patch(
            "custom_components.rclone_backup.folder_sync.webdav_ensure_path",
            new=AsyncMock(),
        ),
        patch(
            "custom_components.rclone_backup.folder_sync.webdav_list_dir_entries",
            new=AsyncMock(
                return_value=[
                    WebDavEntry(
                        name=remote_enc_name,
                        is_dir=False,
                        size=64,
                        mtime=9999999999.0,
                    )
                ]
            ),
        ),
        patch(
            "custom_components.rclone_backup.folder_sync.webdav_upload_bytes",
            side_effect=_fake_upload,
        ),
        patch(
            "custom_components.rclone_backup.folder_sync.webdav_download_bytes",
            new=AsyncMock(
                return_value=__import__(
                    "custom_components.rclone_backup.crypto", fromlist=["encrypt_bytes"]
                ).encrypt_bytes(b"cloud-secret-note", "vault-pass")
            ),
        ),
    ):
        manager = RcloneFolderSyncManager(
            hass,
            client,
            enabled=True,
            local_path=str(local_dir),
            remote_path="/homeassistant/data",
            direction=SYNC_DIRECTION_BIDIRECTIONAL,
            encryption_enabled=True,
            encryption_password="vault-pass",
        )
        status = await manager.async_sync()

    assert status.status == "synced"
    assert status.files_synced == 2
    assert (local_dir / "from_cloud.txt").read_bytes() == b"cloud-secret-note"

    expected_remote = f"/homeassistant/data/{encrypt_relative_path('note.txt')}"
    assert expected_remote in uploaded
    assert (
        decrypt_bytes(uploaded[expected_remote], "vault-pass") == b"local-secret-note"
    )
