/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* Rename or delete a folder or sub-folder from the cards and from the left tree. */
import { store } from './state.js';
import { byId, descendantIds } from './selectors.js';
import { confirmDelete } from './confirm.js';
import { Api } from './api.js';
import { load } from './data.js';
import { toast } from './dom.js';

export async function renameFolder(id) {
  const folder = byId(id);
  if (!folder) return;
  const answer = prompt('Folder name', folder.name);
  const name = answer === null ? '' : answer.trim();
  if (!name || name === folder.name) return;
  try {
    await Api.updateType(id, {name});
    await load();
    toast('Renamed');
  } catch { /* a duplicate name etc.: the server message is on screen, the old name stays */ }
}

export async function deleteFolder(id) {
  const folder = byId(id);
  if (!folder) return;
  const ids = descendantIds(id);
  const count = store.notes.filter(n => ids.includes(n.type_id)).length;
  const text = `${count} note${count === 1 ? '' : 's'}${ids.length > 1 ? ' and all sub-folders' : ''} inside it will be deleted too.`;
  if (!await confirmDelete(folder.name, text)) return;
  await Api.deleteType(id);
  if (store.sel && ids.includes(store.sel)) store.sel = null;
  await load();
  toast('Deleted');
}
