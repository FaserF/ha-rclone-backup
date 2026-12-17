import { el } from "./drive-icons.js";

export function uploadSingleFile({ entryId, currentPath, accessToken, file, onProgress }) {
  const url = `/api/rclone_backup/${entryId}/upload?dir=${encodeURIComponent(currentPath)}&filename=${encodeURIComponent(file.name)}`;
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", url, true);
    if (accessToken) xhr.setRequestHeader("Authorization", `Bearer ${accessToken}`);
    xhr.setRequestHeader("Content-Type", file.type || "application/octet-stream");
    xhr.upload.onprogress = (ev) => {
      if (ev.lengthComputable && ev.total > 0) onProgress(Math.round((ev.loaded / ev.total) * 100));
    };
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) resolve();
      else {
        let msg = `HTTP ${xhr.status}`;
        try { msg = JSON.parse(xhr.responseText).error || msg; } catch { /* ignore */ }
        reject(new Error(msg));
      }
    };
    xhr.onerror = () => reject(new Error("Network error"));
    xhr.send(file);
  });
}

export function renderUploadQueue(root, uploads, onClear) {
  root.querySelector(".upload-queue")?.remove();
  if (!uploads.length) return;
  const box = el("div", "upload-queue");
  const head = el("div", "upload-head");
  head.append(el("span", "", `Uploads (${uploads.length})`));
  const clr = el("button", "btn btn-icon", "✕");
  clr.onclick = onClear;
  head.append(clr);
  const list = el("div", "upload-list");
  for (const u of uploads) {
    const row = el("div", "upload-item");
    const meta = el("div", "upload-item-row");
    meta.append(
      el("span", "upload-item-name", u.name),
      el("span", "", u.status === "uploading" ? `${u.pct}%` : u.status)
    );
    const prog = el("div", "prog");
    const bar = el("div");
    bar.style.width = `${u.pct}%`;
    prog.append(bar);
    row.append(meta, prog);
    list.append(row);
  }
  box.append(head, list);
  root.append(box);
}

export function bindDropZone(main, root, { isDisabled, getTargetPath, onDropFiles }) {
  let dragDepth = 0;
  let overlay = null;
  main.ondragenter = (ev) => {
    if (isDisabled()) return;
    ev.preventDefault();
    dragDepth += 1;
    if (!overlay) {
      overlay = el("div", "drop-overlay", `Drop files to upload to ${getTargetPath()}`);
      root.append(overlay);
    }
  };
  main.ondragover = (ev) => { if (!isDisabled()) ev.preventDefault(); };
  main.ondragleave = () => {
    dragDepth = Math.max(0, dragDepth - 1);
    if (dragDepth === 0 && overlay) { overlay.remove(); overlay = null; }
  };
  main.ondrop = (ev) => {
    ev.preventDefault();
    dragDepth = 0;
    if (overlay) { overlay.remove(); overlay = null; }
    if (!isDisabled() && ev.dataTransfer?.files?.length) onDropFiles(ev.dataTransfer.files);
  };
}
