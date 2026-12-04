/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* Starts the app and connects taps to the modules. */
import { $, toast } from './dom.js';
import { Api } from './api.js';
import { store, saveView } from './state.js';
import { topOf, descendantIds } from './selectors.js';
import { selectFolder, jumpTo, showFavorites, showAppointments, showTrash } from './nav.js';
import { render } from './render.js';
import { load } from './data.js';
import { openEditor, initEditor, removeNote } from './editor.js';
import { openFolders, initFolders } from './folders.js';
import { openColors, initColors } from './colors.js';
import { initSide } from './side.js';
import { initInline } from './inline.js';
import { initAccount, startSession } from './account.js';
import { openViewer, initViewer } from './viewer.js';
import { renameFolder, deleteFolder } from './folderActions.js';
import { copyNote, paste } from './clipboard.js';
import { initDnd } from './dnd.js';
import { initTrash } from './trash.js';
import { initHistory } from './historyDialog.js';
import { loadTemplates } from './templates.js';
import { openTranscript, initTranscriptDialog } from './transcriptDialog.js';
import { initTranscripts, searchTranscripts, startTranscript } from './transcripts.js';
import { initAppointments, openAppointment } from './appointments.js';
import { openExport, initExport, downloadNote } from './export.js';

async function togglePin(id) {
  const n = store.notes.find(x => x.id === id);
  if (!n) return;
  try {
    const {note} = await Api.patchNote(id, {pinned: !n.pinned});
    store.notes[store.notes.findIndex(x => x.id === id)] = note;
    toast(note.pinned ? 'Pinned to the top' : 'Unpinned');
    render();
  } catch { /* the server message is already on screen */ }
}

async function toggleFavorite(id) {
  const n = store.notes.find(x => x.id === id);
  if (!n) return;
  try {
    const {note} = await Api.patchNote(id, {favorite: !n.favorite});
    store.notes[store.notes.findIndex(x => x.id === id)] = note;
    render();
  } catch { /* the server message is already on screen */ }
}

$('tabs').addEventListener('click', e => {
  if (e.target.closest('#favTab')) return showFavorites();
  if (e.target.closest('#appsTab')) return showAppointments();
  if (e.target.closest('#trashTab')) return showTrash();
  if (e.target.closest('#tabAdd')) return openFolders();
  const b = e.target.closest('[data-top]');
  if (!b) return;
  selectFolder(b.dataset.top ? +b.dataset.top : null);
});
$('crumb').addEventListener('click', e => {
  const link = e.target.closest('[data-jump]');
  if (link) jumpTo(+link.dataset.jump);
});
$('subs').addEventListener('click', e => {
  const b = e.target.closest('[data-sub]');
  if (!b) return;
  selectFolder(+b.dataset.sub);
});
$('list').addEventListener('click', e => {
  const slide = e.target.closest('[data-slide]');
  if (slide) {
    const pics = slide.parentElement.querySelector('.pics');
    return pics.scrollBy({left: +slide.dataset.slide * pics.clientWidth, behavior: 'smooth'});
  }
  const rename = e.target.closest('[data-rename-folder]');
  if (rename) return renameFolder(+rename.dataset.renameFolder);
  const delFolder = e.target.closest('[data-delete-folder]');
  if (delFolder) return deleteFolder(+delFolder.dataset.deleteFolder);
  const folder = e.target.closest('[data-open-folder]');
  if (folder) return selectFolder(+folder.dataset.openFolder);
  const tag = e.target.closest('[data-tag]');
  if (tag) { store.tagFilter = store.tagFilter === tag.dataset.tag ? null : tag.dataset.tag; return render(); }
  const pin = e.target.closest('[data-pin]');
  if (pin) return togglePin(+pin.dataset.pin);
  const fav = e.target.closest('[data-fav]');
  if (fav) return toggleFavorite(+fav.dataset.fav);
  const del = e.target.closest('[data-del]');
  if (del) return removeNote(+del.dataset.del);
  const transcript = e.target.closest('[data-transcript]');
  if (transcript) {
    const id = +transcript.dataset.transcript;
    const n = store.notes.find(x => x.id === id);
    return n && n.transcript && n.transcript.status !== 'error' ? openTranscript(id) : startTranscript(id);
  }
  const pdf = e.target.closest('[data-pdf-note]');
  if (pdf) return downloadNote(+pdf.dataset.pdfNote);
  const copy = e.target.closest('[data-copy-note]');
  if (copy) return copyNote(+copy.dataset.copyNote);
  const max = e.target.closest('[data-max]');
  if (max) return openViewer(+max.dataset.max, +(max.dataset.pic || 0));
  if (e.target.closest('[data-field]') || e.target.closest('a')) return;   // inline editing / the link handle themselves
  const edit = e.target.closest('[data-edit]');
  if (edit) openEditor(+edit.dataset.edit);
});
$('list').addEventListener('keydown', e => {          // rows are div buttons: Enter / Space opens the editor
  if (!e.target.classList.contains('row') || !e.target.dataset.edit) return;
  if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); openEditor(+e.target.dataset.edit); }
});
document.addEventListener('click', e => {
  if (e.target.closest('[data-close]')) e.target.closest('dialog').close();
});

/* picture counter (1/3) and dots while swiping or using the arrows */
$('list').addEventListener('scroll', e => {
  const el = e.target;
  if (!el.classList || !el.classList.contains('pics')) return;
  const index = Math.round(el.scrollLeft / el.clientWidth);
  const counter = el.nextElementSibling;
  if (counter) counter.textContent = (index + 1) + '/' + el.children.length;
  el.parentElement.querySelectorAll('.dots i').forEach((dot, i) => dot.classList.toggle('on', i === index));
}, true);

function setQuery(text) {
  store.query = text;
  $('q').value = text;
  $('dq').value = text;
  render();
  searchTranscripts();
}
$('bSearch').onclick = () => {
  const row = $('searchRow');
  row.hidden = !row.hidden;
  if (!row.hidden) $('q').focus(); else setQuery('');
};
$('q').oninput = e => setQuery(e.target.value);
$('dq').oninput = e => setQuery(e.target.value);
const switchView = () => { saveView(store.view === 'cards' ? 'rows' : 'cards'); render(); };
$('bView').onclick = switchView;
$('dView').onclick = switchView;
$('bColor').onclick = () => openColors(topOf(store.sel).id);
/* export what you see: the open folder with everything inside it, or all folders */
const exportCurrent = () => openExport(store.sel ? descendantIds(store.sel) : store.types.map(t => t.id));
$('dExport').onclick = exportCurrent;
$('bExport').onclick = exportCurrent;
$('bPaste').onclick = paste;
$('dPaste').onclick = paste;
const newItem = () => store.appsView ? openAppointment(null) : openEditor(null);   // + on the Appointments page adds an appointment
$('bNew').onclick = newItem;
$('dNew').onclick = newItem;

/* full screen presentation */
function setFull(on) {
  store.full = on;
  document.body.classList.toggle('full', on);
  if (on && document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(() => {});
  if (!on && document.fullscreenElement) document.exitFullscreen().catch(() => {});
}
$('bFull').onclick = () => setFull(true);
$('dFull').onclick = () => setFull(true);
$('bExit').onclick = () => setFull(false);
document.addEventListener('fullscreenchange', () => { if (!document.fullscreenElement && store.full) setFull(false); });

let reloading = false;
document.addEventListener('data:stale', async () => {
  if (reloading) return;
  reloading = true;
  try { await load(); } finally { reloading = false; }
});

initEditor();
initFolders();
initColors();
initSide();
initInline();
initViewer();
initTranscripts();
initTranscriptDialog();
initAppointments();
initTrash();
initHistory();
loadTemplates();
initDnd();
initExport();
initAccount();
startSession().then(canLoad => { if (canLoad) load(); });
