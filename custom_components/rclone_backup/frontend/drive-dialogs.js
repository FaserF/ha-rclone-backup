function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

export function formatBytes(bytes) {
  const val = Number(bytes || 0);
  if (!Number.isFinite(val) || val <= 0) return "0 B";
  const units = ["B", "KB", "MB", "GB", "TB", "PB"];
  const idx = Math.min(units.length - 1, Math.floor(Math.log(val) / Math.log(1024)));
  const scaled = val / Math.pow(1024, idx);
  return `${scaled >= 10 || idx === 0 ? scaled.toFixed(0) : scaled.toFixed(1)} ${units[idx]}`;
}

function createModalFrame(titleText, extraClass = "") {
  const backdrop = el("div", "modal-backdrop");
  const modal = el("div", `modal ${extraClass}`.trim());
  const header = el("div", "modal-header");
  const title = el("div", "modal-title", titleText);
  const closeBtn = el("button", "btn btn-icon", "✕");
  closeBtn.type = "button";
  header.append(title, closeBtn);

  const body = el("div", "modal-body");
  const footer = el("div", "modal-footer");
  modal.append(header, body, footer);
  backdrop.append(modal);
  return { backdrop, modal, header, body, footer, closeBtn };
}

export function openPromptDialog(root, { title, label, initialValue = "", confirmText = "Confirm" }) {
  return new Promise((resolve) => {
    const { backdrop, body, footer, closeBtn } = createModalFrame(title);
    const lbl = el("div", "", label);
    lbl.style.marginBottom = "8px";
    lbl.style.fontSize = "13px";
    const input = el("input", "input");
    input.type = "text";
    input.value = initialValue;
    body.append(lbl, input);

    const cancelBtn = el("button", "btn", "Cancel");
    cancelBtn.type = "button";
    const okBtn = el("button", "btn btn-primary", confirmText);
    okBtn.type = "button";
    footer.append(cancelBtn, okBtn);

    const finish = (val) => {
      backdrop.remove();
      resolve(val);
    };
    closeBtn.onclick = () => finish(null);
    cancelBtn.onclick = () => finish(null);
    backdrop.onclick = (ev) => {
      if (ev.target === backdrop) finish(null);
    };
    okBtn.onclick = () => {
      const trimmed = input.value.trim();
      if (trimmed) finish(trimmed);
    };
    input.onkeydown = (ev) => {
      if (ev.key === "Enter") okBtn.click();
      if (ev.key === "Escape") finish(null);
    };
    root.append(backdrop);
    setTimeout(() => {
      input.focus();
      input.select();
    }, 10);
  });
}

export function openDeleteDialog(root, { items, trashEnabled, inTrash, backupPath }) {
  return new Promise((resolve) => {
    const hasProtected = items.some((i) => i.is_protected);
    const names = items.map((i) => i.name).slice(0, 5).join(", ");
    const suffix = items.length > 5 ? ` (+${items.length - 5} more)` : "";
    const willTrash = trashEnabled && !inTrash;
    const title = willTrash ? "Move to Trash?" : "Delete Permanently?";
    const { backdrop, body, footer, closeBtn } = createModalFrame(title);

    body.append(
      el(
        "p",
        "",
        `${willTrash ? "Move" : "Permanently delete"} ${items.length} item(s): ${names}${suffix}`
      )
    );

    let confirmProtected = false;
    if (hasProtected) {
      const warn = el(
        "div",
        "warning-box",
        `Warning: One or more selected items reside inside the protected HA backup path (${backupPath}).`
      );
      const chkLabel = el("label", "");
      chkLabel.style.display = "flex";
      chkLabel.style.alignItems = "center";
      chkLabel.style.gap = "8px";
      chkLabel.style.marginTop = "8px";
      const chk = el("input");
      chk.type = "checkbox";
      chk.onchange = () => {
        confirmProtected = chk.checked;
        okBtn.disabled = !confirmProtected;
      };
      chkLabel.append(chk, el("span", "", "I understand and confirm modifying backup files"));
      warn.append(chkLabel);
      body.append(warn);
    }

    let permanentOverride = !willTrash;
    if (willTrash) {
      const permLabel = el("label", "");
      permLabel.style.display = "flex";
      permLabel.style.alignItems = "center";
      permLabel.style.gap = "8px";
      permLabel.style.fontSize = "13px";
      const permChk = el("input");
      permChk.type = "checkbox";
      permChk.onchange = () => {
        permanentOverride = permChk.checked;
      };
      permLabel.append(permChk, el("span", "", "Skip trash and delete permanently"));
      body.append(permLabel);
    }

    const cancelBtn = el("button", "btn", "Cancel");
    cancelBtn.type = "button";
    const okBtn = el("button", "btn btn-danger", willTrash ? "Move to Trash" : "Delete");
    okBtn.type = "button";
    okBtn.disabled = hasProtected;
    footer.append(cancelBtn, okBtn);

    const finish = (val) => {
      backdrop.remove();
      resolve(val);
    };
    closeBtn.onclick = () => finish(null);
    cancelBtn.onclick = () => finish(null);
    backdrop.onclick = (ev) => {
      if (ev.target === backdrop) finish(null);
    };
    okBtn.onclick = () =>
      finish({ confirmed: true, permanent: permanentOverride, confirmProtected });
    root.append(backdrop);
  });
}

export function openMoveDialog(root, { item, fetchDirs, backupPath }) {
  return new Promise((resolve) => {
    let browsePath = "/";
    const { backdrop, body, footer, closeBtn } = createModalFrame(`Move "${item.name}"`);
    const pathBar = el("div", "", `Destination folder: ${browsePath}`);
    pathBar.style.fontSize = "13px";
    pathBar.style.fontWeight = "600";
    const tree = el("div", "folder-tree");

    let confirmProtected = false;
    const warnContainer = el("div");

    const updateProtectedWarning = () => {
      warnContainer.textContent = "";
      const dst = browsePath === "/" ? `/${item.name}` : `${browsePath}/${item.name}`;
      const needsConfirm =
        item.is_protected || (backupPath !== "/" && (dst === backupPath || dst.startsWith(`${backupPath}/`)));
      if (needsConfirm) {
        const warn = el(
          "div",
          "warning-box",
          `Moving into or out of protected backup path (${backupPath}) requires confirmation.`
        );
        const lbl = el("label", "");
        lbl.style.display = "flex";
        lbl.style.gap = "8px";
        lbl.style.marginTop = "6px";
        const chk = el("input");
        chk.type = "checkbox";
        chk.checked = confirmProtected;
        chk.onchange = () => {
          confirmProtected = chk.checked;
          moveBtn.disabled = !confirmProtected;
        };
        lbl.append(chk, el("span", "", "Confirm protected path move"));
        warn.append(lbl);
        warnContainer.append(warn);
        moveBtn.disabled = !confirmProtected;
      } else {
        moveBtn.disabled = false;
      }
    };

    const loadLevel = async (dirPath) => {
      browsePath = dirPath;
      pathBar.textContent = `Destination folder: ${browsePath}`;
      tree.textContent = "";
      tree.append(el("div", "folder-row", "Loading..."));
      updateProtectedWarning();
      try {
        const dirs = await fetchDirs(dirPath);
        tree.textContent = "";
        if (dirPath !== "/") {
          const parent = dirPath.split("/").slice(0, -1).join("/") || "/";
          const upRow = el("div", "folder-row", "⬅ .. (Parent folder)");
          upRow.onclick = () => loadLevel(parent);
          tree.append(upRow);
        }
        const selectable = dirs.filter(
          (d) => d.is_dir && d.path !== item.path && !d.path.startsWith(`${item.path}/`)
        );
        if (!selectable.length) {
          tree.append(el("div", "folder-row", "No subfolders here"));
        }
        for (const d of selectable) {
          const row = el("div", "folder-row");
          row.append(el("span", "", `📁 ${d.name}`), el("span", "", "Open →"));
          row.onclick = () => loadLevel(d.path);
          tree.append(row);
        }
      } catch (err) {
        tree.textContent = "";
        tree.append(el("div", "folder-row", `Error: ${err.message}`));
      }
    };

    body.append(pathBar, tree, warnContainer);
    const cancelBtn = el("button", "btn", "Cancel");
    cancelBtn.type = "button";
    const moveBtn = el("button", "btn btn-primary", "Move Here");
    moveBtn.type = "button";
    footer.append(cancelBtn, moveBtn);

    const finish = (val) => {
      backdrop.remove();
      resolve(val);
    };
    closeBtn.onclick = () => finish(null);
    cancelBtn.onclick = () => finish(null);
    backdrop.onclick = (ev) => {
      if (ev.target === backdrop) finish(null);
    };
    moveBtn.onclick = () => {
      const dst = browsePath === "/" ? `/${item.name}` : `${browsePath}/${item.name}`;
      finish({ dst, confirmProtected });
    };
    root.append(backdrop);
    loadLevel("/");
  });
}
