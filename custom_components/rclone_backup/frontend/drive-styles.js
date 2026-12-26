import { DRIVE_MODAL_STYLES } from "./drive-modal-styles.js";

export const DRIVE_STYLES = `
:host {
  display: block;
  height: 100%;
  background: var(--primary-background-color, #111827);
  color: var(--primary-text-color, #f3f4f6);
  font-family: var(--paper-font-body1_-_font-family, Roboto, system-ui, -apple-system, sans-serif);
  box-sizing: border-box;
}
*, *::before, *::after { box-sizing: inherit; }

.shell {
  display: grid;
  grid-template-columns: 260px 1fr;
  height: 100%;
  min-height: 100vh;
  position: relative;
}

.sidebar {
  background: var(--card-background-color, #1f2937);
  border-right: 1px solid var(--divider-color, rgba(128,128,128,0.22));
  display: flex;
  flex-direction: column;
  padding: 16px 12px;
  gap: 12px;
  overflow-y: auto;
  z-index: 20;
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 18px;
  font-weight: 600;
  padding: 4px 8px;
}

.brand-icon {
  width: 28px;
  height: 28px;
  color: var(--primary-color, #03a9f4);
  flex-shrink: 0;
}

.entry-select {
  width: 100%;
  padding: 8px 10px;
  border-radius: 8px;
  border: 1px solid var(--divider-color, rgba(128,128,128,0.3));
  background: var(--secondary-background-color, rgba(255,255,255,0.05));
  color: var(--primary-text-color, inherit);
  font-size: 13px;
}

.cta-group {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  border: 1px solid var(--divider-color, rgba(128,128,128,0.28));
  background: var(--card-background-color, rgba(255,255,255,0.04));
  color: var(--primary-text-color, inherit);
  border-radius: 10px;
  padding: 8px 12px;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: background 0.15s ease, border-color 0.15s ease;
}
.btn:hover:not(:disabled) {
  background: var(--secondary-background-color, rgba(128,128,128,0.14));
}
.btn:disabled { opacity: 0.45; cursor: not-allowed; }
.btn-primary {
  background: var(--primary-color, #0277bd);
  border-color: var(--primary-color, #0277bd);
  color: var(--text-primary-color, #fff);
}
.btn-primary:hover:not(:disabled) { filter: brightness(1.08); background: var(--primary-color, #0277bd); }
.btn-danger {
  background: var(--error-color, #c62828);
  border-color: var(--error-color, #c62828);
  color: #fff;
}
.btn-icon {
  padding: 7px 9px;
}

.nav-section {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.nav-label {
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--secondary-text-color, #9ca3af);
  padding: 8px 10px 4px;
}
.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 12px;
  border-radius: 20px;
  border: none;
  background: transparent;
  color: var(--primary-text-color, inherit);
  font-size: 14px;
  cursor: pointer;
  text-align: left;
  width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.nav-item:hover { background: var(--secondary-background-color, rgba(128,128,128,0.12)); }
.nav-item.active {
  background: color-mix(in srgb, var(--primary-color, #03a9f4) 18%, transparent);
  color: var(--primary-color, #03a9f4);
  font-weight: 600;
}
.nav-item svg { width: 18px; height: 18px; flex-shrink: 0; }
.nav-item span { overflow: hidden; text-overflow: ellipsis; }

.quota-box {
  margin-top: auto;
  padding: 12px;
  border-radius: 12px;
  background: var(--secondary-background-color, rgba(128,128,128,0.08));
  border: 1px solid var(--divider-color, rgba(128,128,128,0.18));
  font-size: 12px;
}
.quota-bar {
  height: 6px;
  border-radius: 999px;
  background: rgba(128,128,128,0.25);
  overflow: hidden;
  margin: 8px 0 6px;
}
.quota-fill {
  height: 100%;
  background: var(--primary-color, #03a9f4);
  border-radius: 999px;
}
.quota-meta { color: var(--secondary-text-color, #9ca3af); }

.main {
  display: flex;
  flex-direction: column;
  min-width: 0;
  height: 100%;
  position: relative;
}

.topbar {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 18px;
  border-bottom: 1px solid var(--divider-color, rgba(128,128,128,0.22));
  background: var(--card-background-color, #1f2937);
  flex-wrap: wrap;
}

.mobile-menu-btn { display: none; }

.search-wrap {
  flex: 1;
  min-width: 200px;
  max-width: 480px;
  position: relative;
  display: flex;
  align-items: center;
}
.search-wrap svg {
  position: absolute;
  left: 12px;
  width: 16px;
  height: 16px;
  color: var(--secondary-text-color, #9ca3af);
  pointer-events: none;
}
.search-input {
  width: 100%;
  padding: 8px 32px 8px 36px;
  border-radius: 20px;
  border: 1px solid var(--divider-color, rgba(128,128,128,0.28));
  background: var(--secondary-background-color, rgba(255,255,255,0.06));
  color: var(--primary-text-color, inherit);
  font-size: 14px;
}
.search-clear {
  position: absolute;
  right: 8px;
  border: none;
  background: transparent;
  color: var(--secondary-text-color, #9ca3af);
  cursor: pointer;
  font-size: 16px;
  line-height: 1;
}

.toolbar-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-left: auto;
}
.sort-select {
  padding: 7px 10px;
  border-radius: 8px;
  border: 1px solid var(--divider-color, rgba(128,128,128,0.28));
  background: var(--secondary-background-color, rgba(255,255,255,0.05));
  color: var(--primary-text-color, inherit);
  font-size: 13px;
}

.subbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 18px;
  border-bottom: 1px solid var(--divider-color, rgba(128,128,128,0.16));
  flex-wrap: wrap;
}

.breadcrumbs {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-wrap: wrap;
  font-size: 14px;
}
.crumb {
  border: none;
  background: transparent;
  color: var(--primary-text-color, inherit);
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 6px;
  font-size: 14px;
}
.crumb:hover { background: var(--secondary-background-color, rgba(128,128,128,0.14)); }
.crumb.current { font-weight: 600; }
.crumb-sep { color: var(--secondary-text-color, #9ca3af); }

.bulk-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border-radius: 10px;
  background: color-mix(in srgb, var(--primary-color, #03a9f4) 14%, transparent);
  font-size: 13px;
}

.content {
  flex: 1;
  overflow-y: auto;
  padding: 18px;
  position: relative;
}

.drop-overlay {
  position: fixed;
  inset: 0;
  background: color-mix(in srgb, var(--primary-color, #03a9f4) 18%, rgba(0,0,0,0.55));
  border: 3px dashed var(--primary-color, #03a9f4);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 60;
  pointer-events: none;
  font-size: 20px;
  font-weight: 600;
  color: #fff;
}

.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(185px, 1fr));
  gap: 14px;
}

.card {
  background: var(--card-background-color, #1f2937);
  border: 1px solid var(--divider-color, rgba(128,128,128,0.2));
  border-radius: 14px;
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  cursor: pointer;
  position: relative;
  transition: transform 0.12s ease, border-color 0.12s ease, box-shadow 0.12s ease;
}
.card:hover {
  border-color: var(--primary-color, #03a9f4);
  box-shadow: 0 4px 16px rgba(0,0,0,0.16);
}
.card.selected {
  border-color: var(--primary-color, #03a9f4);
  background: color-mix(in srgb, var(--primary-color, #03a9f4) 12%, var(--card-background-color, #1f2937));
}

.card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.card-thumb {
  height: 112px;
  border-radius: 10px;
  background: var(--secondary-background-color, rgba(128,128,128,0.09));
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}
.card-thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.card-thumb svg { width: 42px; height: 42px; }
.card-name {
  font-size: 13px;
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.card-meta {
  font-size: 11px;
  color: var(--secondary-text-color, #9ca3af);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 10px;
  font-weight: 600;
  padding: 2px 6px;
  border-radius: 999px;
  background: rgba(245, 158, 11, 0.2);
  color: #fcd34d;
}

.table {
  width: 100%;
  border-collapse: collapse;
  background: var(--card-background-color, #1f2937);
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid var(--divider-color, rgba(128,128,128,0.2));
}
.table th, .table td {
  padding: 10px 12px;
  text-align: left;
  border-bottom: 1px solid var(--divider-color, rgba(128,128,128,0.14));
  font-size: 13px;
}
.table th {
  color: var(--secondary-text-color, #9ca3af);
  font-weight: 600;
  font-size: 12px;
}
.table tr:hover td { background: var(--secondary-background-color, rgba(128,128,128,0.08)); }
.table tr.selected td {
  background: color-mix(in srgb, var(--primary-color, #03a9f4) 12%, transparent);
}
.row-name {
  display: flex;
  align-items: center;
  gap: 10px;
  cursor: pointer;
}
.row-name svg { width: 20px; height: 20px; flex-shrink: 0; }
.row-actions {
  display: flex;
  gap: 6px;
  justify-content: flex-end;
}

.empty {
  text-align: center;
  padding: 56px 20px;
  color: var(--secondary-text-color, #9ca3af);
}

.status-banner {
  margin: 12px 18px 0;
  padding: 10px 14px;
  border-radius: 10px;
  background: rgba(219, 68, 55, 0.14);
  border: 1px solid rgba(219, 68, 55, 0.4);
  color: var(--error-color, #f87171);
  font-size: 13px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.upload-queue {
  position: fixed;
  right: 18px;
  bottom: 18px;
  width: 320px;
  max-width: calc(100vw - 36px);
  background: var(--card-background-color, #1f2937);
  border: 1px solid var(--divider-color, rgba(128,128,128,0.28));
  border-radius: 14px;
  box-shadow: 0 12px 32px rgba(0,0,0,0.35);
  z-index: 40;
  overflow: hidden;
}
.upload-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 14px;
  background: var(--secondary-background-color, rgba(128,128,128,0.12));
  font-size: 13px;
  font-weight: 600;
}
.upload-list {
  max-height: 220px;
  overflow-y: auto;
  padding: 8px 14px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.upload-item { font-size: 12px; }
.upload-item-row { display: flex; justify-content: space-between; gap: 8px; margin-bottom: 4px; }
.upload-item-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.prog { height: 4px; border-radius: 999px; background: rgba(128,128,128,0.25); overflow: hidden; }
.prog > div { height: 100%; background: var(--primary-color, #03a9f4); }
.btn:focus-visible,
.nav-item:focus-visible,
.crumb:focus-visible,
.search-input:focus-visible,
.search-clear:focus-visible,
.sort-select:focus-visible,
.entry-select:focus-visible,
.card:focus-visible {
  outline: 2px solid var(--primary-color, #38bdf8);
  outline-offset: 2px;
}

@media (prefers-reduced-motion: reduce) {
  .btn,
  .card,
  .preview-img,
  .sidebar {
    transition: none !important;
    animation: none !important;
  }
}

${DRIVE_MODAL_STYLES}`;
