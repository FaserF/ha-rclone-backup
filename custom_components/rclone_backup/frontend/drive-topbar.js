import { el, makeIcon } from "./drive-icons.js";

export function appendDriveHeader(main, state, handlers) {
  const topbar = el("div", "topbar");
  const menuBtn = el("button", "btn mobile-menu-btn", "☰");
  menuBtn.onclick = handlers.onToggleSidebar;
  topbar.append(menuBtn);

  const searchWrap = el("div", "search-wrap");
  searchWrap.append(makeIcon("search"));
  const searchInput = el("input", "search-input");
  searchInput.type = "search";
  searchInput.placeholder = "Search in Cloud Drive...";
  searchInput.value = state.searchQuery;
  searchInput.onkeydown = (ev) => { if (ev.key === "Enter") handlers.onSearch(searchInput.value); };
  searchWrap.append(searchInput);
  if (state.searchQuery) {
    const clr = el("button", "search-clear", "✕");
    clr.onclick = handlers.onClearSearch;
    searchWrap.append(clr);
  }
  topbar.append(searchWrap);

  const actions = el("div", "toolbar-actions");
  const sortSel = el("select", "sort-select");
  for (const [k, label] of [["name", "Name"], ["size", "Size"], ["mtime", "Modified"]]) {
    const opt = el("option", "", `Sort: ${label}`);
    opt.value = k;
    opt.selected = state.sortBy === k;
    sortSel.append(opt);
  }
  sortSel.onchange = () => handlers.onSortChange(sortSel.value);
  const dirBtn = el("button", "btn btn-icon", state.sortAsc ? "↑" : "↓");
  dirBtn.onclick = handlers.onToggleSortDir;
  const viewBtn = el("button", "btn", state.viewMode === "grid" ? "List" : "Grid");
  viewBtn.onclick = handlers.onToggleViewMode;
  const refBtn = el("button", "btn btn-icon", "↻");
  refBtn.onclick = handlers.onRefresh;
  actions.append(sortSel, dirBtn, viewBtn, refBtn);
  topbar.append(actions);
  main.append(topbar);

  if (state.error) {
    const banner = el("div", "status-banner");
    banner.append(el("span", "", state.error));
    const closeErr = el("button", "btn btn-icon", "✕");
    closeErr.onclick = handlers.onClearError;
    banner.append(closeErr);
    main.append(banner);
  }

  const subbar = el("div", "subbar");
  const crumbs = el("div", "breadcrumbs");
  if (state.inTrash) {
    crumbs.append(el("span", "crumb current", "Trash"));
  } else if (state.searchQuery) {
    crumbs.append(el("span", "crumb current", `Search: "${state.searchQuery}"`));
  } else {
    state.breadcrumbs.forEach((c, idx) => {
      if (idx > 0) crumbs.append(el("span", "crumb-sep", "/"));
      const btn = el("button", `crumb${idx === state.breadcrumbs.length - 1 ? " current" : ""}`, c.name);
      btn.onclick = () => handlers.onNavigate(c.path);
      crumbs.append(btn);
    });
  }
  subbar.append(crumbs);

  if (state.inTrash && state.trashItems.length) {
    const emptyBtn = el("button", "btn btn-danger", "Empty Trash");
    emptyBtn.onclick = handlers.onEmptyTrash;
    subbar.append(emptyBtn);
  } else if (state.selectedSize > 0) {
    const bulk = el("div", "bulk-bar");
    const chosen = state.items.filter((i) => state.selected.has(i.path));
    bulk.append(el("span", "", `${chosen.length} selected`));
    const dlBulk = el("button", "btn", "Download");
    dlBulk.onclick = () => handlers.onBulkDownload(chosen);
    const delBulk = el("button", "btn btn-danger", "Delete");
    delBulk.onclick = () => handlers.onBulkDelete(chosen);
    bulk.append(dlBulk, delBulk);
    subbar.append(bulk);
  }
  main.append(subbar);
}
