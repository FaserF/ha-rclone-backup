<!-- readme:header-start -->
<!-- ha-marketplace:exclude-start -->
<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=03a9f4&height=200&section=header&text=Rclone%20Backup&fontSize=44&fontColor=ffffff&fontAlignY=40&desc=Home%20Assistant%20Rclone%20WebDAV%20%26%20RC%20Backup%20Agent%20%2B%20Storage%20Quota%20Sensors&descAlignY=68&descSize=18" alt="Rclone Backup Banner" width="100%">
</p>
<!-- ha-marketplace:exclude-end -->

# Rclone Backup

<!-- ha-marketplace:exclude-start -->
[![CI](https://github.com/FaserF/ha-rclone-backup/actions/workflows/ci.yml/badge.svg)](https://github.com/FaserF/ha-rclone-backup/actions/workflows/ci.yml)
[![Downloads (Current release)](https://img.shields.io/github/downloads/FaserF/ha-rclone-backup/latest/rclone_backup.zip?label=Downloads%20(Current%20release)&style=flat-square)](https://github.com/FaserF/ha-rclone-backup/releases)
[![GitHub Release](https://img.shields.io/github/v/release/FaserF/ha-rclone-backup?style=flat-square)](https://github.com/FaserF/ha-rclone-backup/releases)
[![License](https://img.shields.io/github/license/FaserF/ha-rclone-backup.svg?style=flat-square)](LICENSE)
[![Home Assistant Marketplace (fka HACS)](https://img.shields.io/badge/HA-Marketplace-blue.svg?style=flat-square)](https://my.home-assistant.io/redirect/marketplace_repository/?repository=FaserF/ha-rclone-backup&category=integration)
[![Add to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=rclone_backup)
[![Documentation](https://img.shields.io/badge/docs-Astro_Starlight-blue.svg?style=flat-square)](https://faserf.github.io/ha-rclone-backup/)
<!-- ha-marketplace:exclude-end -->

Home Assistant Rclone WebDAV & RC Backup Agent + Storage Quota Sensors

## 🧭 Quick Links

| | | | |
| :--- | :--- | :--- | :--- |
| [📖 Docs](https://faserf.github.io/ha-rclone-backup/) | [✨ Features](#-features) | [📦 Installation](#-installation) | [🐛 Issues](https://github.com/FaserF/ha-rclone-backup/issues) |
| [🏠 All HA Projects](https://fabiseitz.de/ha) | [🤝 Contributing](#-contributing) | [❤️ Support](#-support-this-project) | [📄 License](#-license) |
<!-- readme:header-end -->

<!-- readme:docs-start -->
## 📖 Documentation & Guides

> Browse the interactive documentation UI at **[https://faserf.github.io/ha-rclone-backup/](https://faserf.github.io/ha-rclone-backup/)** — featuring full-text search, dark/light mode, configuration guides, and FAQ.

[🛡️ Security](https://faserf.github.io/ha-rclone-backup/security/)
<!-- readme:docs-end -->

<!-- readme:custom-start -->
Home Assistant custom integration providing a native **Backup Agent** backed by **Rclone WebDAV** with **Rclone RC JSON API** quota and health monitoring.

## Features

- **Home Assistant Backup Agent (`rclone_backup`):** Streaming upload (`on_progress`), metadata sidecar (`.metadata.json`), listing, streaming restore download, and deletion over authenticated WebDAV.
- **Encrypted Cloud Pool Compatibility:** Designed for `rclone serve webdav <remote>: --rc` (including `crypt` remotes such as `cloud_pool_crypt:`), automatically creating missing target subdirectories via `MKCOL`.
- **Storage Quota & Status Sensors:**
  - `sensor.<name>_pool_status`: Primary status (`connected`, `low_space`, `unavailable`) with rich attributes (`storage_total_bytes`, `storage_used_bytes`, `storage_free_bytes`, `storage_trashed_bytes`, `storage_free_percent`, `backups_count`, `backups_size_bytes`, `latest_backup_name`, `latest_backup_date`, `rclone_version`, `backup_path`).
  - `sensor.<name>_storage_capacity`, `storage_used`, `storage_free`, `storage_trashed`, `storage_free_percentage` (`DATA_SIZE` / `%` diagnostic sensors).
  - `sensor.<name>_backups_total_size` and `backups_count`.
  - `binary_sensor.<name>_connection` and `low_storage_space` + `button.<name>_refresh_status`.
- **Repairs & Diagnostics:** Automatic HA Repair issues for unreachable/auth failures and low remaining pool space, plus redacted diagnostics and `rclone_backup.refresh` service.
- **Encrypted HA Folder Sync (`/media/rclone`):** Pure-Python bidirectional/scheduled sync between a local Home Assistant folder (`/media`, `/share`, or `/config`) and a dedicated subfolder on your WebDAV/Google Drive pool, with optional client-side AES-256-GCM encryption and filename obfuscation.
- **Central `rclone.conf` Synchronization:** Pulls your `rclone.conf` from your primary server (e.g. Oracle VM via Rclone RC `/config/dump` or authenticated HTTPS/WebDAV URL), compares SHA-256 hashes, and writes atomically to `/share/rclone/rclone.conf`.
- **NGINX Stream Gateway Auto-Discovery & Media Source:** Automatically discovers the `hassio-addons/nginx` Stream Gateway via Home Assistant Supervisor (`hassio`) and exposes `media-source://rclone_backup` for zero-copy streaming and optional live transcoding.
- **Full Flow Coverage:** User config flow, Supervisor discovery flow, reauthentication flow, reconfiguration flow, and options flow (`scan_interval`, `low_space_threshold`, folder sync, config sync, stream gateway).

## Supported Targets

- Any Rclone instance launched with `rclone serve webdav <remote>: --user ... --pass ... --rc ...` (optionally reverse-proxied over TLS).
- Generic WebDAV servers (disable **Enable Rclone RC Quota & Version API** during setup to skip RC quota polling).

<!-- ha-marketplace:exclude-start -->
## Installation

### Home Assistant Marketplace (fka HACS) (Custom Repository)

1. Add `https://github.com/FaserF/ha-rclone-backup` as a custom integration repository in Home Assistant Marketplace (fka HACS).
2. Install **Rclone Backup** and restart Home Assistant.
3. Add **Rclone Backup** under **Settings -> Devices & Services -> Add Integration**.

### Manual

Copy `custom_components/rclone_backup` to `/config/custom_components/rclone_backup` and restart Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Configuration Parameters

| Parameter | Default | Description |
|---|---|---|
| `name` | `Rclone Backup` | Integration entry and device name. |
| `url` | — | Base HTTP/HTTPS URL serving WebDAV (and RC if enabled). |
| `username` / `password` | `""` | HTTP Basic Auth credentials. |
| `backup_path` | `/backups/homeassistant` | Subfolder in the WebDAV root where HA stores `.tar` and `.metadata.json` files. |
| `rc_enabled` | `true` | Poll Rclone RC `/operations/about` and `/core/version`. |
| `rc_path` | `/rc` | URL path prefix routed to Rclone RC. |
| `verify_ssl` | `true` | Validate TLS certificates. |
| `folder_sync_enabled` | `false` | Enable scheduled/bidirectional sync for a local HA folder. |
| `local_sync_path` | `/media/rclone` | Local HA folder (`/media/...`, `/share/...`, `/config/...`). |
| `remote_sync_path` | `/homeassistant/data` | Dedicated subfolder in the WebDAV pool for synced HA data. |
| `sync_direction` | `bidirectional` | `bidirectional`, `upload_only`, or `download_only`. |
| `client_encryption_enabled` | `false` | Encrypt files & filenames client-side with AES-256-GCM before upload. |
| `config_sync_enabled` | `false` | Enable central `rclone.conf` synchronization from the main server. |
| `config_sync_source` | `rc` | `rc` (Rclone RC `/config/dump`) or `url` (authenticated HTTPS/WebDAV URL). |
| `config_target_path` | `/share/rclone/rclone.conf` | Target path in HA (shared with the NGINX add-on). |
| `stream_gateway_url` | *(auto)* | Auto-discovered NGINX Stream Gateway URL (`http://<addon>:8097`). |

## Encrypted Folder Mapping: Recommended Use Cases

- **Camera & Frigate Recordings (`/media/rclone/cameras`):** Automatically back up and encrypt security snapshots or NVR clips off-site into a dedicated Google Drive pool folder.
- **Persistent HA Packages, Dashboards & Secrets Archive (`/share/rclone`):** Keep versioned copies of custom Lovelace dashboards, Node-RED flows, or ESPHome configs encrypted in the cloud independent of full HA snapshots.
- **Media Source & TTS Asset Sharing:** Sync audio announcements, custom sound effects, or media libraries into `/media/rclone` and play them directly via `media-source://rclone_backup` (or stream via the linked NGINX Stream Gateway).
- **Zero-Trust Unencrypted Remotes:** Enable **Client-Side AES-GCM Encryption** when pointing to a standard WebDAV/Nextcloud/GDrive remote that does not already have an Rclone `crypt` layer.

## Central `rclone.conf` Sync & NGINX Add-on Integration

1. Enable **Central `rclone.conf` Sync** in **Settings -> Devices & Services -> Rclone Backup -> Configure** (defaults to pulling `/config/dump` from your primary Oracle VM Rclone RC API and writing `/share/rclone/rclone.conf`).
2. Install/enable the **NGINX** add-on with `stream_gateway.enabled: true` and `rclone_config: /share/rclone/rclone.conf`.
3. Supervisor Auto-Discovery automatically links the NGINX Stream Gateway (`:8097` and optional `/transcode`) to **Rclone Backup**, exposing `sensor.<name>_nginx_stream_gateway` and `media-source://rclone_backup`.
4. Trigger manual syncs anytime via `button.<name>_sync_folder_now`, `button.<name>_sync_config_now`, or services `rclone_backup.sync_folder` and `rclone_backup.sync_config`.

## Data Updates & Retention

- Coordinator polls every `300s` (configurable via Options: `60–3600s`).
- Low-space repair issue triggers below `10%` free pool space (configurable: `0–50%`, `0` disables).
- Backup retention is managed directly by Home Assistant's built-in Backup Scheduler.

## Cloud Drive Web UI & Soft-Trash

- **Native Sidebar Panel (`Cloud Drive`)**: Enabled by default (`panel_enabled: true`, `panel_title`, `panel_icon` configurable via Integration Options) for Home Assistant administrators (`require_admin=True`).
- **Full Remote Browser**: Browse folders and files across the entire configured remote, search recursively (Rclone RC with WebDAV fallback), upload via file picker or drag-and-drop, create folders, rename/move items, multi-select bulk download/delete, and preview images, PDFs, videos, audio, and text/code inline via short-lived signed URLs.
- **Soft-Trash & `backup_path` Guard**: Deleted items move to `trash_path` (`/.trash` by default when `trash_enabled: true`) with `.meta/<id>.json` restore metadata so they can be restored or permanently purged later. Deleting or moving items inside `backup_path` requires explicit confirmation in the UI/API.
- **Supervisor Network Storage Auto-Reload**: Set `supervisor_mount_name` in Integration Options to automatically reload an HA Supervisor CIFS/NFS network storage mount (e.g. a mount backed by an external FUSE/SMB bridge) on Home Assistant startup when available.

## Troubleshooting

- **Auth failure (`invalid_auth`):** Reauthenticate cleanly via the Repair / Integration Reauth flow.
- **Generic WebDAV without RC:** Uncheck **Enable Rclone RC Quota & Version API** or verify your reverse proxy forwards `/rc/` to `rclone --rc-addr`.
- **Known Limitations:** Rclone RC storage quota metrics require Rclone `serve webdav ... --rc`. Remote listing reads `.metadata.json` sidecar files created by Home Assistant.

## Removal

1. Delete the **Rclone Backup** entry under **Settings -> Devices & Services**.
2. Uninstall via Home Assistant Marketplace (fka HACS) or delete `/config/custom_components/rclone_backup` and restart Home Assistant.
<!-- readme:custom-end -->

<!-- readme:install-start -->
<!-- ha-marketplace:exclude-start -->
## 📦 Installation

### Home Assistant Marketplace (fka HACS) (Recommended)

1. Open **Home Assistant Marketplace** (or **HACS**) in Home Assistant.
2. Search for **ha-rclone-backup** (or add `https://github.com/FaserF/ha-rclone-backup` as a custom repository).
3. Download the integration and restart Home Assistant.
4. Add the integration via **Settings → Devices & Services → Add Integration** (`rclone_backup`).

> 💡 **Browse all FaserF Home Assistant integrations & add-ons:** [https://fabiseitz.de/ha](https://fabiseitz.de/ha)

<!-- ha-marketplace:exclude-end -->
<!-- readme:install-end -->

<!-- readme:support-start -->
## ❤️ Support This Project

> I maintain this project in my **free time** — bug hunting, new features, and testing on real hardware. Every donation helps keep open-source projects independent and 100% free.

<div align="center">

[![GitHub Sponsors](https://img.shields.io/badge/Sponsor%20on-GitHub-%23EA4AAA?style=for-the-badge&logo=github-sponsors&logoColor=white)](https://github.com/sponsors/FaserF)&nbsp;&nbsp;
[![PayPal](https://img.shields.io/badge/Donate%20via-PayPal-%2300457C?style=for-the-badge&logo=paypal&logoColor=white)](https://paypal.me/FaserF)

</div>

More sponsorship options: [https://fabiseitz.de/sponsor.html](https://fabiseitz.de/sponsor.html)
<!-- readme:support-end -->

<!-- readme:footer-start -->
## 🤖 Autonomous Agent Commands

Interact with `faserf-hermes-agent[bot]` in issues and pull requests:

- `@faserf-hermes-agent review` — Request an on-demand automated code review.
- `@faserf-hermes-agent resolve` — Request autonomous investigation and bugfix PR generation.
- `@faserf-hermes-agent help` — Display supported commands and capabilities.

## 🤝 Contributing

Contributions, issues, and feature requests are welcome via the [issues page](https://github.com/FaserF/ha-rclone-backup/issues).

## 📄 License

Distributed under the [MIT License](LICENSE).
<!-- readme:footer-end -->
