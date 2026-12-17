import { formatBytes } from "./drive-dialogs.js";

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

export async function openPreviewModal(
  root,
  { items, index, getSignedUrl, fetchTextContent, streamGatewayUrl }
) {
  let currentIdx = index;
  const backdrop = el("div", "modal-backdrop");
  const modal = el("div", "modal preview-modal");
  const header = el("div", "modal-header");
  const title = el("div", "modal-title");
  const actions = el("div", "");
  actions.style.display = "flex";
  actions.style.gap = "8px";

  const dlBtn = el("a", "btn btn-primary", "Download");
  dlBtn.setAttribute("download", "");
  const closeBtn = el("button", "btn btn-icon", "✕");
  closeBtn.type = "button";
  actions.append(dlBtn, closeBtn);
  header.append(title, actions);

  const body = el("div", "modal-body preview-body");
  const footer = el("div", "modal-footer");
  const metaLabel = el("span", "quota-meta");
  metaLabel.style.marginRight = "auto";
  const prevBtn = el("button", "preview-nav prev", "‹");
  prevBtn.type = "button";
  const nextBtn = el("button", "preview-nav next", "›");
  nextBtn.type = "button";
  footer.append(metaLabel);
  modal.append(header, body, footer);
  backdrop.append(modal);

  const cleanup = () => {
    window.removeEventListener("keydown", onKey);
    backdrop.remove();
  };

  const renderItem = async () => {
    const item = items[currentIdx];
    title.textContent = item.name;
    metaLabel.textContent = `${formatBytes(item.size)} · ${item.mime_type} · ${item.path}`;
    body.textContent = "";
    body.append(el("div", "", "Loading preview..."));

    // Clear extra header buttons except Download & Close
    while (actions.children.length > 2) {
      actions.firstChild.remove();
    }

    try {
      const [viewUrl, dlUrl] = await Promise.all([
        getSignedUrl(item.path, false),
        getSignedUrl(item.path, true),
      ]);
      dlBtn.href = dlUrl;
      body.textContent = "";

      if (item.category === "image") {
        const img = el("img", "preview-img");
        img.src = viewUrl;
        img.alt = item.name;
        img.onclick = () => img.classList.toggle("zoomed");
        body.append(img);
      } else if (item.category === "pdf") {
        const openTab = el("a", "btn", "Open Tab");
        openTab.href = viewUrl;
        openTab.target = "_blank";
        openTab.rel = "noopener";
        actions.insertBefore(openTab, dlBtn);
        const frame = el("iframe", "preview-frame");
        frame.src = viewUrl;
        frame.title = item.name;
        body.append(frame);
      } else if (item.category === "video") {
        if (streamGatewayUrl) {
          const gw = el("a", "btn", "Stream Gateway");
          gw.href = `${streamGatewayUrl.replace(/\/$/, "")}/stream/${encodeURI(item.path.replace(/^\//, ""))}`;
          gw.target = "_blank";
          gw.rel = "noopener";
          actions.insertBefore(gw, dlBtn);
        }
        const video = el("video", "preview-video");
        video.src = viewUrl;
        video.controls = true;
        video.autoplay = false;
        video.preload = "metadata";
        body.append(video);
      } else if (item.category === "audio") {
        const audio = el("audio", "");
        audio.src = viewUrl;
        audio.controls = true;
        audio.style.width = "80%";
        body.append(audio);
      } else if (item.category === "text") {
        const text = await fetchTextContent(item.path);
        const copyBtn = el("button", "btn", "Copy");
        copyBtn.type = "button";
        copyBtn.onclick = () => navigator.clipboard?.writeText(text);
        actions.insertBefore(copyBtn, dlBtn);
        const pre = el("pre", "preview-text", text);
        body.append(pre);
      } else {
        const card = el("div", "empty");
        card.append(
          el("p", "", `No inline preview available for "${item.name}".`),
          el("p", "", `Size: ${formatBytes(item.size)} · Type: ${item.mime_type}`)
        );
        body.append(card);
      }

      if (items.length > 1) {
        prevBtn.disabled = currentIdx <= 0;
        nextBtn.disabled = currentIdx >= items.length - 1;
        body.append(prevBtn, nextBtn);
      }
    } catch (err) {
      body.textContent = "";
      body.append(el("div", "empty", `Failed to load preview: ${err.message}`));
    }
  };

  prevBtn.onclick = () => {
    if (currentIdx > 0) {
      currentIdx -= 1;
      renderItem();
    }
  };
  nextBtn.onclick = () => {
    if (currentIdx < items.length - 1) {
      currentIdx += 1;
      renderItem();
    }
  };
  closeBtn.onclick = cleanup;
  backdrop.onclick = (ev) => {
    if (ev.target === backdrop) cleanup();
  };
  const onKey = (ev) => {
    if (ev.key === "Escape") cleanup();
    if (ev.key === "ArrowLeft" && currentIdx > 0) prevBtn.click();
    if (ev.key === "ArrowRight" && currentIdx < items.length - 1) nextBtn.click();
  };
  window.addEventListener("keydown", onKey);
  root.append(backdrop);
  await renderItem();
}
