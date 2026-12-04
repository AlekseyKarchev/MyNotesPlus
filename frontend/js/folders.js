/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* The folder manager sheet: rename, add, delete folders and sub-folders. */
import { $, icon, esc } from './dom.js';
import { store } from './state.js';
import { byId, tops, kids, nextColor, descendantIds, MAX_DEPTH } from './selectors.js';
import { Api } from './api.js';
import { confirmDelete } from './confirm.js';
import { load } from './data.js';
import { openColors } from './colors.js';

export function openFolders() { drawFolders(); $('folders').showModal(); }

function nodeHTML(t, level) {
  const row = level === 1
    ? `<div class="frow">
        <button class="swatch" data-color="${t.id}" aria-label="Change color"></button>
        <input data-name="${t.id}" value="${esc(t.name)}" dir="auto" aria-label="Folder name">
        <button class="ib" data-delt="${t.id}" aria-label="Delete folder">${icon('trash')}</button>
      </div>`
    : `<div class="frow sub" style="--d:${level - 1}">
        <input data-name="${t.id}" value="${esc(t.name)}" dir="auto" aria-label="Sub-folder name">
        <button class="ib" data-delt="${t.id}" aria-label="Delete sub-folder">${icon('trash')}</button>
      </div>`;
  const add = level < MAX_DEPTH
    ? `<div class="frow sub" style="--d:${level}"><input data-newsub="${t.id}" placeholder="New sub-folder, then Enter" enterkeyhint="done"></div>` : '';
  return row + kids(t.id).map(k => nodeHTML(k, level + 1)).join('') + add;
}

export function drawFolders() {
  $('foldList').innerHTML = tops().map(t => `<section class="fold" style="--c:${t.color}">${nodeHTML(t, 1)}</section>`).join('');
}

export function initFolders() {
  // a color was changed in the color sheet: refresh the folder list if it is open
  document.addEventListener('folders:changed', () => { if ($('folders').open) drawFolders(); });

  $('foldList').addEventListener('change', async e => {
    const el = e.target;
    if (!el.dataset.name) return;
    const name = el.value.trim();
    if (!name) return drawFolders();
    try { await Api.updateType(el.dataset.name, {name}); await load(); }
    catch { /* duplicate name etc: message is shown, put the old name back */ }
    drawFolders();
  });

  $('foldList').addEventListener('keydown', async e => {
    if (e.key !== 'Enter' || !e.target.dataset.newsub) return;
    const name = e.target.value.trim();
    if (!name) return;
    try { await Api.createType({name, parent_id: +e.target.dataset.newsub}); await load(); }
    catch { return; }   // keep what the user typed
    drawFolders();
  });

  $('foldList').addEventListener('click', async e => {
    const c = e.target.closest('[data-color]');
    if (c) return openColors(+c.dataset.color);
    const d = e.target.closest('[data-delt]');
    if (!d) return;
    const id = +d.dataset.delt, ids = descendantIds(id);
    const count = store.notes.filter(n => ids.includes(n.type_id)).length;
    if (!await confirmDelete(byId(id).name, `${count} note${count === 1 ? '' : 's'} and all sub-folders inside it will be deleted too.`)) return;
    await Api.deleteType(id);
    await load();
    drawFolders();
  });

  $('newFolder').addEventListener('keydown', async e => {
    if (e.key !== 'Enter') return;
    const name = e.target.value.trim();
    if (!name) return;
    const color = nextColor();
    try { await Api.createType({name, color}); await load(); }
    catch { return; }
    e.target.value = '';
    drawFolders();
  });
}
