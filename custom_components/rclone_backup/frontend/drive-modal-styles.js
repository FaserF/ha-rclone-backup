export const DRIVE_MODAL_STYLES = `
.modal-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.72);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 70;
  padding: 16px;
}
.modal {
  background: var(--card-background-color, #1f2937);
  color: var(--primary-text-color, #f3f4f6);
  border: 1px solid var(--divider-color, rgba(128,128,128,0.28));
  border-radius: 16px;
  width: 100%;
  max-width: 460px;
  max-height: 90vh;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  box-shadow: 0 20px 48px rgba(0,0,0,0.45);
}
.modal.preview-modal {
  max-width: 1060px;
  height: 88vh;
}
.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 18px;
  border-bottom: 1px solid var(--divider-color, rgba(128,128,128,0.2));
}
.modal-title {
  font-size: 15px;
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.modal-body {
  padding: 18px;
  overflow: auto;
  flex: 1;
}
.modal-body.preview-body {
  padding: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #0b0f17;
  position: relative;
}
.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  padding: 12px 18px;
  border-top: 1px solid var(--divider-color, rgba(128,128,128,0.2));
}
.input {
  width: 100%;
  padding: 10px 12px;
  border-radius: 8px;
  border: 1px solid var(--divider-color, rgba(128,128,128,0.32));
  background: var(--secondary-background-color, rgba(255,255,255,0.05));
  color: var(--primary-text-color, inherit);
  font-size: 14px;
}
.warning-box {
  padding: 10px 12px;
  border-radius: 10px;
  background: rgba(245, 158, 11, 0.14);
  border: 1px solid rgba(245, 158, 11, 0.45);
  color: #fbbf24;
  font-size: 13px;
  margin-bottom: 12px;
}
.folder-tree {
  border: 1px solid var(--divider-color, rgba(128,128,128,0.25));
  border-radius: 10px;
  max-height: 240px;
  overflow-y: auto;
  margin: 10px 0;
}
.folder-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  cursor: pointer;
  border-bottom: 1px solid var(--divider-color, rgba(128,128,128,0.12));
}
.folder-row:hover { background: var(--secondary-background-color, rgba(128,128,128,0.12)); }

.preview-img {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
  transition: transform 0.15s ease;
}
.preview-img.zoomed { max-width: none; max-height: none; cursor: zoom-out; }
.preview-frame { width: 100%; height: 100%; border: none; background: #fff; }
.preview-video { max-width: 100%; max-height: 100%; outline: none; }
.preview-text {
  width: 100%;
  height: 100%;
  margin: 0;
  padding: 18px;
  overflow: auto;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 13px;
  line-height: 1.5;
  color: #e5e7eb;
  white-space: pre-wrap;
  word-break: break-word;
}
.preview-nav {
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
  background: rgba(0,0,0,0.55);
  color: #fff;
  border: 1px solid rgba(255,255,255,0.25);
  border-radius: 999px;
  width: 40px;
  height: 40px;
  cursor: pointer;
  font-size: 18px;
}
.preview-nav.prev { left: 12px; }
.preview-nav.next { right: 12px; }

.cat-folder { color: #60a5fa; }
.cat-image { color: #f472b6; }
.cat-pdf { color: #f87171; }
.cat-video { color: #a78bfa; }
.cat-audio { color: #34d399; }
.cat-text { color: #fbbf24; }
.cat-archive { color: #fb923c; }
.cat-file { color: #9ca3af; }

.input:focus-visible,
.folder-row:focus-visible,
.preview-nav:focus-visible {
  outline: 2px solid var(--primary-color, #38bdf8);
  outline-offset: 2px;
}

@media (max-width: 820px) {
  .shell { grid-template-columns: 1fr; }
  .sidebar {
    position: fixed;
    left: 0;
    top: 0;
    bottom: 0;
    width: 260px;
    transform: translateX(-100%);
    transition: transform 0.2s ease;
    box-shadow: 4px 0 24px rgba(0,0,0,0.45);
  }
  .sidebar.open { transform: translateX(0); }
  .mobile-menu-btn { display: inline-flex; }
  .grid { grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); }
}
`;
