"""Integration backup artifact upload, verification, and Rclone offload helpers."""

from __future__ import annotations

import hashlib
import json
import logging
import time
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .api import RcloneApiClient, RcloneError, _normalize_subpath
from .const import (
    CONF_CLIENT_ENCRYPTION_ENABLED,
    CONF_ENCRYPTION_PASSWORD,
    DATA_COORDINATOR_MAP,
    DEFAULT_CLIENT_ENCRYPTION_ENABLED,
    DEFAULT_INTEGRATION_BACKUP_LOCAL_KEEP,
    DEFAULT_INTEGRATION_BACKUP_MODE,
    DEFAULT_INTEGRATION_BACKUP_REMOTE_PATH,
    DEFAULT_INTEGRATION_BACKUP_REMOTE_RETENTION_DAYS,
    DOMAIN,
    INTEGRATION_BACKUP_MODE_FULL_OFFLOAD,
    INTEGRATION_BACKUP_MODE_SMART_OFFLOAD,
    INTEGRATION_BACKUP_MODES,
)
from .crypto import encrypt_bytes
from .webdav_xml import parse_propfind_files

_LOGGER = logging.getLogger(__name__)
_UPLOADED_KEYS_KEY = f"{DOMAIN}.uploaded_artifact_keys"
_ALLOWED_BACKUP_ROOTS = ("backups", ".faserf_update")
_BLOCKED_SECRET_NAMES = frozenset(
    {"secrets.yaml", "secrets.yml", "secrets.fake.yaml", ".env", "rclone.conf"}
)
_BLOCKED_SECRET_SUFFIXES = (".env", ".pem", ".key", ".p12", ".pfx", ".tmp", ".metadata.json")
_CHUNK_SIZE = 256 * 1024


def _is_blocked_artifact(path: Path) -> bool:
    """Return True for filenames that must never be auto-offloaded as integration backups."""
    low = path.name.lower()
    if low in _BLOCKED_SECRET_NAMES or low.startswith(("id_rsa", "id_ed25519", "secrets.")):
        return True
    return low.endswith(_BLOCKED_SECRET_SUFFIXES)


def _resolve_coordinator(hass: HomeAssistant, entry_id: str | None = None) -> Any:
    coordinators = hass.data.get(DATA_COORDINATOR_MAP, {})
    if entry_id:
        coord = coordinators.get(entry_id)
        if coord is None:
            raise HomeAssistantError(f"Rclone config entry '{entry_id}' not loaded")
        return coord
    if not coordinators:
        raise HomeAssistantError("No Rclone Backup config entry is loaded")
    return next(iter(coordinators.values()))


def _validate_artifact_path(hass: HomeAssistant, raw_path: str) -> Path:
    """Ensure artifact path resides inside <config_dir>/{backups,.faserf_update}."""
    cfg_dir = Path(str(hass.config.config_dir)).resolve()
    candidate = Path(raw_path).resolve()
    allowed_roots = [(cfg_dir / root).resolve() for root in _ALLOWED_BACKUP_ROOTS]
    if not any(candidate.is_relative_to(root) for root in allowed_roots):
        raise HomeAssistantError(
            f"Refusing to upload path outside HA backup directories: {raw_path}"
        )
    if not candidate.is_file():
        raise HomeAssistantError(f"Backup artifact not found: {raw_path}")
    if _is_blocked_artifact(candidate):
        raise HomeAssistantError(
            f"Refusing to upload sensitive/blocked file as backup artifact: {candidate.name}"
        )
    return candidate


def _sanitize_segment(value: str, fallback: str = "integration") -> str:
    cleaned = "".join(
        ch if (ch.isalnum() or ch in "._-") else "_" for ch in str(value or "").strip()
    ).strip("._-")
    return cleaned[:80] or fallback


async def _ensure_remote_dir(client: RcloneApiClient, remote_dir: str) -> None:
    """Recursively ensure WebDAV directory hierarchy exists (PROPFIND first, then MKCOL)."""
    clean = _normalize_subpath(remote_dir)
    if clean == "/":
        return
    parts = [p for p in clean.split("/") if p]
    current = ""
    for part in parts:
        current += f"/{part}"
        url = f"{client._base_url}{quote(current, safe='/')}/"
        probe, _, _ = await client.async_request_raw(
            "PROPFIND", url, headers={"Depth": "0"}
        )
        if probe in (200, 207):
            continue
        status, _, _ = await client.async_request_raw("MKCOL", url)
        if status in (200, 201, 204, 301, 405):
            continue
        if status == 423:
            recheck, _, _ = await client.async_request_raw(
                "PROPFIND", url, headers={"Depth": "0"}
            )
            if recheck in (200, 207):
                continue
        raise RcloneError(f"MKCOL {current} failed with HTTP {status}")


async def _list_remote_dir(client: RcloneApiClient, remote_dir: str) -> dict[str, int]:
    """List files inside an arbitrary WebDAV folder via PROPFIND Depth: 1."""
    clean = _normalize_subpath(remote_dir)
    url = f"{client._base_url}{quote(clean, safe='/')}/"
    status, _, body = await client.async_request_raw(
        "PROPFIND", url, headers={"Depth": "1"}
    )
    if status == 404:
        return {}
    if status not in (200, 207):
        raise RcloneError(f"PROPFIND {clean} failed with HTTP {status}")
    return parse_propfind_files(body, clean)


async def _bytes_stream(payload: bytes) -> AsyncIterator[bytes]:
    for i in range(0, len(payload), _CHUNK_SIZE):
        yield payload[i : i + _CHUNK_SIZE]


async def _open_bytes_stream(payload: bytes) -> AsyncIterator[bytes]:
    """Coroutine factory returning an async byte stream (matches webdav_stream contract)."""
    return _bytes_stream(payload)


def _prune_local_dir(
    domain_dir: Path, mode: str, keep_count: int, uploaded_file: Path
) -> list[str]:
    """Apply mirror / smart_offload / full_offload policy to local backup folder."""
    if mode == INTEGRATION_BACKUP_MODE_FULL_OFFLOAD:
        try:
            uploaded_file.unlink(missing_ok=True)
            return [uploaded_file.name]
        except OSError as err:
            _LOGGER.debug("Failed deleting offloaded file %s: %s", uploaded_file, err)
            return []
    if mode != INTEGRATION_BACKUP_MODE_SMART_OFFLOAD or not domain_dir.is_dir():
        return []
    keep = max(0, int(keep_count))
    files = sorted(
        (p for p in domain_dir.iterdir() if p.is_file() and not p.name.endswith(".tmp")),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    removed: list[str] = []
    for old_file in files[keep:]:
        try:
            old_file.unlink(missing_ok=True)
            removed.append(old_file.name)
        except OSError as err:
            _LOGGER.debug("Failed pruning local backup %s: %s", old_file, err)
    return removed


async def _prune_remote_dir(
    client: RcloneApiClient,
    remote_dir: str,
    retention_days: int,
    *,
    keep_latest: int = 1,
) -> list[str]:
    """Best-effort retention pruning for timestamped remote integration backups."""
    if retention_days <= 0:
        return []
    files = await _list_remote_dir(client, remote_dir)
    candidates = sorted(
        name for name in files if not name.endswith(".metadata.json")
    )
    cutoff_ts = time.time() - (retention_days * 86400)
    removed: list[str] = []
    if len(candidates) <= keep_latest:
        return []
    for name in candidates[: len(candidates) - keep_latest]:
        ts_match = _extract_filename_timestamp(name)
        if ts_match is None or ts_match >= cutoff_ts:
            continue
        url = f"{client._base_url}{quote(f'{remote_dir.rstrip('/')}/{name}', safe='/')}"
        status, _, _ = await client.async_request_raw("DELETE", url)
        if status in (200, 202, 204):
            removed.append(name)
            meta_url = f"{url}.metadata.json"
            await client.async_request_raw("DELETE", meta_url)
    return removed


def _extract_filename_timestamp(filename: str) -> float | None:
    import re

    match = re.search(r"(\d{8}-\d{6})", filename)
    if not match:
        return None
    try:
        dt = datetime.strptime(match.group(1), "%Y%m%d-%H%M%S").replace(tzinfo=UTC)
        return dt.timestamp()
    except ValueError:
        return None


async def async_upload_backup_artifact(
    hass: HomeAssistant,
    *,
    file_path: str,
    domain: str,
    entry_id: str | None = None,
    remote_subpath: str = DEFAULT_INTEGRATION_BACKUP_REMOTE_PATH,
    mode: str = DEFAULT_INTEGRATION_BACKUP_MODE,
    local_keep_count: int = DEFAULT_INTEGRATION_BACKUP_LOCAL_KEEP,
    remote_retention_days: int = DEFAULT_INTEGRATION_BACKUP_REMOTE_RETENTION_DAYS,
    sha256: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Upload a local integration backup artifact to Rclone and apply offload policy."""
    safe_domain = _sanitize_segment(domain)
    norm_mode = mode if mode in INTEGRATION_BACKUP_MODES else DEFAULT_INTEGRATION_BACKUP_MODE
    coord = _resolve_coordinator(hass, entry_id)
    artifact = _validate_artifact_path(hass, file_path)

    raw_bytes = await hass.async_add_executor_job(artifact.read_bytes)
    computed_sha = hashlib.sha256(raw_bytes).hexdigest()
    if sha256 and sha256.lower() != computed_sha.lower():
        raise HomeAssistantError(
            f"SHA-256 mismatch for {artifact.name}: expected {sha256}, got {computed_sha}"
        )

    opts = coord.config_entry.options
    encrypt = bool(opts.get(CONF_CLIENT_ENCRYPTION_ENABLED, DEFAULT_CLIENT_ENCRYPTION_ENABLED))
    enc_pw = str(opts.get(CONF_ENCRYPTION_PASSWORD) or "")
    upload_name = f"{artifact.name}.enc" if (encrypt and enc_pw) else artifact.name
    payload = encrypt_bytes(raw_bytes, enc_pw) if (encrypt and enc_pw) else raw_bytes

    remote_dir = _normalize_subpath(f"{remote_subpath.rstrip('/')}/{safe_domain}")
    remote_path = f"{remote_dir}/{upload_name}"
    client: RcloneApiClient = coord.client

    await _ensure_remote_dir(client, remote_dir)
    await client.async_upload_path_stream(
        remote_path, lambda: _open_bytes_stream(payload), max_attempts=2
    )
    meta_body = json.dumps(
        {
            "domain": safe_domain,
            "filename": artifact.name,
            "uploaded_name": upload_name,
            "size_bytes": len(raw_bytes),
            "sha256": computed_sha,
            "encrypted": bool(encrypt and enc_pw),
            "uploaded_at": datetime.now(UTC).isoformat(),
            "metadata": dict(metadata or {}),
        }
    ).encode("utf-8")
    await client.async_upload_path_stream(
        f"{remote_path}.metadata.json",
        lambda: _open_bytes_stream(meta_body),
        content_type="application/json",
    )

    remote_files = await _list_remote_dir(client, remote_dir)
    verified = upload_name in remote_files
    if not verified:
        raise HomeAssistantError(f"Upload verification failed for {remote_path}")

    uploaded_keys: set[str] = hass.data.setdefault(_UPLOADED_KEYS_KEY, set())
    uploaded_keys.add(f"{safe_domain}:{artifact.name}:{computed_sha[:12]}")

    local_pruned = await hass.async_add_executor_job(
        _prune_local_dir,
        artifact.parent,
        norm_mode,
        local_keep_count,
        artifact,
    )
    remote_pruned = await _prune_remote_dir(
        client, remote_dir, int(remote_retention_days), keep_latest=1
    )

    return {
        "uploaded": True,
        "verified": verified,
        "domain": safe_domain,
        "filename": artifact.name,
        "remote_path": remote_path,
        "encrypted": bool(encrypt and enc_pw),
        "size_bytes": len(raw_bytes),
        "sha256": computed_sha,
        "mode": norm_mode,
        "local_pruned": local_pruned,
        "remote_pruned": remote_pruned,
    }


async def async_sync_integration_backups(
    hass: HomeAssistant,
    *,
    domains: list[str] | None = None,
    entry_id: str | None = None,
    remote_subpath: str = DEFAULT_INTEGRATION_BACKUP_REMOTE_PATH,
    mode: str = DEFAULT_INTEGRATION_BACKUP_MODE,
    local_keep_count: int = DEFAULT_INTEGRATION_BACKUP_LOCAL_KEEP,
    remote_retention_days: int = DEFAULT_INTEGRATION_BACKUP_REMOTE_RETENTION_DAYS,
) -> dict[str, Any]:
    """Scan /config/backups/<domain>/ and offload any un-synced backup artifacts."""
    cfg_dir = Path(str(hass.config.config_dir))
    backups_root = cfg_dir / "backups"
    if not backups_root.is_dir():
        return {"uploaded_count": 0, "skipped_count": 0, "items": []}
    coord = _resolve_coordinator(hass, entry_id)
    allowed = {d.strip() for d in domains if d.strip()} if domains else None
    uploaded: list[dict[str, Any]] = []
    skipped = 0
    errors: list[str] = []

    def _scan() -> list[tuple[str, Path]]:
        found: list[tuple[str, Path]] = []
        for sub in sorted(backups_root.iterdir()):
            if not sub.is_dir() or sub.name.startswith("pre_overhaul"):
                continue
            if allowed and sub.name not in allowed:
                continue
            for item in sorted(sub.iterdir()):
                if item.is_file() and not _is_blocked_artifact(item):
                    found.append((sub.name, item))
        return found

    entries = await hass.async_add_executor_job(_scan)
    remote_cache: dict[str, dict[str, int]] = {}
    for dom, fpath in entries:
        if not fpath.is_file():
            skipped += 1
            continue
        remote_dir = _normalize_subpath(f"{remote_subpath.rstrip('/')}/{_sanitize_segment(dom)}")
        if remote_dir not in remote_cache:
            try:
                remote_cache[remote_dir] = await _list_remote_dir(coord.client, remote_dir)
            except RcloneError:
                remote_cache[remote_dir] = {}
        existing = remote_cache[remote_dir]
        if fpath.name in existing or f"{fpath.name}.enc" in existing:
            skipped += 1
            continue
        try:
            res = await async_upload_backup_artifact(
                hass,
                file_path=str(fpath),
                domain=dom,
                entry_id=entry_id,
                remote_subpath=remote_subpath,
                mode=mode,
                local_keep_count=local_keep_count,
                remote_retention_days=remote_retention_days,
            )
            uploaded.append(res)
            remote_cache[remote_dir][fpath.name] = res["size_bytes"]
        except (HomeAssistantError, RcloneError) as err:
            errors.append(f"{dom}/{fpath.name}: {err}")

    return {
        "uploaded_count": len(uploaded),
        "skipped_count": skipped,
        "errors": errors,
        "items": uploaded,
    }
