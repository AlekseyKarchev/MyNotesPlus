/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* The Trash page: deleted notes can be restored for 30 days, or deleted for good. */
import { $, esc, toast, fmtDate } from './dom.js';
import { Api } from './api.js';
import { store } from './state.js';
import { render } from './render.js';
import { load } from './data.js';
import { confirmDelete } from './confirm.js';

export function trashHTML() {
  const notes = store.trash;
  const head = `<div class="trashbar"><span>Deleted notes stay here for 30 days. Then they are deleted for good, with their pictures.</span>
      ${notes.length ? '<button class="btn" id="trashEmpty">Empty trash</button>' : ''}</div>`;
  if (!notes.length) return head + '<div class="empty"><b>The trash is empty</b>Deleted notes appear here, and you can bring them back.</div>';
  return head + '<div class="trashlist">' + notes.map(n => `<article class="trashrow" data-trash="${n.id}">
      <div class="trashmain">
        <h3 dir="auto">${esc(n.title)}</h3>
        <div class="trashmeta">Deleted ${esc(fmtDate(n.deleted_at))}${n.pictures.length ? ' · ' + n.pictures.length + ' picture' + (n.pictures.length === 1 ? '' : 's') : ''}</div>
      </div>
      <button class="btn" data-trash-restore="${n.id}">Restore</button>
      <button class="ib" data-trash-forever="${n.id}" aria-label="Delete for good" title="Delete for good"><svg class="i"><use href="#i-trash"/></svg></button>
    </article>`).join('') + '</div>';
}

async function loadTrash() {
  try { store.trash = (await Api.getTrash()).notes; store.trashCount = store.trash.length; render(); } catch { /* the message is on screen */ }
}

export function initTrash() {
  document.addEventListener('trash:show', loadTrash);
  $('list').addEventListener('click', async e => {
    if (!store.trashView) return;
    const restore = e.target.closest('[data-trash-restore]');
    if (restore) {
      try { await Api.restoreNote(+restore.dataset.trashRestore); } catch { return; }
      toast('Restored');
      await load();
      return loadTrash();
    }
    const forever = e.target.closest('[data-trash-forever]');
    if (forever) {
      const id = +forever.dataset.trashForever, n = store.trash.find(x => x.id === id);
      if (!n || !await confirmDelete(n.title, 'This note and its pictures are deleted for good. It cannot be restored.')) return;
      try { await Api.purgeNote(id); } catch { return; }
      toast('Deleted for good');
      await load();
      return loadTrash();
    }
    if (e.target.closest('#trashEmpty')) {
      if (!await confirmDelete('the whole trash', `${store.trash.length} note${store.trash.length === 1 ? '' : 's'} and their pictures are deleted for good.`)) return;
      try { await Api.emptyTrash(); } catch { return; }
      toast('Trash emptied');
      await load();
      loadTrash();
    }
  });
}
