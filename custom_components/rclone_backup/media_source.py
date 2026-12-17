"""Media Source platform for Rclone Backup & linked NGINX Stream Gateway."""

from __future__ import annotations

import mimetypes
from pathlib import Path
from urllib.parse import quote

from homeassistant.components.media_player import MediaClass, MediaType
from homeassistant.components.media_source import (
    BrowseMediaSource,
    MediaSource,
    MediaSourceItem,
    PlayMedia,
    Unresolvable,
)
from homeassistant.core import HomeAssistant

from .const import (
    CONF_LOCAL_SYNC_PATH,
    CONF_STREAM_GATEWAY_TRANSCODE,
    CONF_STREAM_GATEWAY_URL,
    DATA_COORDINATOR_MAP,
    DEFAULT_LOCAL_SYNC_PATH,
    DOMAIN,
)
from .coordinator import RcloneBackupCoordinator

_VIDEO_EXTS = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".m4v", ".ts"}
_AUDIO_EXTS = {".mp3", ".flac", ".wav", ".ogg", ".m4a", ".aac", ".opus"}
_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}


def _guess_media_type(path_str: str) -> tuple[str, MediaClass]:
    ext = Path(path_str).suffix.lower()
    mime, _ = mimetypes.guess_type(path_str)
    if ext in _VIDEO_EXTS:
        return mime or "video/mp4", MediaClass.VIDEO
    if ext in _AUDIO_EXTS:
        return mime or "audio/mpeg", MediaClass.MUSIC
    if ext in _IMAGE_EXTS:
        return mime or "image/jpeg", MediaClass.IMAGE
    return mime or "application/octet-stream", MediaClass.DIRECTORY


async def async_get_media_source(hass: HomeAssistant) -> MediaSource:
    """Set up Rclone Backup media source."""
    return RcloneMediaSource(hass)


class RcloneMediaSource(MediaSource):
    """Browse local synced folder or stream via linked NGINX Stream Gateway."""

    name: str = "Rclone Pool & Sync"

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize Rclone media source."""
        super().__init__(DOMAIN)
        self.hass = hass

    def _get_coordinators(self) -> dict[str, RcloneBackupCoordinator]:
        return self.hass.data.get(DATA_COORDINATOR_MAP, {})

    async def async_resolve_media(self, item: MediaSourceItem) -> PlayMedia:
        """Resolve a media item to a playable NGINX Stream Gateway or local URL."""
        identifier = item.identifier or ""
        if "/" not in identifier:
            raise Unresolvable(f"Invalid media identifier: {identifier}")
        entry_id, rel_path = identifier.split("/", 1)
        coord = self._get_coordinators().get(entry_id)
        if coord is None:
            raise Unresolvable(f"Rclone entry not found: {entry_id}")

        mime, _ = _guess_media_type(rel_path)
        gateway_url = str(
            coord.config_entry.options.get(
                CONF_STREAM_GATEWAY_URL,
                coord.config_entry.data.get(CONF_STREAM_GATEWAY_URL, ""),
            )
        ).strip()
        if gateway_url:
            transcode = bool(
                coord.config_entry.options.get(
                    CONF_STREAM_GATEWAY_TRANSCODE,
                    coord.config_entry.data.get(CONF_STREAM_GATEWAY_TRANSCODE, False),
                )
            )
            prefix = (
                "transcode" if transcode and mime.startswith("video/") else "stream"
            )
            url = f"{gateway_url.rstrip('/')}/{prefix}/{quote(rel_path, safe='/')}"
            return PlayMedia(url=url, mime_type=mime)

        local_root = Path(
            coord.config_entry.options.get(
                CONF_LOCAL_SYNC_PATH, DEFAULT_LOCAL_SYNC_PATH
            )
        )
        local_file = local_root / rel_path
        if local_file.is_file():
            return PlayMedia(url=f"/media/local/{rel_path}", mime_type=mime)
        raise Unresolvable(f"No stream gateway or local file available for {rel_path}")

    async def async_browse_media(self, item: MediaSourceItem) -> BrowseMediaSource:
        """Browse configured Rclone entries and their synced local folders."""
        coordinators = self._get_coordinators()
        identifier = item.identifier or ""

        if not identifier:
            children = [
                BrowseMediaSource(
                    domain=DOMAIN,
                    identifier=entry_id,
                    media_class=MediaClass.DIRECTORY,
                    media_content_type=MediaType.VIDEO,
                    title=coord.config_entry.title,
                    can_play=False,
                    can_expand=True,
                )
                for entry_id, coord in coordinators.items()
            ]
            return BrowseMediaSource(
                domain=DOMAIN,
                identifier="",
                media_class=MediaClass.DIRECTORY,
                media_content_type=MediaType.VIDEO,
                title=self.name,
                can_play=False,
                can_expand=True,
                children=children,
            )

        entry_id, _, subpath = identifier.partition("/")
        coord = coordinators.get(entry_id)
        if coord is None:
            raise Unresolvable(f"Rclone entry not found: {entry_id}")

        local_root = Path(
            coord.config_entry.options.get(
                CONF_LOCAL_SYNC_PATH, DEFAULT_LOCAL_SYNC_PATH
            )
        )
        target_dir = local_root / subpath if subpath else local_root

        def _list_dir() -> list[tuple[str, bool]]:
            if not target_dir.is_dir():
                return []
            return sorted(
                ((p.name, p.is_dir()) for p in target_dir.iterdir()),
                key=lambda row: (not row[1], row[0].lower()),
            )

        entries = await self.hass.async_add_executor_job(_list_dir)
        dir_children: list[BrowseMediaSource] = []
        for name, is_dir in entries:
            child_rel = f"{subpath}/{name}".lstrip("/")
            child_id = f"{entry_id}/{child_rel}"
            if is_dir:
                dir_children.append(
                    BrowseMediaSource(
                        domain=DOMAIN,
                        identifier=child_id,
                        media_class=MediaClass.DIRECTORY,
                        media_content_type=MediaType.VIDEO,
                        title=name,
                        can_play=False,
                        can_expand=True,
                    )
                )
            else:
                mime, mclass = _guess_media_type(name)
                dir_children.append(
                    BrowseMediaSource(
                        domain=DOMAIN,
                        identifier=child_id,
                        media_class=mclass,
                        media_content_type=mime,
                        title=name,
                        can_play=True,
                        can_expand=False,
                    )
                )

        return BrowseMediaSource(
            domain=DOMAIN,
            identifier=identifier,
            media_class=MediaClass.DIRECTORY,
            media_content_type=MediaType.VIDEO,
            title=Path(subpath).name if subpath else coord.config_entry.title,
            can_play=False,
            can_expand=True,
            children=dir_children,
        )
