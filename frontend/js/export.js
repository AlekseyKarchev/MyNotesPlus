/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* Export to PDF: pick folders, pick how the files are made, download one PDF or a zip.
   The server makes the files (POST /api/export, GET /api/notes/{id}/pdf); folders in the zip mirror yours and
   every name starts with its number, so the order is kept. */
import { $, esc, toast } from './dom.js';
import { store } from './state.js';
import { tops, kids, descendantIds } from './selectors.js';

let picked = new Set();      // ids of the ticked folders

const ownNotes = id => store.notes.filter(n => n.type_id === id).length;
const mode = () => document.querySelector('input[name="xmode"]:checked').value;

/* ---------- saving what the server sent ---------- */
function fileNameOf(response, fallback) {
  const header = response.headers.get('Content-Disposition') || '';
  const star = header.match(/filename\*=UTF-8''([^;]+)/i);
  if (star) { try { return decodeURIComponent(star[1]); } catch { /* fall through */ } }
  const plain = header.match(/filename="?([^";]+)"?/i);
  return plain ? plain[1] : fallback;
}

function saveBlob(blob, name) {
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = name;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(link.href), 10000);
}

async function ask(url, options) {
  let response;
  try { response = await fetch(url, options); }
  catch { throw new Error('Cannot reach the server'); }
  if (response.status === 401) {
    location.href = '/login';
    throw new Error('Login required');
  }
  if (!response.ok) {
    const problem = await response.json().catch(() => ({}));
    throw new Error(problem.error || 'Export failed');
  }
  return {blob: await response.blob(), name: fileNameOf(response, 'export')};
}

/* one note as a PDF file */
export async function downloadNote(id) {
  try {
    const {blob, name} = await ask(`/api/notes/${id}/pdf`);
    saveBlob(blob, name);
  } catch (error) {
    toast(error.message);
  }
}

/* ---------- the window ---------- */
export function openExport(ids) {
  picked = new Set(ids);
  $('xErr').textContent = '';
  drawTree();
  $('exporter').showModal();
  const first = $('xTree').querySelector('input:checked');          // show what is ticked, not the top of a long list
  if (first) $('xTree').scrollTop = Math.max(0, first.closest('.xrow').offsetTop - $('xTree').offsetTop - 8);
}

function rowHTML(folder, depth) {
  const notes = ownNotes(folder.id);
  return `<label class="xrow" style="--d:${depth}">
      <input type="checkbox" data-id="${folder.id}" ${picked.has(folder.id) ? 'checked' : ''}>
      <span class="xname" dir="auto">${esc(folder.name)}</span>
      <span class="xn">${notes} note${notes === 1 ? '' : 's'}</span>
    </label>${kids(folder.id).map(child => rowHTML(child, depth + 1)).join('')}`;
}

function drawTree() {
  const box = $('xTree');
  const scroll = box.scrollTop;
  box.innerHTML = tops().map(folder => rowHTML(folder, 0)).join('');
  box.scrollTop = scroll;
  box.querySelectorAll('input').forEach(input => {        // a folder is "half ticked" when only things inside it are ticked
    const id = +input.dataset.id;
    input.indeterminate = !input.checked && descendantIds(id).some(other => other !== id && picked.has(other));
  });
  drawSummary();
}

function drawSummary() {
  const ids = [...picked].filter(id => store.types.some(t => t.id === id));
  const notes = ids.reduce((sum, id) => sum + ownNotes(id), 0);
  const foldersWithNotes = ids.filter(id => ownNotes(id) > 0).length;
  const files = {per_folder: foldersWithNotes, per_note: notes, single: notes ? 1 : 0}[mode()];
  $('xGo').disabled = notes === 0;
  $('xSum').textContent = notes === 0
    ? 'Tick folders that have notes.'
    : `${ids.length} folder${ids.length === 1 ? '' : 's'}, ${notes} note${notes === 1 ? '' : 's'}  →  ${files === 1 ? 'one PDF file' : `a zip with ${files} PDF files`}`;
}

async function run() {
  $('xErr').textContent = '';
  $('xGo').disabled = true;
  $('xGo').textContent = 'Preparing…';
  try {
    const {blob, name} = await ask('/api/export', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({folder_ids: [...picked], mode: mode(), pictures: $('xPictures').checked}),
    });
    saveBlob(blob, name);
    $('exporter').close();
    toast(`Saved ${name}`);
  } catch (error) {
    $('xErr').textContent = error.message;            // inside the window: a toast would hide behind it
  } finally {
    $('xGo').textContent = 'Export';
    drawSummary();
  }
}

export function initExport() {
  $('xTree').addEventListener('change', e => {
    const id = +e.target.dataset.id;
    for (const other of descendantIds(id)) {              // ticking a folder ticks everything inside it
      if (e.target.checked) picked.add(other); else picked.delete(other);
    }
    drawTree();
  });
  $('xAll').onclick = () => { picked = new Set(store.types.map(t => t.id)); drawTree(); };
  $('xNone').onclick = () => { picked = new Set(); drawTree(); };
  document.querySelectorAll('input[name="xmode"]').forEach(input => input.addEventListener('change', drawSummary));
  $('xGo').onclick = run;
}
