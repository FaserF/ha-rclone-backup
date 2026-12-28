<!-- readme:header-start -->
<!-- ha-marketplace:exclude-start -->
<p align="center">
  <img src="https://opengraph.githubassets.com/1/FaserF/ha-rclone-backup" alt="Rclone Backup Banner" width="100%">
</p>
<!-- ha-marketplace:exclude-end -->

# Rclone Backup

<!-- ha-marketplace:exclude-start -->
[![CI](https://img.shields.io/github/actions/workflow/status/FaserF/ha-rclone-backup/ci.yml?label=CI&style=flat-square)](https://github.com/FaserF/ha-rclone-backup/actions/workflows/ci.yml)
[![Downloads](https://img.shields.io/github/downloads/FaserF/ha-rclone-backup/latest/rclone_backup.zip?label=Downloads&style=flat-square)](https://github.com/FaserF/ha-rclone-backup/releases)
[![GitHub Release](https://img.shields.io/github/v/release/FaserF/ha-rclone-backup?style=flat-square)](https://github.com/FaserF/ha-rclone-backup/releases)
[![License](https://img.shields.io/github/license/FaserF/ha-rclone-backup?style=flat-square)](LICENSE)
[![Home Assistant Marketplace](https://img.shields.io/badge/HA-Marketplace-blue?style=flat-square)](https://my.home-assistant.io/redirect/marketplace_repository/?repository=FaserF/ha-rclone-backup&category=integration)
[![Add to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=rclone_backup)
[![Documentation](https://img.shields.io/badge/docs-Documentation-blue?style=flat-square)](https://faserf.github.io/ha-rclone-backup/)
<!-- ha-marketplace:exclude-end -->

Home Assistant Rclone WebDAV & RC Backup Agent + Storage Quota Sensors

## 🧭 Quick Links

[📖 Docs](https://faserf.github.io/ha-rclone-backup/) · [🚀 Quickstart](#-quickstart) · [📦 Installation](#-installation) · [🐛 Issues](https://github.com/FaserF/ha-rclone-backup/issues) · [🏠 All HA Projects](https://faserf.github.io/hassio-addons/store/) · [🤝 Contributing](#-contributing) · [❤️ Support](#-support-this-project) · [📄 License](#-license)
<!-- readme:header-end -->

<!-- readme:docs-start -->
## 📖 Website, Live Demo & Documentation

> Explore the documentation at **[https://faserf.github.io/ha-rclone-backup/](https://faserf.github.io/ha-rclone-backup/)** — configuration guides, usage examples, and troubleshooting.

[🛡️ Security](https://faserf.github.io/ha-rclone-backup/security/)
<!-- readme:docs-end -->

<!-- readme:auto-start -->

## 🏗️ Overview

Home Assistant Rclone WebDAV & RC Backup Agent + Storage Quota Sensors

- **Home Assistant Domain:** `rclone_backup` (`cloud_polling`)

## 📋 Prerequisites

- Home Assistant `2025.1.0+`
- HACS / Home Assistant Marketplace (recommended) or manual copy

## 🚀 Quickstart

1. Install via **Home Assistant Marketplace** or copy `custom_components/rclone_backup` into your HA `/config/custom_components/`.
2. Restart Home Assistant.
3. Go to **Settings → Devices & Services → Add Integration** and select **Rclone Backup**.

## ⚙️ Configuration

| Key | Scope | Type | Description |
| :--- | :--- | :--- | :--- |
| `name` | `config:user, config:reconfigure, config:hassio_confirm` | `string/auto` | Name |
| `url` | `config:user, config:reconfigure, config:hassio_confirm` | `string/auto` | Server URL |
| `username` | `config:user, config:reauth_confirm, config:reconfigure, config:hassio_confirm` | `string/auto` | Username |
| `password` | `config:user, config:reauth_confirm, config:reconfigure, config:hassio_confirm` | `string/auto` | Password |
| `backup_path` | `config:user, config:reconfigure, config:hassio_confirm` | `string/auto` | Backup Directory Path |
| `rc_enabled` | `config:user, config:reconfigure, config:hassio_confirm` | `string/auto` | Enable Rclone RC Quota & Version API |
| `rc_path` | `config:user, config:reconfigure, config:hassio_confirm` | `string/auto` | Rclone RC Path Prefix |
| `remote_name` | `config:user, config:reconfigure, config:hassio_confirm` | `string/auto` | Rclone Remote Name (optional) |
| `verify_ssl` | `config:user, config:reauth_confirm, config:reconfigure, config:hassio_confirm` | `string/auto` | Verify TLS Certificate |
| `privacy_accepted` | `config:privacy` | `string/auto` | I understand and accept this data processing |
| `sentinel_issues_opt_in` | `config:privacy` | `string/auto` | Optional: Share redacted error & diagnostic reports via HA Sentinel |
| `sentinel_analytics_opt_in` | `config:privacy` | `string/auto` | Optional: Share anonymous usage counters via HA Sentinel |
| `scan_interval` | `options:init` | `option` | Quota & Inventory Poll Interval (seconds) |
| `low_space_threshold` | `options:init` | `option` | Low Free Space Warning Threshold (%) |
| `folder_sync_enabled` | `options:init` | `option` | Enable Encrypted HA Folder Sync |
| `local_sync_path` | `options:init` | `option` | Local Home Assistant Folder Path |
| `remote_sync_path` | `options:init` | `option` | Remote Pool Subfolder Path |
| `sync_direction` | `options:init` | `option` | Folder Sync Direction |
| `client_encryption_enabled` | `options:init` | `option` | Enable Client-Side AES-GCM Encryption |
| `encryption_password` | `options:init` | `option` | Client-Side Encryption Password |
| `config_sync_enabled` | `options:init` | `option` | Enable Central rclone.conf Sync |
| `config_sync_source` | `options:init` | `option` | Config Sync Source |
| `config_sync_url` | `options:init` | `option` | Config Sync HTTPS/WebDAV URL (if source is URL) |
| `config_sync_username` | `options:init` | `option` | Config Sync Username (optional) |
| `config_sync_password` | `options:init` | `option` | Config Sync Password (optional) |
| `config_target_path` | `options:init` | `option` | Local rclone.conf Target Path |
| `stream_gateway_url` | `options:init` | `option` | NGINX Stream Gateway URL (auto-discovered) |
| `stream_gateway_transcode` | `options:init` | `option` | Prefer Live Transcode (/transcode) for Video Media Source |
| `panel_enabled` | `options:init` | `option` | Enable Cloud Drive Sidebar Panel |
| `panel_title` | `options:init` | `option` | Sidebar Panel Title |
| `panel_icon` | `options:init` | `option` | Sidebar Panel Icon |
| `trash_enabled` | `options:init` | `option` | Move Deleted Files to Soft-Trash Folder |
| `trash_path` | `options:init` | `option` | Soft-Trash Folder Path on Remote |
| `supervisor_mount_name` | `options:init` | `option` | Auto-Reload HA Supervisor Network Storage Mount Name (optional) |
| `auto_offload_integration_backups` | `options:init` | `option` | Auto-offload integration backups |
| `integration_backup_remote_path` | `options:init` | `option` | Integration backup remote path |
| `integration_backup_mode` | `options:init` | `option` | Integration backup offload mode |
| `integration_backup_local_keep` | `options:init` | `option` | Local backups to keep (smart_offload) |
| `integration_backup_remote_retention_days` | `options:init` | `option` | Remote backup retention (days) |

## 🔌 Services & Endpoints

**Home Assistant Services:** `rclone_backup.refresh`, `rclone_backup.sync_config`, `rclone_backup.sync_folder`, `rclone_backup.sync_integration_backups`, `rclone_backup.upload_backup_artifact`

## 🔌 Integrations & Protocols

| Integration | Protocol | Description |
| :--- | :--- | :--- |
| **Home Assistant Supervisor / Core** | `native` | Standardized `faserf-ha-templates` / `faserf-addon-sdk` lifecycle & repairs |

## 🛠️ Troubleshooting

- `cannot_connect`: Failed to connect to the Rclone endpoint
- `invalid_auth`: Invalid username or password
- `invalid_url`: Invalid URL format.
- `no_results`: No matching results found. Please adjust your search.
- `privacy_required`: Please confirm the data processing notice to continue.
- `timeout`: Connection timed out. Please try again.
- `unknown`: Unexpected error

<!-- readme:auto-end -->

<!-- readme:install-start -->
<!-- ha-marketplace:exclude-start -->
## 📦 Installation

### Home Assistant Marketplace (fka HACS) (Recommended)

1. Open **Home Assistant Marketplace** (or **HACS**) in Home Assistant.
2. Search for **ha-rclone-backup** (or add `https://github.com/FaserF/ha-rclone-backup` as a custom repository).
3. Download the integration and restart Home Assistant.
4. Add the integration via **Settings → Devices & Services → Add Integration** (`rclone_backup`).

> 💡 **Browse all FaserF Home Assistant integrations & add-ons:** [https://faserf.github.io/hassio-addons/store/](https://faserf.github.io/hassio-addons/store/)

<!-- ha-marketplace:exclude-end -->
<!-- readme:install-end -->

<!-- readme:ecosystem-start -->
## 🌐 FaserF Ecosystem

Part of the **FaserF Home Assistant Ecosystem** — discover more integrations and Supervisor apps in the **[Unified HA Store](https://faserf.github.io/hassio-addons/store/)**.

[Store Listing](https://faserf.github.io/hassio-addons/store/ha-rclone-backup/) · [Browse All HA Apps & Integrations](https://faserf.github.io/hassio-addons/store/) · [Optional: HA Sentinel Docs](https://faserf.github.io/ha-sentinel/)
<!-- readme:ecosystem-end -->

<!-- readme:support-start -->
## ❤️ Support This Project

> I maintain this project in my **free time** — bug hunting, new features, and testing on real hardware. Every donation helps keep open-source projects independent and 100% free.

<div align="center">

[![GitHub Sponsors](https://img.shields.io/badge/Sponsor%20on-GitHub-%23EA4AAA?style=for-the-badge&logo=github-sponsors&logoColor=white)](https://github.com/sponsors/FaserF)&nbsp;&nbsp;
[![PayPal](https://img.shields.io/badge/Donate%20via-PayPal-%2300457C?style=for-the-badge&logo=paypal&logoColor=white)](https://paypal.me/FaserF)

</div>

More sponsorship options: [https://github.com/sponsors/FaserF](https://github.com/sponsors/FaserF)
<!-- readme:support-end -->

<!-- readme:footer-start -->
## 🤝 Contributing

Contributions, issues, and feature requests are welcome via the [issues page](https://github.com/FaserF/ha-rclone-backup/issues).

## 📄 License

Distributed under the [MIT License](LICENSE).
<!-- readme:footer-end -->
