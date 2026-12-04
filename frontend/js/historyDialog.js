/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* The history of a note: the earlier states (title, link, text). One tap brings a state back. */
import { $, esc, toast, fmtDate } from './dom.js';
import { Api } from './api.js';
import { load } from './data.js';
import { askConfirm } from './confirm.js';

let current = null;       // {id, versions}

const plain = html => (new DOMParser().parseFromString(String(html).replace(/<\/?(div|p)>|<br\s*\/?>/gi, '\n'), 'text/html').body.textContent || '')
  .split('\n').map(x => x.trim()).filter(Boolean).join(' · ');

function draw() {
  const list = current.versions;
  $('histList').innerHTML = list.length
    ? list.map(v => `<article class="hist" data-version="${v.id}">
        <div class="hmain"><b dir="auto">${esc(v.title)}</b><span class="hwhen">${esc(fmtDate(v.saved))}</span>
          <p class="hprev" dir="auto">${esc(plain(v.comment).slice(0, 220)) || '<i>No text</i>'}</p>
          ${v.link ? `<span class="hlink" dir="ltr">${esc(v.link)}</span>` : ''}</div>
        <button class="btn" data-restore-version="${v.id}">Restore</button></article>`).join('')
    : '<div class="empty"><b>No earlier versions yet</b>When you change the title, text or link, the old state is kept here (the last 20).</div>';
}

export async function openHistory(noteId) {
  try { current = {id: noteId, versions: (await Api.getVersions(noteId)).versions}; } catch { return; }
  draw();
  if (!$('hist').open) $('hist').showModal();
}

export function initHistory() {
  $('histList').addEventListener('click', async e => {
    const button = e.target.closest('[data-restore-version]');
    if (!button || !current) return;
    const version = current.versions.find(v => v.id === +button.dataset.restoreVersion);
    if (!version || !await askConfirm({title: 'Bring back this version?', text: `"${version.title}" from ${fmtDate(version.saved)}. The text it has now is kept in the history too.`, ok: 'Yes, restore', cancel: 'No'})) return;
    try { await Api.restoreVersion(current.id, version.id); } catch { return; }
    const id = current.id;
    $('hist').close();
    toast('Version restored');
    await load();
    document.dispatchEvent(new CustomEvent('note:restored', {detail: id}));
  });
}
