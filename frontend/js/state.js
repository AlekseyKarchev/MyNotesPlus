/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* The one place that holds what the screen shows. */
export const COLORS = ['#378ADD', '#7F77DD', '#D4537E', '#BA7517', '#1D9E75', '#D85A30', '#639922', '#E24B4A'];

function savedView() {
  try { return localStorage.getItem('view') || 'cards'; } catch { return 'cards'; }
}

function savedApptMode() {
  try { return localStorage.getItem('apptMode') === 'month' ? 'month' : 'list'; } catch { return 'list'; }
}

export function saveApptMode(mode) {
  store.apptMode = mode;
  try { localStorage.setItem('apptMode', mode); } catch { /* private mode: ignore */ }
}

export const store = {
  types: [],
  notes: [],
  viewRoot: null,       // double-click a folder: the left tree shows only this folder as its main root
  sel: null,            // the selected folder at ANY depth (null = All notes)
  view: savedView(),
  full: false,
  favView: false,       // the Favorites page: only notes with a heart (sel is null then)
  trashView: false,     // the Trash page (sel is null then)
  trash: [],            // notes in the trash (loaded when the page opens)
  trashCount: 0,
  tags: [],             // [{tag, count}] of all notes
  tagFilter: null,      // only the notes with this tag
  templates: [],        // the templates the person saved
  apptMode: savedApptMode(),   // 'list' or 'month' on the Appointments page
  apptMonth: null,      // {y, m} of the month grid (null = this month)
  apptDay: null,        // 'YYYY-MM-DD' chosen in the month grid
  appsView: false,      // the Appointments page (sel is null then)
  appointments: [],
  mail: {email: '', enabled: false},   // where reminders are e-mailed, and whether the server can send e-mail
  due: [],              // reminders whose time has come (shown on top of the page)
  query: '',
  hits: new Map(),      // notes whose transcript contains the search words: note id -> found fragment
  user: null,           // who is logged in (null in the single-user mode at home)
  clip: null,           // what Copy picked: {kind: 'note' | 'folder', id, label}
  open: new Set(),      // folders expanded in the desktop tree
  addingRoot: false,    // the "+ folder" input at the bottom of the tree is open
  addingSub: null,      // folder id whose "+ sub-folder" input is open
  edit: {id: null, files: [], removed: []},
};

export function saveView(view) {
  store.view = view;
  try { localStorage.setItem('view', view); } catch { /* private mode: ignore */ }
}
