import { html, nothing, type TemplateResult } from "lit";
import {
  renderDataTableOrCards,
  renderEmptyState,
  renderSearchFilterBar,
  renderSegmentedControl,
  renderStatusPill,
} from "../../shared/ha-ui";

export interface DriveEntry {
  entry_id: string;
  title?: string;
  remote_name?: string;
  trash_enabled?: boolean;
}

export interface DriveItem {
  name: string;
  path?: string;
  is_dir?: boolean;
  size?: number;
  modified?: string;
  mime?: string;
}

export function fmtBytes(bytes?: number): string {
  if (!bytes || bytes <= 0) return "—";
  const units = ["B", "KB", "MB", "GB", "TB"];
  let idx = 0;
  let val = bytes;
  while (val >= 1024 && idx < units.length - 1) {
    val /= 1024;
    idx++;
  }
  return `${val.toFixed(idx === 0 ? 0 : 1)} ${units[idx]}`;
}

export interface DriveViewOptions {
  items: ReadonlyArray<DriveItem>;
  inTrash: boolean;
  currentPath: string;
  viewMode: "grid" | "list";
  query: string;
  busy: boolean;
  onViewMode: (m: "grid" | "list") => void;
  onQuery: (q: string) => void;
  onNavigate: (path: string) => void;
  onOpenItem: (item: DriveItem) => void;
  onDelete: (item: DriveItem) => void;
  onRestore?: (item: DriveItem) => void;
  onNewFolder?: () => void;
  onUpload?: (files: FileList) => void;
  onEmptyTrash?: () => void;
}

export function renderDriveView(opts: DriveViewOptions): TemplateResult {
  const q = opts.query.trim().toLowerCase();
  const filtered = opts.items.filter((i) => !q || i.name.toLowerCase().includes(q));
  const parts = opts.currentPath.split("/").filter(Boolean);

  return html`
    <div class="ha-tab-enter">
      ${!opts.inTrash
        ? html`
            <div class="ha-glass-card" style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
              <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;font-size:0.86rem">
                <button class="ha-chip ${opts.currentPath === "/" ? "active" : ""}" @click=${() => opts.onNavigate("/")}>
                  My Drive
                </button>
                ${parts.map((seg, idx) => {
                  const target = "/" + parts.slice(0, idx + 1).join("/");
                  return html`
                    <span style="color:var(--muted)">/</span>
                    <button class="ha-chip ${idx === parts.length - 1 ? "active" : ""}" @click=${() => opts.onNavigate(target)}>
                      ${seg}
                    </button>
                  `;
                })}
              </div>
              <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
                ${opts.onNewFolder
                  ? html`<button class="ha-ui-btn" ?disabled=${opts.busy} @click=${opts.onNewFolder}>+ Folder</button>`
                  : nothing}
                ${opts.onUpload
                  ? html`
                      <label class="ha-ui-btn primary" style="cursor:pointer">
                        Upload
                        <input
                          type="file"
                          multiple
                          hidden
                          @change=${(e: Event) => {
                            const files = (e.target as HTMLInputElement).files;
                            if (files?.length) opts.onUpload?.(files);
                          }}
                        />
                      </label>
                    `
                  : nothing}
              </div>
            </div>
          `
        : html`
            <div class="ha-glass-card" style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
              <div>
                <div class="ha-hero-eyebrow">Soft Trash</div>
                <strong style="font-size:0.95rem">${filtered.length} item(s)</strong>
              </div>
              ${opts.onEmptyTrash && filtered.length
                ? html`<button class="ha-ui-btn" ?disabled=${opts.busy} @click=${opts.onEmptyTrash}>Empty Trash</button>`
                : nothing}
            </div>
          `}

      ${renderSearchFilterBar({
        query: opts.query,
        placeholder: opts.inTrash ? "Filter trash..." : "Filter files & folders...",
        onQueryChange: opts.onQuery,
        countLabel: `${filtered.length} items`,
        rightSlot: renderSegmentedControl(
          [
            { id: "grid", label: "Grid" },
            { id: "list", label: "List" },
          ],
          opts.viewMode,
          opts.onViewMode,
          "View mode",
        ),
      })}

      ${filtered.length === 0
        ? renderEmptyState({
            title: opts.inTrash ? "Trash is Empty" : "Folder is Empty",
            subtitle: opts.inTrash ? "Deleted files appear here for recovery." : "Upload files or create a folder to get started.",
          })
        : opts.viewMode === "grid"
          ? html`
              <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:10px">
                ${filtered.map(
                  (item) => html`
                    <div class="ha-glass-card interactive" style="margin:0;display:flex;flex-direction:column;justify-content:space-between;gap:10px">
                      <div style="cursor:pointer" @click=${() => opts.onOpenItem(item)}>
                        <div style="font-size:1.5rem;margin-bottom:6px">${item.is_dir ? "📁" : "📄"}</div>
                        <strong style="font-size:0.88rem;word-break:break-word">${item.name}</strong>
                        <div style="font-size:0.75rem;color:var(--muted);margin-top:3px">
                          ${item.is_dir ? "Folder" : fmtBytes(item.size)}
                        </div>
                      </div>
                      <div style="display:flex;gap:6px;justify-content:flex-end">
                        ${opts.inTrash && opts.onRestore
                          ? html`<button class="ha-ui-btn" style="padding:4px 9px;font-size:0.74rem" @click=${() => opts.onRestore?.(item)}>Restore</button>`
                          : nothing}
                        <button class="ha-ui-btn" style="padding:4px 9px;font-size:0.74rem" @click=${() => opts.onDelete(item)}>
                          ${opts.inTrash ? "Purge" : "Delete"}
                        </button>
                      </div>
                    </div>
                  `,
                )}
              </div>
            `
          : html`
              <div class="ha-glass-card">
                ${renderDataTableOrCards(
                  filtered,
                  [
                    {
                      key: "name",
                      label: "Name",
                      render: (i) => html`
                        <button style="border:none;background:none;color:inherit;font:inherit;font-weight:600;cursor:pointer;padding:0" @click=${() => opts.onOpenItem(i)}>
                          ${i.is_dir ? "📁" : "📄"} ${i.name}
                        </button>
                      `,
                    },
                    { key: "type", label: "Type", render: (i) => renderStatusPill(i.is_dir ? "Folder" : "File", i.is_dir ? "accent" : "neutral") },
                    { key: "size", label: "Size", render: (i) => (i.is_dir ? "—" : fmtBytes(i.size)) },
                    {
                      key: "act",
                      label: "Actions",
                      render: (i) => html`
                        <div style="display:flex;gap:6px">
                          ${opts.inTrash && opts.onRestore ? html`<button class="ha-ui-btn" style="padding:4px 9px;font-size:0.74rem" @click=${() => opts.onRestore?.(i)}>Restore</button>` : nothing}
                          <button class="ha-ui-btn" style="padding:4px 9px;font-size:0.74rem" @click=${() => opts.onDelete(i)}>${opts.inTrash ? "Purge" : "Delete"}</button>
                        </div>
                      `,
                    },
                  ],
                  (i) => html`
                    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px" @click=${() => opts.onOpenItem(i)}>
                      <strong>${i.is_dir ? "📁" : "📄"} ${i.name}</strong>
                      <span style="font-size:0.78rem;color:var(--muted)">${i.is_dir ? "Folder" : fmtBytes(i.size)}</span>
                    </div>
                  `,
                )}
              </div>
            `}
    </div>
  `;
}
