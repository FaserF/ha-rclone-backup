import { LitElement, html, nothing, svg } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import repoMeta from "virtual:ha-repo-meta";
import {
  resolveInitialPanelRoute,
  reloadIntegrationConfigEntry,
  extractFlowValues,
  type AboutViewState,
  type ConfigHassApi,
  type ConfigViewState,
  type HaNavItem,
  fetchOpenGitHubIssues,
  haAboutStyles,
  haConfigStyles,
  haControlStyles,
  haPanelShellStyles,
  haUiPrimitiveStyles,
  haUiTokens,
  isFlowDirty,
  loadIntegrationOptionsFlow,
  navigateToHaPath,
  renderAboutView,
  renderConfigView,
  renderEmptyState,
  renderGlassModal,
  renderHaNav,
  renderHaTopBar,
  renderSkeletonCards,
  renderToast,
  submitIntegrationOptionsFlow,
  syncPanelUrl,
} from "@faserf/ha-ui";
import { type DriveEntry, type DriveItem, fmtBytes, renderDriveView } from "./drive-view";

interface HassAuthApi extends ConfigHassApi {
  fetchWithAuth: (url: string, init?: RequestInit) => Promise<Response>;
}

type TabId = "drive" | "trash" | "system";

@customElement("rclone-drive-panel")
export class RcloneDrivePanel extends LitElement {
  static styles = [haUiTokens, haPanelShellStyles, haUiPrimitiveStyles, haControlStyles, haAboutStyles, haConfigStyles];

  @property({ attribute: false }) public hass?: HassAuthApi;
  @state() private _tab: TabId = "drive";
  @state() private _sysTab: "config" | "about" = "config";
  @state() private _entries: DriveEntry[] = [];
  @state() private _entryId = "";
  @state() private _path = "/";
  @state() private _items: DriveItem[] = [];
  @state() private _trash: DriveItem[] = [];
  @state() private _viewMode: "grid" | "list" = "grid";
  @state() private _query = "";
  @state() private _preview: DriveItem | null = null;
  @state() private _busy = false;
  @state() private _loaded = false;
  @state() private _msg = "";
  @state() private _err = "";
  @state() private _about: AboutViewState = { subTab: "overview", readmeSectionId: repoMeta.readmeSections[0]?.id ?? "overview" };
  @state() private _cfg: ConfigViewState = { values: {} };

  @state() private _preferredEntryId?: string;

  connectedCallback(): void {
    super.connectedCallback();
    const initial = resolveInitialPanelRoute(repoMeta.panelConfig);
    if (initial.tab === "system") {
      this._tab = "system";
      this._sysTab = initial.sysTab;
      this._preferredEntryId = initial.entryId;
    }
  }

  willUpdate(changed: Map<string, unknown>): void {
    if (changed.has("hass") && this.hass && this._tab === "system" && this._sysTab === "config" && !this._cfg.entries && !this._cfg.loading) {
      void this._loadConfig(this._preferredEntryId);
    }
    if (changed.has("hass") && this.hass && !this._loaded && !this._busy) void this._loadEntries();
  }

  private async _api<T = Record<string, any>>(url: string, init?: RequestInit): Promise<T> {
    if (!this.hass) throw new Error("No Home Assistant session");
    const resp = await this.hass.fetchWithAuth(url, init);
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) throw new Error(data.error || `HTTP ${resp.status}`);
    return data as T;
  }

  private async _loadEntries(): Promise<void> {
    this._busy = true;
    try {
      const data = await this._api<{ entries: DriveEntry[] }>("/api/rclone_backup/entries");
      this._entries = data.entries ?? [];
      if (this._entries.length && !this._entryId) this._entryId = this._entries[0].entry_id;
      if (this._entryId) await this._loadDir("/");
    } catch (err) {
      this._err = err instanceof Error ? err.message : String(err);
    } finally {
      this._loaded = true;
      this._busy = false;
    }
  }

  private async _loadDir(path: string): Promise<void> {
    if (!this._entryId) return;
    this._busy = true;
    this._path = path;
    try {
      const data = await this._api<{ items: DriveItem[] }>(`/api/rclone_backup/${this._entryId}/list?path=${encodeURIComponent(path)}`);
      this._items = data.items ?? [];
    } catch (err) {
      this._err = err instanceof Error ? err.message : String(err);
    } finally {
      this._busy = false;
    }
  }

  private async _loadTrash(): Promise<void> {
    if (!this._entryId) return;
    this._busy = true;
    try {
      const data = await this._api<{ items: DriveItem[] }>(`/api/rclone_backup/${this._entryId}/trash`);
      this._trash = data.items ?? [];
    } catch (err) {
      this._err = err instanceof Error ? err.message : String(err);
    } finally {
      this._busy = false;
    }
  }

  private async _newFolder(): Promise<void> {
    const name = globalThis.prompt?.("New folder name:");
    if (!name?.trim() || !this._entryId) return;
    const target = `${this._path.replace(/\/$/, "")}/${name.trim()}`;
    await this._api(`/api/rclone_backup/${this._entryId}/mkdir`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path: target }),
    });
    this._msg = `Created folder ${name.trim()}`;
    await this._loadDir(this._path);
  }

  private async _upload(files: FileList): Promise<void> {
    if (!this._entryId) return;
    this._busy = true;
    try {
      for (const file of Array.from(files)) {
        const fd = new FormData();
        fd.append("file", file);
        await this._api(`/api/rclone_backup/${this._entryId}/upload?dir=${encodeURIComponent(this._path)}`, {
          method: "POST",
          body: fd,
        });
      }
      this._msg = `Uploaded ${files.length} file(s).`;
      await this._loadDir(this._path);
    } catch (err) {
      this._err = err instanceof Error ? err.message : String(err);
    } finally {
      this._busy = false;
    }
  }

  private async _delete(item: DriveItem, fromTrash: boolean): Promise<void> {
    if (!this._entryId) return;
    const path = item.path || `${this._path.replace(/\/$/, "")}/${item.name}`;
    const url = fromTrash
      ? `/api/rclone_backup/${this._entryId}/trash/delete`
      : `/api/rclone_backup/${this._entryId}/delete`;
    await this._api(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path }),
    });
    this._msg = fromTrash ? `Permanently deleted ${item.name}` : `Moved ${item.name} to Trash`;
    if (fromTrash) await this._loadTrash();
    else await this._loadDir(this._path);
  }

  private async _restore(item: DriveItem): Promise<void> {
    if (!this._entryId) return;
    await this._api(`/api/rclone_backup/${this._entryId}/trash/restore`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path: item.path || item.name }),
    });
    this._msg = `Restored ${item.name}`;
    await this._loadTrash();
  }

  private _openSystem(sub: "config" | "about" = "config"): void {
    this._tab = "system";
    this._sysTab = sub;
    if (sub === "config" && this.hass && !this._cfg.entries && !this._cfg.loading) void this._loadConfig();
    if (sub === "about" && this._about.subTab === "issues" && !this._about.issues && !this._about.issuesLoading) void this._loadIssues();
  }

  private async _loadConfig(entryId?: string): Promise<void> {
    if (!this.hass) return;
    this._cfg = { ...this._cfg, loading: true, error: "", savedMsg: "" };
    try {
      this._cfg = { ...this._cfg, ...(await loadIntegrationOptionsFlow(this.hass, repoMeta.domain, entryId)) };
    } catch (err) {
      this._cfg = { ...this._cfg, loading: false, error: err instanceof Error ? err.message : String(err) };
    }
  }

  private async _saveConfig(overrideValues?: Record<string, unknown>): Promise<void> {
    const flowId = this._cfg.flow?.flow_id;
    if (!this.hass || !flowId) return;
    this._cfg = { ...this._cfg, saving: true, error: "", savedMsg: "" };
    try {
      const next = await submitIntegrationOptionsFlow(
        this.hass as any,
        flowId,
        overrideValues ?? this._cfg.values,
      );
      if (next.type === "form" || next.type === "menu") {
        const hist = [...(this._cfg.stepHistory ?? []), next.step_id || next.type];
        this._cfg = {
          ...this._cfg,
          saving: false,
          flow: next,
          stepHistory: hist,
          values: next.type === "form" ? extractFlowValues(next) : this._cfg.values,
        };
      } else {
        this._cfg = { ...this._cfg, saving: false, flow: next, savedMsg: "Options saved." };
      }
    } catch (err) {
      this._cfg = { ...this._cfg, saving: false, error: err instanceof Error ? err.message : String(err) };
    }
  }

  private async _reloadEntry(entryId: string): Promise<void> {
    if (!this.hass) return;
    this._cfg = { ...this._cfg, reloadingEntry: true, error: "" };
    try {
      await reloadIntegrationConfigEntry(this.hass as any, entryId);
      await this._loadConfig(entryId);
    } catch (err) {
      this._cfg = { ...this._cfg, error: err instanceof Error ? err.message : String(err) };
    } finally {
      this._cfg = { ...this._cfg, reloadingEntry: false };
    }
  }

  private async _loadIssues(): Promise<void> {
    this._about = { ...this._about, issuesLoading: true, issuesError: "" };
    try {
      this._about = { ...this._about, issues: await fetchOpenGitHubIssues(repoMeta.githubRepo), issuesLoading: false };
    } catch (err) {
      this._about = { ...this._about, issuesLoading: false, issuesError: err instanceof Error ? err.message : String(err) };
    }
  }

  protected render() {
    const tabs: HaNavItem<"drive" | "trash">[] = [
      { id: "drive", label: "Drive", icon: svg`<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M10 4H4c-1.1 0-1.99.9-1.99 2L2 18c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V8c0-1.1-.9-2-2-2h-8l-2-2z"/></svg>` },
      { id: "trash", label: "Trash", badge: this._trash.length || undefined, icon: svg`<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M6 19c0 1.1.9 2 2 2h8c1.1 0 2-.9 2-2V7H6v12zM19 4h-3.5l-1-1h-5l-1 1H5v2h14V4z"/></svg>` },
    ];
    const icon = svg`<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M19.35 10.04C18.67 6.59 15.64 4 12 4 9.11 4 6.6 5.64 5.35 8.04 2.34 8.36 0 10.91 0 14c0 3.31 2.69 6 6 6h13c2.76 0 5-2.24 5-5 0-2.64-2.05-4.78-4.65-4.96z"/></svg>`;
    return html`
      ${renderHaTopBar({
        host: this,
        title: "Rclone Cloud Drive",
        icon,
        showBack: this._tab !== "drive",
        onBack: () => (this._tab = "drive"),
        actions: html`
          ${this._entries.length > 1
            ? html`
                <select class="ha-cfg-select" style="width:auto;padding:5px 10px" .value=${this._entryId} @change=${(e: Event) => {
                  this._entryId = (e.target as HTMLSelectElement).value;
                  void this._loadDir("/");
                }}>
                  ${this._entries.map((e) => html`<option value=${e.entry_id}>${e.title || e.remote_name || e.entry_id}</option>`)}
                </select>
              `
            : nothing}
          <button class="ha-icon-btn" ?disabled=${this._busy} title="Refresh" aria-label="Refresh" @click=${() => (this._tab === "trash" ? this._loadTrash() : this._loadDir(this._path))}>
            <svg class=${this._busy ? "ha-spin" : ""} width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><path d="M17.65 6.35A7.958 7.958 0 0 0 12 4c-4.42 0-7.99 3.58-7.99 8s3.57 8 7.99 8c3.73 0 6.84-2.55 7.73-6h-2.08A5.99 5.99 0 0 1 12 18c-3.31 0-6-2.69-6-6s2.69-6 6-6c1.66 0 3.14.69 4.22 1.78L13 11h7V4l-2.35 2.35z"/></svg>
          </button>
        `,
      })}
      <div class="ha-content">
        ${!this._loaded
          ? renderSkeletonCards(4, 96)
          : !this._entries.length && this._tab !== "system"
            ? renderEmptyState({ title: "No Rclone Remotes", subtitle: "Configure Rclone Backup in Home Assistant Settings." })
            : this._tab === "drive" || this._tab === "trash"
              ? renderDriveView({
                  items: this._tab === "trash" ? this._trash : this._items,
                  inTrash: this._tab === "trash",
                  currentPath: this._path,
                  viewMode: this._viewMode,
                  query: this._query,
                  busy: this._busy,
                  onViewMode: (m) => (this._viewMode = m),
                  onQuery: (q) => (this._query = q),
                  onNavigate: (p) => void this._loadDir(p),
                  onOpenItem: (item) => {
                    if (item.is_dir && this._tab === "drive") {
                      const next = item.path || `${this._path.replace(/\/$/, "")}/${item.name}`;
                      void this._loadDir(next);
                    } else if (!item.is_dir) {
                      this._preview = item;
                    }
                  },
                  onDelete: (item) => void this._delete(item, this._tab === "trash"),
                  onRestore: this._tab === "trash" ? (item) => void this._restore(item) : undefined,
                  onNewFolder: this._tab === "drive" ? () => void this._newFolder() : undefined,
                  onUpload: this._tab === "drive" ? (files) => void this._upload(files) : undefined,
                })
              : html`
                  <div class="ha-subtabs">
                    <button class="ha-subtab ${this._sysTab === "config" ? "active" : ""}" @click=${() => this._openSystem("config")}>Integration Config</button>
                    <button class="ha-subtab ${this._sysTab === "about" ? "active" : ""}" @click=${() => this._openSystem("about")}>About & README</button>
                  </div>
                  ${this._sysTab === "config"
                    ? renderConfigView(repoMeta.domain, this._cfg, (k, v) => {
                        const nextValues = { ...this._cfg.values, [k]: v };
                        this._cfg = { ...this._cfg, values: nextValues, dirty: isFlowDirty(this._cfg.initialValues, nextValues) };
                      }, () => void this._saveConfig(), (eid) => void this._loadConfig(eid), this, {
                        meta: repoMeta,
                        hass: this.hass as any,
                        locale: (this.hass as any)?.locale?.language?.toLowerCase().startsWith("de") || (this.hass as any)?.language?.toLowerCase().startsWith("de") ? "de" : "en",
                        onToggleInfo: (key) =>
                          (this._cfg = {
                            ...this._cfg,
                            openInfoKeys: { ...this._cfg.openInfoKeys, [key]: !this._cfg.openInfoKeys?.[key] },
                          }),
                        onToggleSecret: (key) =>
                          (this._cfg = {
                            ...this._cfg,
                            revealedSecrets: { ...this._cfg.revealedSecrets, [key]: !this._cfg.revealedSecrets?.[key] },
                          }),
                        onSelectMenu: (nextStepId) => void this._saveConfig({ next_step_id: nextStepId }),
                        onBackStep: () => void this._loadConfig(this._cfg.selectedEntryId),
                        onOpenReadme: (sectionId) => {
                          this._about = { ...this._about, subTab: "readme", readmeSectionId: sectionId };
                          this._openSystem("about");
                        },
                        onReloadEntry: (eid) => void this._reloadEntry(eid),
                        onNavigateHa: (path) => navigateToHaPath(path),
                        onCopyDeepLink: (url) => { void navigator.clipboard?.writeText(url); },
                      })
                    : renderAboutView(repoMeta, this._about, (patch) => {
                        this._about = { ...this._about, ...patch };
                        syncPanelUrl({ tab: "system", sysTab: "about", aboutSubTab: this._about.subTab, readmeSectionId: this._about.readmeSectionId });
                        if (patch.subTab === "issues" && !this._about.issues && !this._about.issuesLoading) void this._loadIssues();
                      }, () => void this._loadIssues(), {
                        locale: (this.hass as any)?.locale?.language?.toLowerCase().startsWith("de") || (this.hass as any)?.language?.toLowerCase().startsWith("de") ? "de" : "en",
                        onNavigateHa: (path) => navigateToHaPath(path),
                        onCopyText: (text) => { void navigator.clipboard?.writeText(text); },
                        onOpenSettings: () => this._openSystem("config"),
                      })}
                `}
      </div>
      ${renderHaNav(
        tabs,
        this._tab === "system" ? "drive" : this._tab,
        (id) => {
          this._tab = id;
          if (id === "trash") void this._loadTrash();
        },
        "Cloud Drive sections",
        {
          active: this._tab === "system",
          label: "Config & About",
          onClick: () => this._openSystem(this._sysTab),
        },
      )}
      ${renderGlassModal({
        open: Boolean(this._preview),
        title: this._preview?.name || "File",
        onClose: () => (this._preview = null),
        body: html`
          <div style="font-size:0.86rem;color:var(--muted)">
            Size: ${fmtBytes(this._preview?.size)}<br />
            Path: <code>${this._preview?.path || `${this._path}/${this._preview?.name ?? ""}`}</code>
          </div>
        `,
        footer: this._preview
          ? html`
              <a
                class="ha-ui-btn primary"
                href=${`/api/rclone_backup/${this._entryId}/file?path=${encodeURIComponent(this._preview.path || `${this._path.replace(/\/$/, "")}/${this._preview.name}`)}`}
                target="_blank"
                rel="noopener noreferrer"
              >
                Download ↗
              </a>
            `
          : undefined,
      })}
      ${renderToast(this._err || this._msg, this._err ? "err" : "ok", undefined, undefined, () => { this._err = ""; this._msg = ""; })}
    `;
  }
}
