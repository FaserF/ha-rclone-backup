import { openDeleteDialog, openMoveDialog, openPromptDialog } from "./drive-dialogs.js";

export async function handleNewFolder(ctx) {
  const name = await openPromptDialog(ctx.root, {
    title: "New Folder",
    label: `Create folder inside ${ctx.currentPath}`,
    confirmText: "Create",
  });
  if (!name) return;
  const target = ctx.currentPath === "/" ? `/${name}` : `${ctx.currentPath}/${name}`;
  await ctx.apiFetch(`/api/rclone_backup/${ctx.entryId}/mkdir`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ path: target }),
  });
  await ctx.reload();
}

export async function handleRename(ctx, item) {
  const newName = await openPromptDialog(ctx.root, {
    title: "Rename",
    label: "New name",
    initialValue: item.name,
    confirmText: "Rename",
  });
  if (!newName || newName === item.name) return;
  const parent = item.path.split("/").slice(0, -1).join("/") || "/";
  const dst = parent === "/" ? `/${newName}` : `${parent}/${newName}`;
  await ctx.apiFetch(`/api/rclone_backup/${ctx.entryId}/move`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ src: item.path, dst, confirm_protected: item.is_protected }),
  });
  await ctx.reload();
}

export async function handleMove(ctx, item) {
  const res = await openMoveDialog(ctx.root, {
    item,
    backupPath: ctx.backupPath,
    fetchDirs: async (dir) => {
      const d = await ctx.apiFetch(`/api/rclone_backup/${ctx.entryId}/list?path=${encodeURIComponent(dir)}`);
      return d.items || [];
    },
  });
  if (!res) return;
  await ctx.apiFetch(`/api/rclone_backup/${ctx.entryId}/move`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ src: item.path, dst: res.dst, confirm_protected: res.confirmProtected }),
  });
  await ctx.reload();
}

export async function handleDelete(ctx, items) {
  const decision = await openDeleteDialog(ctx.root, {
    items,
    trashEnabled: ctx.trashEnabled,
    inTrash: ctx.inTrash,
    backupPath: ctx.backupPath,
  });
  if (!decision?.confirmed) return;
  await ctx.apiFetch(`/api/rclone_backup/${ctx.entryId}/delete`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      paths: items.map((i) => i.path),
      permanent: decision.permanent,
      confirm_protected: decision.confirmProtected,
    }),
  });
  await ctx.reload();
}
