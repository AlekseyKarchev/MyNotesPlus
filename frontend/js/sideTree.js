/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* Left side, part 1: the folder tree (folder / sub-folder / sub-sub-folder).
   Click selects. Double-click makes a folder the main root of the tree, a "Main root" button brings everything back.
   Add folders on every level: "+ folder" (main) and "+ sub-folder". */
import { $, icon, esc } from './dom.js';
import { store } from './state.js';
import { byId, tops, kids, topOf, pathOf, descendantIds, depthOf, nextColor, MAX_DEPTH, onAllNotes } from './selectors.js';
import { upcomingCount } from './appointmentsView.js';
import { Api } from './api.js';
import { load } from './data.js';
import { openFolders } from './folders.js';
import { renameFolder, deleteFolder } from './folderActions.js';
import { copyFolder, paste, pasteLabel } from './clipboard.js';
import { openExport } from './export.js';
import { selectFolder, zoomTo, showMainRoot, showFavorites, showAppointments, showTrash } from './nav.js';

const countIn = ids => store.notes.filter(n => ids.includes(n.type_id)).length;

/* level = how deep it looks in the tree now (1 = shown as a main folder), depthOf = real depth (limit 3) */
function nodeHTML(t, level) {
  const children = kids(t.id);
  const canNest = depthOf(t.id) < MAX_DEPTH;
  const open = store.open.has(t.id);
  const toggle = canNest || children.length
    ? `<button class="chev ${open ? 'open' : ''}" data-toggle="${t.id}" aria-expanded="${open}" aria-label="${open ? 'Collapse' : 'Expand'} ${esc(t.name)}">${icon('chev')}</button>`
    : '<span class="chev spacer"></span>';
  const row = `<div class="srow lvl ${t.id == store.sel ? 'on' : ''}" style="--d:${level - 1}" draggable="true" data-drag-folder="${t.id}" data-drop-folder="${t.id}">
      ${toggle}
      <button class="sname" data-sel="${t.id}" dir="auto" title="Double-click to open as the main root">${level === 1 ? '<span class="dot"></span>' : ''}${esc(t.name)}</button>
      <button class="ib xs rcopy" data-rename-folder="${t.id}" aria-label="Rename folder" title="Rename folder">${icon('edit')}</button>
      <button class="ib xs rcopy" data-delete-folder="${t.id}" aria-label="Delete folder" title="Delete folder">${icon('trash')}</button>
      <button class="ib xs rcopy" data-export-folder="${t.id}" aria-label="Export folder to PDF" title="Export to PDF">${icon('download')}</button>
      <button class="ib xs rcopy" data-copy-folder="${t.id}" aria-label="Copy folder" title="Copy folder">${icon('copy')}</button>
      ${level === 1 ? `<span class="n">${countIn(descendantIds(t.id))}</span>` : ''}
    </div>`;

  let inside = '';
  if (open) {
    const add = !canNest ? ''
      : store.addingSub == t.id
        ? `<input class="sinput lvl" id="sNewSub" style="--d:${level}" placeholder="Sub-folder name" enterkeyhint="done" dir="auto" aria-label="New sub-folder name">`
        : `<button class="sadd lvl" data-addsub="${t.id}" style="--d:${level}">+ sub-folder</button>`;
    inside = `<div class="tchildren">${children.map(c => nodeHTML(c, level + 1)).join('')}${add}</div>`;
  }
  return level === 1
    ? `<div class="tnode" style="--c:${topOf(t.id).color}">${row}${inside}</div>`
    : `<div class="tsub">${row}${inside}</div>`;
}

export function drawTree() {
  const zoom = store.viewRoot ? byId(store.viewRoot) : null;
  const roots = zoom ? [zoom] : tops();
  const back = zoom
    ? `<button class="sback" data-mainroot data-drop-main title="Drop a folder here to make it a main folder">${icon('chev')}<span>Main root</span></button>
       <nav class="spath" aria-label="Folder path">${pathOf(zoom.id).map((t, i, all) => i === all.length - 1
         ? `<button class="crumb-link cur" data-sel="${t.id}" dir="auto" title="Select ${esc(t.name)}">${esc(t.name)}</button>`
         : `<button class="crumb-link" data-zoom="${t.id}" dir="auto" title="Open ${esc(t.name)} as the main root">${esc(t.name)}</button>`).join('<span class="sep">/</span>')}</nav>` : '';
  const addRoot = zoom ? '' : store.addingRoot
    ? '<input class="sinput root" id="sNewRoot" placeholder="Folder name" enterkeyhint="done" dir="auto" aria-label="New folder name">'
    : '<button class="sadd root" data-addroot>+ folder</button>';

  $('sideTree').innerHTML = `${back}
    <button class="srow all ${onAllNotes() ? 'on' : ''}" data-sel="">${icon('grid')}<span class="sname">All notes</span><span class="n">${store.notes.length}</span></button>
    <button class="srow all ${store.favView ? 'on' : ''}" data-favs>${icon('heart')}<span class="sname">Favorites</span><span class="n">${store.notes.filter(n => n.favorite).length}</span></button>
    <button class="srow all ${store.appsView ? 'on' : ''}" data-appts>${icon('calendar')}<span class="sname">Appointments</span><span class="n">${upcomingCount()}</span></button>
    <button class="srow all ${store.trashView ? 'on' : ''}" data-trash-page>${icon('trash')}<span class="sname">Trash</span><span class="n">${store.trashCount || ''}</span></button>
    <div class="shead" ${zoom ? '' : 'data-drop-main'}><span>Types</span>
      <span class="sbtns">
        <button class="ib sm" id="sPaste" ${pasteLabel() ? '' : 'hidden'} title="${esc(pasteLabel())}" aria-label="${esc(pasteLabel() || 'Paste')}">${icon('paste')}</button>
        <button class="ib sm" id="sCollapse" aria-label="Close all open folders" title="Close all open folders">${icon('collapse')}</button>
        <button class="ib sm" id="sFolders" aria-label="Rename or delete folders">${icon('folderplus')}</button>
      </span></div>
    ${roots.map(t => nodeHTML(t, 1)).join('')}
    ${addRoot}`;

  const input = $('sNewSub') || $('sNewRoot');
  if (input) input.focus();
}

async function createFrom(input) {
  const name = input.value.trim();
  if (!name) return;
  const isRoot = input.id === 'sNewRoot';
  const body = isRoot ? {name, color: nextColor()} : {name, parent_id: store.addingSub};
  try { await Api.createType(body); }
  catch { return; }              // duplicate name etc: message is shown, keep the input
  if (!isRoot) store.open.add(store.addingSub);
  store.addingRoot = false;
  store.addingSub = null;
  await load();
}

export function initTree() {
  const tree = $('sideTree');
  const lastClick = {id: null, time: 0};
  tree.addEventListener('click', e => {
    if (e.target.closest('#sFolders')) return openFolders();
    if (e.target.closest('#sPaste')) return paste();
    const exp = e.target.closest('[data-export-folder]');
    if (exp) return openExport(descendantIds(+exp.dataset.exportFolder));
    if (e.target.closest('#sCollapse')) { store.open.clear(); return drawTree(); }
    const delFolder = e.target.closest('[data-delete-folder]');
    if (delFolder) return deleteFolder(+delFolder.dataset.deleteFolder);
    const rename = e.target.closest('[data-rename-folder]');
    if (rename) return renameFolder(+rename.dataset.renameFolder);
    const copy = e.target.closest('[data-copy-folder]');
    if (copy) return copyFolder(+copy.dataset.copyFolder);
    if (e.target.closest('[data-mainroot]')) return showMainRoot();
    const zoom = e.target.closest('[data-zoom]');
    if (zoom) return zoomTo(+zoom.dataset.zoom);
    const toggle = e.target.closest('[data-toggle]');
    if (toggle) {
      const id = +toggle.dataset.toggle;
      if (store.open.has(id)) store.open.delete(id); else store.open.add(id);
      return drawTree();
    }
    if (e.target.closest('[data-favs]')) return showFavorites();
    if (e.target.closest('[data-appts]')) return showAppointments();
    if (e.target.closest('[data-trash-page]')) return showTrash();
    const sel = e.target.closest('[data-sel]');
    if (sel) {
      const id = sel.dataset.sel ? +sel.dataset.sel : null;
      // two quick clicks on the same folder = double-click (own check: the tree is redrawn after the first click,
      // so the browser's dblclick event would not reach the new button)
      if (id && id === lastClick.id && Date.now() - lastClick.time < 400) {
        lastClick.id = null;
        return zoomTo(id);
      }
      lastClick.id = id;
      lastClick.time = Date.now();
      return selectFolder(id);
    }
    const addSub = e.target.closest('[data-addsub]');
    if (addSub) { store.addingSub = +addSub.dataset.addsub; store.addingRoot = false; return drawTree(); }
    if (e.target.closest('[data-addroot]')) { store.addingRoot = true; store.addingSub = null; drawTree(); }
  });

  tree.addEventListener('keydown', e => {
    if (e.target.id !== 'sNewSub' && e.target.id !== 'sNewRoot') return;
    if (e.key === 'Escape') { store.addingRoot = false; store.addingSub = null; return drawTree(); }
    if (e.key === 'Enter') createFrom(e.target);
  });

  tree.addEventListener('focusout', e => {
    if (e.target.id !== 'sNewSub' && e.target.id !== 'sNewRoot') return;
    if (store.addingRoot || store.addingSub !== null) { store.addingRoot = false; store.addingSub = null; drawTree(); }
  });
}
