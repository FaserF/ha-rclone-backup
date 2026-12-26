"""Central rclone.conf synchronization from primary Rclone server."""

from __future__ import annotations

import base64
import hashlib
import logging
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import aiohttp
from homeassistant.core import HomeAssistant

from .api import RcloneApiClient, RcloneError
from .const import CONFIG_SOURCE_RC, CONFIG_SOURCE_URL, REQUEST_TIMEOUT_SECONDS
from .exceptions import format_exception
from .models import ConfigSyncStatus

LOGGER = logging.getLogger(__name__)


def dump_dict_to_ini(remotes: dict[str, Any]) -> str:
    """Convert Rclone RC `/config/dump` JSON payload into standard rclone.conf INI."""
    lines: list[str] = []
    for section in sorted(remotes):
        values = remotes.get(section)
        if not isinstance(values, dict):
            continue
        lines.append(f"[{section}]")
        for key in sorted(values):
            val = values[key]
            if val is None:
                continue
            lines.append(f"{key} = {val}")
        lines.append("")
    return "\n".join(lines).rstrip() + ("\n" if lines else "")


def count_ini_sections(ini_text: str) -> int:
    """Count `[section]` headers in an rclone.conf string."""
    return sum(
        1
        for line in ini_text.splitlines()
        if line.strip().startswith("[") and line.strip().endswith("]")
    )


def _read_existing_hash(target: Path) -> str | None:
    if not target.is_file():
        return None
    data = target.read_bytes()
    return hashlib.sha256(data).hexdigest()


def _write_atomic(target: Path, content: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=".rclone_conf_", suffix=".tmp", dir=str(target.parent)
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
        os.chmod(tmp_name, 0o600)
        os.replace(tmp_name, target)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


class RcloneConfigSyncManager:
    """Synchronizes `rclone.conf` from Oracle VM / primary Rclone server."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: RcloneApiClient,
        *,
        enabled: bool,
        source: str,
        source_url: str,
        username: str | None,
        password: str | None,
        target_path: str,
    ) -> None:
        """Initialize the config sync manager."""
        self.hass = hass
        self.client = client
        self.enabled = enabled
        self.source = source
        self.source_url = source_url.strip()
        self.username = username
        self.password = password
        self.target_path = target_path.strip()
        self._last_status: ConfigSyncStatus = ConfigSyncStatus(
            enabled=enabled,
            status="disabled" if not enabled else "idle",
            source=source,
            target_path=self.target_path,
        )

    @property
    def last_status(self) -> ConfigSyncStatus:
        """Return the latest config sync status snapshot."""
        return self._last_status

    async def _fetch_from_url(self) -> str:
        if not self.source_url:
            raise ValueError("Config sync URL is empty")
        headers: dict[str, str] = {}
        if self.username or self.password:
            token = base64.b64encode(
                f"{self.username or ''}:{self.password or ''}".encode()
            ).decode("ascii")
            headers["Authorization"] = f"Basic {token}"
        timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT_SECONDS)
        async with self.client.session.get(
            self.source_url, headers=headers, timeout=timeout
        ) as resp:
            if resp.status >= 400:
                raise RcloneError(f"Config URL fetch failed with HTTP {resp.status}")
            return await resp.text()

    async def async_sync(self, *, force: bool = False) -> ConfigSyncStatus:
        """Pull `rclone.conf` from primary server and write atomically if changed."""
        if not self.enabled and not force:
            self._last_status = ConfigSyncStatus(
                enabled=False,
                status="disabled",
                source=self.source,
                target_path=self.target_path,
            )
            return self._last_status

        now_iso = datetime.now(UTC).isoformat()
        try:
            if self.source == CONFIG_SOURCE_URL:
                ini_text = await self._fetch_from_url()
            elif self.source == CONFIG_SOURCE_RC:
                dump = await self.client.async_rc_post("config/dump", {})
                ini_text = dump_dict_to_ini(dump)
            else:
                raise ValueError(f"Unsupported config sync source: {self.source}")

            if not ini_text.strip():
                raise RcloneError("Fetched rclone.conf content is empty")

            payload = ini_text.encode("utf-8")
            new_hash = hashlib.sha256(payload).hexdigest()
            target = Path(self.target_path)
            old_hash = await self.hass.async_add_executor_job(
                _read_existing_hash, target
            )
            remotes_count = count_ini_sections(ini_text)

            if old_hash != new_hash:
                await self.hass.async_add_executor_job(_write_atomic, target, payload)
                status_label = "updated"
                LOGGER.info(
                    "Updated rclone.conf at %s (%s remotes)",
                    self.target_path,
                    remotes_count,
                )
            else:
                status_label = "in_sync"

            self._last_status = ConfigSyncStatus(
                enabled=self.enabled,
                status=status_label,
                source=self.source,
                target_path=self.target_path,
                remotes_count=remotes_count,
                config_hash=new_hash[:12],
                last_sync=now_iso,
            )
        except (RcloneError, aiohttp.ClientError, OSError, ValueError) as exc:
            err_text = format_exception(exc)
            LOGGER.warning("rclone.conf sync failed: %s", err_text)
            self._last_status = ConfigSyncStatus(
                enabled=self.enabled,
                status="error",
                source=self.source,
                target_path=self.target_path,
                remotes_count=self._last_status.remotes_count,
                config_hash=self._last_status.config_hash,
                last_sync=now_iso,
                last_error=err_text,
            )
        return self._last_status
