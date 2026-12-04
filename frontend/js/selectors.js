/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* Read-only questions about the data. Folders can be nested (folder / sub-folder / sub-sub-folder). */
import { store, COLORS } from './state.js';

export const MAX_DEPTH = 3;   // keep in sync with MAX_FOLDER_DEPTH in backend/mynotes/config.py

export const byId = id => store.types.find(t => t.id == id);
export const tops = () => store.types.filter(t => !t.parent_id);
export const kids = id => store.types.filter(t => t.parent_id == id);

/* [main folder, ..., this folder] */
export function pathOf(id) {
  const path = [];
  let t = byId(id);
  while (t && !path.includes(t)) { path.unshift(t); t = t.parent_id ? byId(t.parent_id) : null; }   // never loop on a broken tree
  return path;
}
export const topOf = id => pathOf(id)[0];
export const labelOf = id => pathOf(id).map(t => t.name).join(' / ');
export const depthOf = id => pathOf(id).length;
export const heightOf = (id, seen = new Set()) => 1 + Math.max(0, ...kids(id).filter(k => !seen.has(k.id) && k.id !== id).map(k => heightOf(k.id, new Set([...seen, id]))));   // levels the folder + its sub-folders take
export function descendantIds(id, seen = new Set()) {
  seen.add(id);
  return [id, ...kids(id).filter(k => !seen.has(k.id)).flatMap(k => descendantIds(k.id, seen))];
}

export const onAllNotes = () => !store.sel && !store.favView && !store.appsView && !store.trashView;

export function visibleNotes() {
  const q = store.query.trim().toLowerCase();
  const inside = store.sel ? new Set(descendantIds(store.sel)) : null;
  return store.notes.filter(n => {
    if (inside && !inside.has(n.type_id)) return false;
    if (!store.sel && store.favView && !n.favorite) return false;
    if (q && !store.hits.has(n.id) && !(n.title + ' ' + n.comment.replace(/<[^>]*>/g, ' ') + ' ' + n.tags.join(' ')).toLowerCase().includes(q)) return false;
    if (store.tagFilter && !n.tags.includes(store.tagFilter)) return false;
    return true;
  }).sort((a, b) => Number(b.pinned) - Number(a.pinned));   // pinned notes stay on top (the sort keeps the rest in order)
}

/* the next preset color for a new main folder */
export const nextColor = () => COLORS[tops().length % COLORS.length];
