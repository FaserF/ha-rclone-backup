import { DRIVE_STYLES } from "./drive-styles.js";
import { el } from "./drive-icons.js";
import { appendDriveHeader } from "./drive-topbar.js";
import { openDeleteDialog } from "./drive-dialogs.js";
import { handleDelete, handleMove, handleNewFolder, handleRename } from "./drive-actions.js";
import { openPreviewModal } from "./drive-preview-modal.js";
import { bindDropZone, renderUploadQueue, uploadSingleFile } from "./drive-upload.js";
import {
  renderDriveContent,
  renderSidebar,
  renderTrashContent,
} from "./drive-renderer.js";

class RcloneDrivePanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._entries = [];
    this._entryId = null;
    this._currentPath = "/";
    this._inTrash = false;
    this._searchQuery = "";
    this._items = [];
    this._rootFolders = [];
    this._trashItems = [];
    this._breadcrumbs = [{ name: "My Drive", path: "/" }];
    this._selected = new Set();
    this._viewMode = localStorage.getItem("rclone_drive_view") || "grid";
    this._sortBy = "name";
    this._sortAsc = true;
    this._loading = false;
    this._error = "";
    this._uploads = [];
    this._sidebarOpen = false;
    this._initialized = false;
    this._signedCache = new Map();
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._initialized && hass) {
      this._initialized = true;
      this._render();
      this._loadEntries();
    }
  }

  async _apiFetch(url, options = {}) {
    const resp = await this._hass.fetchWithAuth(url, options);
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) throw new Error(data.error || `HTTP ${resp.status}`);
    return data;
  }

  _currentEntry() {
    return this._entries.find((e) => e.entry_id === this._entryId) || null;
  }

  async _loadEntries() {
    try {
      const data = await this._apiFetch("/api/rclone_backup/entries");
      this._entries = data.entries || [];
      if (this._entries.length && !this._entryId) {
        this._entryId = this._entries[0].entry_id;
      }
      if (this._entryId) {
        await this._loadDirectory("/");
      } else {
        this._render();
      }
    } catch (err) {
      this._error = err.message;
      this._render();
    }
  }

  async _loadDirectory(path) {
    if (!this._entryId) return;
    this._inTrash = false;
    this._searchQuery = "";
    this._currentPath = path;
    this._selected.clear();
    this._loading = true;
    this._error = "";
    this._render();
    try {
      const data = await this._apiFetch(
        `/api/rclone_backup/${this._entryId}/list?path=${encodeURIComponent(path)}`
      );
      this._items = data.items || [];
      this._breadcrumbs = data.breadcrumbs || [{ name: "My Drive", path: "/" }];
      if (path === "/") this._rootFolders = this._items.filter((i) => i.is_dir);
      const entry = this._currentEntry();
      if (entry && data.quota) entry.quota = data.quota;
    } catch (err) {
      this._error = err.message;
    } finally {
      this._loading = false;
      this._render();
    }
  }

  async _loadTrash() {
    if (!this._entryId) return;
    this._inTrash = true;
    this._searchQuery = "";
    this._selected.clear();
    this._loading = true;
    this._error = "";
    this._render();
    try {
      const data = await this._apiFetch(`/api/rclone_backup/${this._entryId}/trash`);
      this._trashItems = data.items || [];
    } catch (err) {
      this._error = err.message;
    } finally {
      this._loading = false;
      this._render();
    }
  }

  async _runSearch(query) {
    if (!this._entryId) return;
    const trimmed = query.trim();
    if (!trimmed) return this._loadDirectory(this._currentPath);
    this._inTrash = false;
    this._searchQuery = trimmed;
    this._selected.clear();
    this._loading = true;
    this._error = "";
    this._render();
    try {
      const data = await this._apiFetch(
        `/api/rclone_backup/${this._entryId}/search?q=${encodeURIComponent(trimmed)}&path=${encodeURIComponent(this._currentPath)}`
      );
      this._items = data.items || [];
    } catch (err) {
      this._error = err.message;
    } finally {
      this._loading = false;
      this._render();
    }
  }

  async _getSignedUrl(path, download = false) {
    const cacheKey = `${this._entryId}:${download ? 1 : 0}:${path}`;
    const cached = this._signedCache.get(cacheKey);
    if (cached && cached.expiresAt > Date.now()) return cached.url;
    const data = await this._apiFetch(`/api/rclone_backup/${this._entryId}/sign`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path, download }),
    });
    this._signedCache.set(cacheKey, { url: data.url, expiresAt: Date.now() + 240_000 });
    return data.url;
  }

  async _fetchTextContent(item) {
    if (!item || item.size === 0) return "";
    const url = `/api/rclone_backup/${this._entryId}/file?path=${encodeURIComponent(item.path)}&download=0`;
    const headers = item.size > 1_048_576 ? { Range: "bytes=0-1048575" } : {};
    const resp = await this._hass.fetchWithAuth(url, { headers });
    if (!resp.ok && resp.status !== 206) throw new Error(`HTTP ${resp.status}`);
    return await resp.text();
  }

  _sortedItems() {
    const copy = [...this._items];
    copy.sort((a, b) => {
      if (a.is_dir !== b.is_dir) return a.is_dir ? -1 : 1;
      let cmp = 0;
      if (this._sortBy === "size") cmp = (a.size || 0) - (b.size || 0);
      else if (this._sortBy === "mtime") cmp = (a.mtime || 0) - (b.mtime || 0);
      else cmp = a.name.localeCompare(b.name, undefined, { sensitivity: "base" });
      return this._sortAsc ? cmp : -cmp;
    });
    return copy;
  }

  _actionCtx() {
    const entry = this._currentEntry();
    return {
      root: this.shadowRoot,
      entryId: this._entryId,
      currentPath: this._currentPath,
      inTrash: this._inTrash,
      trashEnabled: Boolean(entry?.trash_enabled),
      backupPath: entry?.backup_path || "/backups/homeassistant",
      apiFetch: (u, o) => this._apiFetch(u, o),
      reload: () => this._loadDirectory(this._currentPath),
    };
  }

  async _runAction(fn) {
    try { await fn(); } catch (err) { this._error = err.message; this._render(); }
  }

  _handleNewFolder() { return this._runAction(() => handleNewFolder(this._actionCtx())); }
  _handleRename(item) { return this._runAction(() => handleRename(this._actionCtx(), item)); }
  _handleMove(item) { return this._runAction(() => handleMove(this._actionCtx(), item)); }
  _handleDelete(items) { return this._runAction(() => handleDelete(this._actionCtx(), items)); }

  async _uploadFiles(fileList) {
    if (!this._entryId || !fileList?.length) return;
    for (const file of Array.from(fileList)) {
      const rec = { name: file.name, pct: 0, status: "uploading" };
      this._uploads.push(rec);
      this._renderUploads();
      try {
        await uploadSingleFile({
          entryId: this._entryId,
          currentPath: this._currentPath,
          accessToken: this._hass?.auth?.data?.access_token,
          file,
          onProgress: (pct) => {
            rec.pct = pct;
            this._renderUploads();
          },
        });
        rec.pct = 100;
        rec.status = "done";
      } catch (err) {
        rec.status = `error: ${err.message}`;
      }
      this._renderUploads();
    }
    await this._loadDirectory(this._currentPath);
  }

  async _triggerDownload(item) {
    try {
      const url = await this._getSignedUrl(item.path, true);
      const a = document.createElement("a");
      a.href = url;
      a.download = item.name;
      document.body.append(a);
      a.click();
      a.remove();
    } catch (err) {
      this._error = err.message;
      this._render();
    }
  }

  _openItem(item) {
    if (item.is_dir) {
      this._loadDirectory(item.path);
      return;
    }
    const files = this._sortedItems().filter((i) => !i.is_dir);
    const idx = Math.max(0, files.findIndex((i) => i.path === item.path));
    const entry = this._currentEntry();
    openPreviewModal(this.shadowRoot, {
      items: files,
      index: idx,
      getSignedUrl: (p, dl) => this._getSignedUrl(p, dl),
      fetchTextContent: (p) => {
        const match = files.find((f) => f.path === p);
        return this._fetchTextContent(match || item);
      },
      streamGatewayUrl: entry?.stream_gateway_url || null,
    });
  }

  _renderUploads() {
    renderUploadQueue(this.shadowRoot, this._uploads, () => {
      this._uploads = [];
      this._renderUploads();
    });
  }

  _render() {
    const root = this.shadowRoot;
    root.textContent = "";
    root.append(el("style", "", DRIVE_STYLES));

    const fileInput = el("input");
    fileInput.type = "file";
    fileInput.multiple = true;
    fileInput.id = "fileInput";
    fileInput.style.display = "none";
    fileInput.onchange = () => {
      if (fileInput.files?.length) this._uploadFiles(fileInput.files);
      fileInput.value = "";
    };
    root.append(fileInput);

    const entry = this._currentEntry();
    const shell = el("div", "shell");
    shell.append(
      renderSidebar(
        {
          entries: this._entries,
          entryId: this._entryId,
          entry,
          inTrash: this._inTrash,
          currentPath: this._currentPath,
          rootFolders: this._rootFolders,
          sidebarOpen: this._sidebarOpen,
        },
        {
          onSelectEntry: (id) => { this._entryId = id; this._loadDirectory("/"); },
          onTriggerUpload: () => root.getElementById("fileInput")?.click(),
          onNewFolder: () => this._handleNewFolder(),
          onNavigate: (p) => { this._sidebarOpen = false; this._loadDirectory(p); },
          onOpenTrash: () => { this._sidebarOpen = false; this._loadTrash(); },
        }
      )
    );

    const main = el("main", "main");
    appendDriveHeader(
      main,
      {
        searchQuery: this._searchQuery,
        sortBy: this._sortBy,
        sortAsc: this._sortAsc,
        viewMode: this._viewMode,
        error: this._error,
        inTrash: this._inTrash,
        breadcrumbs: this._breadcrumbs,
        trashItems: this._trashItems,
        selectedSize: this._selected.size,
        selected: this._selected,
        items: this._items,
      },
      {
        onToggleSidebar: () => { this._sidebarOpen = !this._sidebarOpen; this._render(); },
        onSearch: (q) => this._runSearch(q),
        onClearSearch: () => this._loadDirectory(this._currentPath),
        onSortChange: (val) => { this._sortBy = val; this._render(); },
        onToggleSortDir: () => { this._sortAsc = !this._sortAsc; this._render(); },
        onToggleViewMode: () => {
          this._viewMode = this._viewMode === "grid" ? "list" : "grid";
          localStorage.setItem("rclone_drive_view", this._viewMode);
          this._render();
        },
        onRefresh: () => (this._inTrash ? this._loadTrash() : this._loadDirectory(this._currentPath)),
        onClearError: () => { this._error = ""; this._render(); },
        onNavigate: (p) => this._loadDirectory(p),
        onEmptyTrash: async () => {
          const dec = await openDeleteDialog(root, {
            items: this._trashItems.map((t) => ({ name: t.name, is_protected: false })),
            trashEnabled: false,
            inTrash: true,
            backupPath: "/",
          });
          if (!dec?.confirmed) return;
          await this._apiFetch(`/api/rclone_backup/${this._entryId}/trash/empty`, { method: "POST" });
          await this._loadTrash();
        },
        onBulkDownload: (chosen) => chosen.filter((i) => !i.is_dir).forEach((i) => this._triggerDownload(i)),
        onBulkDelete: (chosen) => this._handleDelete(chosen),
      }
    );

    if (this._inTrash) {
      main.append(
        renderTrashContent(this._trashItems, {
          onRestoreTrash: async (rec) => {
            try {
              await this._apiFetch(`/api/rclone_backup/${this._entryId}/trash/restore`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ id: rec.id }),
              });
              await this._loadTrash();
            } catch (err) { this._error = err.message; this._render(); }
          },
          onDeleteTrashItem: async (rec) => {
            const dec = await openDeleteDialog(root, {
              items: [{ name: rec.name, is_protected: false }],
              trashEnabled: false,
              inTrash: true,
              backupPath: "/",
            });
            if (!dec?.confirmed) return;
            try {
              await this._apiFetch(`/api/rclone_backup/${this._entryId}/trash/delete`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ id: rec.id }),
              });
              await this._loadTrash();
            } catch (err) { this._error = err.message; this._render(); }
          },
        })
      );
    } else {
      const items = this._sortedItems();
      main.append(
        renderDriveContent(
          {
            loading: this._loading,
            searchQuery: this._searchQuery,
            viewMode: this._viewMode,
            selected: this._selected,
          },
          items,
          {
            onToggleAll: (list, checked) => {
              if (checked) list.forEach((i) => this._selected.add(i.path));
              else this._selected.clear();
              this._render();
            },
            onToggleSelect: (p, checked) => {
              if (checked) this._selected.add(p);
              else this._selected.delete(p);
              this._render();
            },
            onOpenItem: (i) => this._openItem(i),
            onDownload: (i) => this._triggerDownload(i),
            onRename: (i) => this._handleRename(i),
            onMove: (i) => this._handleMove(i),
            onDelete: (list) => this._handleDelete(list),
            onLoadThumbnail: (item, thumb) => {
              this._getSignedUrl(item.path, false)
                .then((u) => {
                  const img = el("img");
                  img.loading = "lazy";
                  img.alt = item.name;
                  img.src = u;
                  img.onload = () => { thumb.textContent = ""; thumb.append(img); };
                })
                .catch(() => {});
            },
          }
        )
      );
    }

    bindDropZone(main, root, {
      isDisabled: () => this._inTrash,
      getTargetPath: () => this._currentPath,
      onDropFiles: (files) => this._uploadFiles(files),
    });

    shell.append(main);
    root.append(shell);
    this._renderUploads();
  }
}

if (!customElements.get("rclone-drive-panel")) {
  customElements.define("rclone-drive-panel", RcloneDrivePanel);
}
