/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* The note editor sheet: open, pictures, rich text, save, delete. */
import { $, icon, esc, toast } from './dom.js';
import { store } from './state.js';
import { tops, kids, pathOf, MAX_DEPTH } from './selectors.js';
import { Api } from './api.js';
import { load } from './data.js';
import { askConfirm, confirmDelete } from './confirm.js';
import { openFolders } from './folders.js';
import { openTranscript } from './transcriptDialog.js';
import { drawTemplatePicker, applyTemplate, saveAsTemplate, deleteTemplate } from './templates.js';

export function openEditor(id) {
  if (!tops().length) { toast('Create a folder first'); return openFolders(); }
  const n = id ? store.notes.find(x => x.id === id) : null;
  store.edit = {id, files: [], removed: [], path: []};
  $('sheetTitle').textContent = n ? 'Edit note' : 'New note';
  $('fTitle').value = n ? n.title : '';
  $('fLink').value = n ? n.link : '';
  $('rte').innerHTML = n ? n.comment : '';
  $('fTags').value = n ? n.tags.join(', ') : '';
  $('fTagList').innerHTML = store.tags.map(t => `<option value="${t.tag.replace(/"/g, '')}">`).join('');
  $('tplRow').hidden = !!n;                 // a template starts a NEW note
  if (!n) drawTemplatePicker();
  $('bDelete').style.display = n ? 'flex' : 'none';
  chooseFolder(n ? n.type_id : null);
  drawPreviews();
  loadTranscript(n);
  $('sheet').showModal();
}

/* the transcript text of the note, to read and correct in the form */
const SOURCES = {'captions': 'subtitles', 'auto-captions': 'automatic subtitles', 'speech': 'speech recognition', 'screen': 'text on screen', 'manual': 'written by you'};
async function loadTranscript(n) {
  const box = $('fTranscript');
  box.value = '';
  box.disabled = false;
  $('fTransInfo').textContent = '';
  store.edit.transcript = n && n.transcript && n.transcript.status === 'done' ? null : '';   // null = still loading, '' = nothing
  if (n && n.transcript && ['queued', 'working'].includes(n.transcript.status)) {
    box.disabled = true;
    box.placeholder = 'The transcript is being made. The text will appear here by itself when it is ready.';
    store.edit.transcript = undefined;                      // not editable now: never saved
    return;
  }
  box.placeholder = 'Text of the video. Tap the speech-bubble button on the note to make it from the link, or paste your own text here.';
  if (store.edit.transcript !== null) return;
  box.disabled = true;
  box.value = 'Loading…';
  const id = n.id;
  try {
    const got = await Api.getTranscript(id);
    if (store.edit.id !== id) return;
    box.value = got.text;
    store.edit.transcript = got.text;
    $('fTransInfo').textContent = [SOURCES[got.source], got.language].filter(Boolean).join(' · ');
  } catch {
    if (store.edit.id === id) { box.value = ''; store.edit.transcript = undefined; }
  }
  if (store.edit.id === id) box.disabled = false;
}

/* after the note is saved: send the text only when it was changed */
async function saveTranscript(noteId) {
  const before = store.edit.transcript;
  if (before === undefined || before === null) return;            // not loaded or not editable: leave it alone
  const text = $('fTranscript').value.trim();
  if (text === before.trim()) return;
  if (text) await Api.writeTranscript(noteId, text);
  else if (before.trim()) await Api.deleteTranscript(noteId);
}

/* folder / sub-folder / sub-sub-folder: one select per level, a new one appears when the chosen folder has sub-folders */
function chooseFolder(typeId) {
  let path = typeId ? pathOf(typeId).map(t => t.id) : [];
  if (!path.length) path = store.sel ? pathOf(store.sel).map(t => t.id) : [tops()[0].id];
  store.edit.path = path;
  drawFolderSelects();
}

function folderSelect(level, list, value) {
  const options = list.map(t => `<option value="${t.id}" ${t.id === value ? 'selected' : ''}>${esc(t.name)}</option>`).join('');
  const none = level ? `<option value="">No sub-folder</option>` : '';
  const name = level ? `Sub-folder, level ${level + 1}` : 'Folder';
  return `<select class="field" data-level="${level}" aria-label="${name}">${none}${options}</select>`;
}

function drawFolderSelects() {
  const path = store.edit.path;
  let html = folderSelect(0, tops(), path[0]);
  for (let level = 1; level <= path.length && level < MAX_DEPTH; level++) {
    const list = kids(path[level - 1]);
    if (!list.length) break;
    html += folderSelect(level, list, path[level]);
  }
  $('fFolders').innerHTML = html;
}

function drawPreviews() {
  const n = store.edit.id ? store.notes.find(x => x.id === store.edit.id) : null;
  const old = n ? n.pictures.filter(p => !store.edit.removed.includes(p.id)) : [];
  $('pvs').innerHTML =
    old.map(p => `<div class="pv"><img src="${p.url}" alt=""><button data-rmold="${p.id}" aria-label="Remove picture">${icon('x')}</button></div>`).join('') +
    store.edit.files.map((f, i) => `<div class="pv"><img src="${f.url}" alt=""><button data-rmnew="${i}" aria-label="Remove picture">${icon('x')}</button></div>`).join('') +
    `<button class="addpic" id="addPic" aria-label="Add pictures">${icon('photo')}</button>`;
}

/* Phone photos are big: shrink them to 1280px before sending. Gives null if the browser cannot read the photo. */
function shrink(file) {
  return new Promise(done => {
    const img = new Image(), url = URL.createObjectURL(file);
    img.onload = () => {
      const k = Math.min(1, 1280 / Math.max(img.width, img.height));
      const c = document.createElement('canvas');
      c.width = Math.round(img.width * k);
      c.height = Math.round(img.height * k);
      c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
      URL.revokeObjectURL(url);
      c.toBlob(b => done(b), 'image/jpeg', 0.82);
    };
    img.onerror = () => { URL.revokeObjectURL(url); done(null); };
    img.src = url;
  });
}

async function addPictures(files) {
  let skipped = 0;
  for (const f of files) {
    const blob = await shrink(f);
    if (blob) store.edit.files.push({blob, url: URL.createObjectURL(blob)});
    else skipped++;
  }
  if (skipped) toast(`${skipped} photo${skipped === 1 ? '' : 's'} skipped: cannot read this format. Use JPG or PNG.`);
  drawPreviews();
}

async function save() {
  const title = $('fTitle').value.trim();
  if (!title) { $('fTitle').focus(); return toast('Enter a title'); }
  const sure = await askConfirm({title: 'Save this note?', text: title, ok: 'OK', cancel: 'Cancel'});
  if (!sure) return;

  const fd = new FormData();
  fd.append('title', title);
  fd.append('type_id', store.edit.path[store.edit.path.length - 1]);
  fd.append('link', $('fLink').value.trim());
  fd.append('comment', $('rte').innerHTML);
  fd.append('tags', $('fTags').value);
  fd.append('remove', store.edit.removed.join(','));
  store.edit.files.forEach((f, i) => fd.append('pictures', f.blob, 'photo' + i + '.jpg'));

  $('bSave').disabled = true;   // no double notes
  try {
    const saved = await (store.edit.id ? Api.updateNote(store.edit.id, fd) : Api.createNote(fd));
    const noteId = store.edit.id || saved.id;
    if (!store.edit.id && $('fTranscript').value.trim()) store.edit.transcript = '';   // a new note: its text is new
    await saveTranscript(noteId);
    $('sheet').close();
    toast('Saved');
    await load();
  } catch { /* the server message is already on screen; the editor stays open */ }
  finally { $('bSave').disabled = false; }
}

async function remove() {
  const current = store.notes.find(x => x.id === store.edit.id);
  if (!await confirmDelete(current ? current.title : 'this note', 'The note goes to the Trash. You can bring it back within 30 days.')) return;
  await Api.deleteNote(store.edit.id);
  $('sheet').close();
  toast('Moved to the trash');
  load();
}

export async function removeNote(id) {
  const n = store.notes.find(x => x.id === id);
  if (!n || !await confirmDelete(n.title, 'The note goes to the Trash. You can bring it back within 30 days.')) return;
  await Api.deleteNote(id);
  toast('Moved to the trash');
  load();
}

export function initEditor() {
  /* the transcript got ready while this note is open: put the text into the field by itself */
  document.addEventListener('transcripts:changed', e => {
    const untouched = store.edit.transcript === undefined || $('fTranscript').value === store.edit.transcript;
    if (!$('sheet').open || store.edit.id !== e.detail || !untouched) return;   // a field that was waiting, or that you have not changed
    const n = store.notes.find(x => x.id === e.detail);
    if (n && n.transcript && n.transcript.status === 'done') loadTranscript(n);
    else if (n && n.transcript && n.transcript.status === 'error') { store.edit.transcript = ''; $('fTranscript').disabled = false; $('fTranscript').placeholder = n.transcript.error || 'The transcript failed.'; }
  });
  $('fFolders').addEventListener('change', e => {
    const level = +e.target.dataset.level;
    store.edit.path = store.edit.path.slice(0, level).concat(e.target.value ? [+e.target.value] : []);
    drawFolderSelects();
  });
  $('pvs').addEventListener('click', e => {
    if (e.target.closest('#addPic')) return $('fFiles').click();
    const o = e.target.closest('[data-rmold]'), w = e.target.closest('[data-rmnew]');
    if (o) store.edit.removed.push(+o.dataset.rmold);
    if (w) store.edit.files.splice(+w.dataset.rmnew, 1);
    drawPreviews();
  });
  $('fFiles').onchange = async e => { const files = [...e.target.files]; e.target.value = ''; await addPictures(files); };

  document.querySelectorAll('[data-cmd]').forEach(b => {
    b.onpointerdown = e => e.preventDefault();
    b.onclick = () => { $('rte').focus(); document.execCommand(b.dataset.cmd); };
  });
  $('fSize').onchange = e => {
    if (e.target.value) { $('rte').focus(); document.execCommand('fontSize', false, e.target.value); }
    e.target.value = '';
  };
  $('rte').addEventListener('paste', e => {
    e.preventDefault();
    document.execCommand('insertText', false, e.clipboardData.getData('text/plain'));
  });

  /* Enter in Title / Link saves. In the comment Enter is a new line, so use Ctrl+Enter or Cmd+Enter there. */
  $('sheet').addEventListener('keydown', e => {
    if (e.key !== 'Enter' || e.isComposing || e.repeat || e.shiftKey) return;
    const inLine = e.target.id === 'fTitle' || e.target.id === 'fLink';
    if (!inLine && !(e.ctrlKey || e.metaKey)) return;
    e.preventDefault();
    if (!$('bSave').disabled && !$('confirm').open) save();
  });

  $('fTransOpen').onclick = () => { if (store.edit.id) openTranscript(store.edit.id); else toast('Save the note first'); };
  $('fTemplate').onchange = e => applyTemplate(e.target.value);
  $('fTplSave').onclick = saveAsTemplate;
  $('fTplDel').onclick = deleteTemplate;
  $('bSave').onclick = save;
  $('bDelete').onclick = remove;
}
