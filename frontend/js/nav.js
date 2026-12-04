/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* Moving around the folder tree: select a folder at any depth, zoom into one, go back to the main root. */
import { store } from './state.js';
import { pathOf, descendantIds } from './selectors.js';
import { render } from './render.js';

/* select a folder (null = All notes) and open its branch in the tree */
export function selectFolder(id) {
  store.sel = id;
  store.favView = false;
  store.appsView = false;
  store.trashView = false;
  if (id) pathOf(id).forEach(t => store.open.add(t.id));
  render();
}

/* the Favorites page: all notes that have a heart */
export function showFavorites() {
  store.sel = null;
  store.favView = true;
  store.appsView = false;
  store.trashView = false;
  render();
}

/* the Appointments page */
export function showAppointments() {
  store.sel = null;
  store.favView = false;
  store.appsView = true;
  store.trashView = false;
  render();
  document.dispatchEvent(new Event('appointments:show'));
}

/* the Trash page: deleted notes that can still be restored */
export function showTrash() {
  store.sel = null;
  store.favView = false;
  store.appsView = false;
  store.trashView = true;
  render();
  document.dispatchEvent(new Event('trash:show'));
}

/* double-click: this folder becomes the main root of the left tree */
export function zoomTo(id) {
  store.viewRoot = id;
  selectFolder(id);
}

/* the "Main root" button: show the whole tree again */
export function showMainRoot() {
  store.viewRoot = null;
  render();
}

/* a click on a folder name in a path: go to that folder. If the left tree is zoomed into another branch,
   it zooms out to the clicked folder so that it stays visible. */
export function jumpTo(id) {
  if (store.viewRoot && !descendantIds(store.viewRoot).includes(id)) store.viewRoot = id;
  selectFolder(id);
}
