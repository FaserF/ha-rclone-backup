import { formatBytes } from "./drive-dialogs.js";
import { el, makeIcon } from "./drive-icons.js";

export function renderSidebar(state, handlers) {
  const { entries, entryId, entry, inTrash, currentPath, rootFolders, sidebarOpen } = state;
  const side = el("aside", `sidebar${sidebarOpen ? " open" : ""}`);
  const brand = el("div", "brand");
  brand.append(makeIcon("drive", "brand-icon"), el("span", "", "Cloud Drive"));
  side.append(brand);

  if (entries.length > 1) {
    const sel = el("select", "entry-select");
    for (const e of entries) {
      const opt = el("option", "", e.title);
      opt.value = e.entry_id;
      opt.selected = e.entry_id === entryId;
      sel.append(opt);
    }
    sel.onchange = () => handlers.onSelectEntry(sel.value);
    side.append(sel);
  }

  const cta = el("div", "cta-group");
  const upBtn = el("button", "btn btn-primary", "+ Upload");
  upBtn.type = "button";
  upBtn.disabled = !entryId || inTrash;
  upBtn.onclick = handlers.onTriggerUpload;
  const dirBtn = el("button", "btn", "+ Folder");
  dirBtn.type = "button";
  dirBtn.disabled = !entryId || inTrash;
  dirBtn.onclick = handlers.onNewFolder;
  cta.append(upBtn, dirBtn);
  side.append(cta);

  const nav = el("div", "nav-section");
  const myDriveBtn = el("button", `nav-item${!inTrash && currentPath === "/" ? " active" : ""}`);
  myDriveBtn.type = "button";
  myDriveBtn.append(makeIcon("drive"), el("span", "", "My Drive"));
  myDriveBtn.onclick = () => handlers.onNavigate("/");
  nav.append(myDriveBtn);

  if (entry?.backup_path && entry.backup_path !== "/") {
    const bkBtn = el(
      "button",
      `nav-item${!inTrash && currentPath === entry.backup_path ? " active" : ""}`
    );
    bkBtn.type = "button";
    bkBtn.append(makeIcon("shield"), el("span", "", "HA Backups"));
    bkBtn.onclick = () => handlers.onNavigate(entry.backup_path);
    nav.append(bkBtn);
  }

  if (entry?.trash_enabled) {
    const trBtn = el("button", `nav-item${inTrash ? " active" : ""}`);
    trBtn.type = "button";
    trBtn.append(makeIcon("trash"), el("span", "", "Trash"));
    trBtn.onclick = handlers.onOpenTrash;
    nav.append(trBtn);
  }
  side.append(nav);

  if (rootFolders.length) {
    const fSec = el("div", "nav-section");
    fSec.append(el("div", "nav-label", "Folders"));
    for (const f of rootFolders.slice(0, 14)) {
      const fb = el("button", `nav-item${!inTrash && currentPath === f.path ? " active" : ""}`);
      fb.type = "button";
      fb.append(makeIcon("folder", "cat-folder"), el("span", "", f.name));
      fb.onclick = () => handlers.onNavigate(f.path);
      fSec.append(fb);
    }
    side.append(fSec);
  }

  const quota = entry?.quota;
  if (quota && quota.total) {
    const qBox = el("div", "quota-box");
    const usedPct = Math.min(100, Math.round(((quota.used || 0) / quota.total) * 1000) / 10);
    qBox.append(el("div", "", `Storage (${usedPct}% used)`));
    const bar = el("div", "quota-bar");
    const fill = el("div", "quota-fill");
    fill.style.width = `${usedPct}%`;
    bar.append(fill);
    qBox.append(
      bar,
      el("div", "quota-meta", `${formatBytes(quota.used)} of ${formatBytes(quota.total)}`),
      el("div", "quota-meta", `${formatBytes(quota.free)} free`)
    );
    side.append(qBox);
  }
  return side;
}

export function renderTrashContent(trashItems, handlers) {
  const content = el("div", "content");
  if (!trashItems.length) {
    content.append(el("div", "empty", "Trash is empty."));
    return content;
  }
  const tbl = el("table", "table");
  const head = el("tr");
  head.append(
    el("th", "", "Name"),
    el("th", "", "Original Path"),
    el("th", "", "Size"),
    el("th", "", "Deleted"),
    el("th", "", "")
  );
  tbl.append(head);

  for (const rec of trashItems) {
    const tr = el("tr");
    const nameCell = el("td");
    const rowName = el("div", "row-name");
    rowName.append(makeIcon(rec.is_dir ? "folder" : "file"), el("span", "", rec.name));
    nameCell.append(rowName);
    const actions = el("td", "row-actions");
    const restoreBtn = el("button", "btn", "Restore");
    restoreBtn.type = "button";
    restoreBtn.onclick = () => handlers.onRestoreTrash(rec);
    const delBtn = el("button", "btn btn-icon", "🗑");
    delBtn.type = "button";
    delBtn.title = "Delete forever";
    delBtn.onclick = () => handlers.onDeleteTrashItem(rec);
    actions.append(restoreBtn, delBtn);
    tr.append(
      nameCell,
      el("td", "", rec.original_path),
      el("td", "", rec.is_dir ? "—" : formatBytes(rec.size)),
      el("td", "", (rec.deleted_at || "").slice(0, 16).replace("T", " ")),
      actions
    );
    tbl.append(tr);
  }
  content.append(tbl);
  return content;
}

export function renderDriveContent(state, items, handlers) {
  const content = el("div", "content");
  if (state.loading) {
    content.append(el("div", "empty", "Loading remote files..."));
    return content;
  }
  if (!items.length) {
    content.append(
      el(
        "div",
        "empty",
        state.searchQuery
          ? `No files matching "${state.searchQuery}".`
          : "This folder is empty. Drag & drop files here or click + Upload."
      )
    );
    return content;
  }
  if (state.viewMode === "list") {
    content.append(renderListTable(state, items, handlers));
  } else {
    content.append(renderGridCards(state, items, handlers));
  }
  return content;
}

function renderListTable(state, items, handlers) {
  const tbl = el("table", "table");
  const head = el("tr");
  const chkAll = el("input");
  chkAll.type = "checkbox";
  chkAll.checked = items.length > 0 && items.every((i) => state.selected.has(i.path));
  chkAll.onchange = () => handlers.onToggleAll(items, chkAll.checked);
  const thChk = el("th");
  thChk.append(chkAll);
  head.append(thChk, el("th", "", "Name"), el("th", "", "Size"), el("th", "", "Modified"), el("th", "", ""));
  tbl.append(head);

  for (const item of items) {
    const tr = el("tr", state.selected.has(item.path) ? "selected" : "");
    const tdChk = el("td");
    const chk = el("input");
    chk.type = "checkbox";
    chk.checked = state.selected.has(item.path);
    chk.onchange = () => handlers.onToggleSelect(item.path, chk.checked);
    tdChk.append(chk);

    const tdName = el("td");
    const nameWrap = el("div", "row-name");
    nameWrap.append(makeIcon(item.category, `cat-${item.category}`), el("span", "", item.name));
    if (item.is_protected) nameWrap.append(el("span", "badge", "Backup"));
    nameWrap.onclick = () => handlers.onOpenItem(item);
    tdName.append(nameWrap);

    const tdActs = el("td", "row-actions");
    if (!item.is_dir) {
      const dl = el("button", "btn btn-icon", "↓");
      dl.title = "Download";
      dl.onclick = () => handlers.onDownload(item);
      tdActs.append(dl);
    }
    const rn = el("button", "btn btn-icon", "✎");
    rn.title = "Rename";
    rn.onclick = () => handlers.onRename(item);
    const mv = el("button", "btn btn-icon", "⇄");
    mv.title = "Move";
    mv.onclick = () => handlers.onMove(item);
    const del = el("button", "btn btn-icon", "🗑");
    del.title = "Delete";
    del.onclick = () => handlers.onDelete([item]);
    tdActs.append(rn, mv, del);

    const mod = item.mtime ? new Date(item.mtime * 1000).toLocaleString() : "—";
    tr.append(tdChk, tdName, el("td", "", item.is_dir ? "—" : formatBytes(item.size)), el("td", "", mod), tdActs);
    tbl.append(tr);
  }
  return tbl;
}

function renderGridCards(state, items, handlers) {
  const grid = el("div", "grid");
  for (const item of items) {
    const card = el("div", `card${state.selected.has(item.path) ? " selected" : ""}`);
    const top = el("div", "card-top");
    const chk = el("input");
    chk.type = "checkbox";
    chk.checked = state.selected.has(item.path);
    chk.onclick = (ev) => ev.stopPropagation();
    chk.onchange = () => handlers.onToggleSelect(item.path, chk.checked);

    const actGroup = el("div");
    actGroup.style.display = "flex";
    actGroup.style.gap = "4px";
    if (!item.is_dir) {
      const dl = el("button", "btn btn-icon", "↓");
      dl.title = "Download";
      dl.onclick = (ev) => { ev.stopPropagation(); handlers.onDownload(item); };
      actGroup.append(dl);
    }
    const rn = el("button", "btn btn-icon", "✎");
    rn.title = "Rename";
    rn.onclick = (ev) => { ev.stopPropagation(); handlers.onRename(item); };
    const mv = el("button", "btn btn-icon", "⇄");
    mv.title = "Move";
    mv.onclick = (ev) => { ev.stopPropagation(); handlers.onMove(item); };
    const del = el("button", "btn btn-icon", "🗑");
    del.title = "Delete";
    del.onclick = (ev) => { ev.stopPropagation(); handlers.onDelete([item]); };
    actGroup.append(rn, mv, del);
    top.append(chk, actGroup);

    const thumb = el("div", "card-thumb");
    if (item.category === "image") {
      thumb.append(makeIcon("image", "cat-image"));
      handlers.onLoadThumbnail(item, thumb);
    } else {
      thumb.append(makeIcon(item.category, `cat-${item.category}`));
    }

    const name = el("div", "card-name", item.name);
    name.title = item.name;
    const meta = el("div", "card-meta");
    meta.append(el("span", "", item.is_dir ? "Folder" : formatBytes(item.size)));
    if (item.is_protected) meta.append(el("span", "badge", "Backup"));

    card.append(top, thumb, name, meta);
    card.onclick = () => handlers.onOpenItem(item);
    grid.append(card);
  }
  return grid;
}
