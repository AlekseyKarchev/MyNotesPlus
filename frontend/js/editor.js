/* The note editor sheet: open, pictures, rich text, save, delete. */
import { $, icon, esc, toast } from './dom.js';
import { store } from './state.js';
import { tops, kids, pathOf, MAX_DEPTH } from './selectors.js';
import { Api } from './api.js';
import { load } from './data.js';
import { askConfirm } from './confirm.js';
import { openFolders } from './folders.js';

export function openEditor(id) {
  if (!tops().length) { toast('Create a folder first'); return openFolders(); }
  const n = id ? store.notes.find(x => x.id === id) : null;
  store.edit = {id, files: [], removed: [], path: []};
  $('sheetTitle').textContent = n ? 'Edit note' : 'New note';
  $('fTitle').value = n ? n.title : '';
  $('fLink').value = n ? n.link : '';
  $('rte').innerHTML = n ? n.comment : '';
  $('bDelete').style.display = n ? 'flex' : 'none';
  chooseFolder(n ? n.type_id : null);
  drawPreviews();
  $('sheet').showModal();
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
  fd.append('remove', store.edit.removed.join(','));
  store.edit.files.forEach((f, i) => fd.append('pictures', f.blob, 'photo' + i + '.jpg'));

  $('bSave').disabled = true;   // no double notes
  try {
    await (store.edit.id ? Api.updateNote(store.edit.id, fd) : Api.createNote(fd));
    $('sheet').close();
    toast('Saved');
    await load();
  } catch { /* the server message is already on screen; the editor stays open */ }
  finally { $('bSave').disabled = false; }
}

async function remove() {
  if (!confirm('Delete this note?')) return;
  await Api.deleteNote(store.edit.id);
  $('sheet').close();
  toast('Deleted');
  load();
}

export async function removeNote(id) {
  const n = store.notes.find(x => x.id === id);
  if (!n || !confirm(`Delete "${n.title}"?`)) return;
  await Api.deleteNote(id);
  toast('Deleted');
  load();
}

export function initEditor() {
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

  $('bSave').onclick = save;
  $('bDelete').onclick = remove;
}
