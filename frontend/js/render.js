/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* Draws the header, tabs, sub-folders and the list of notes. */
import { $, icon, esc, fixLink, fmtDate } from './dom.js';
import { store } from './state.js';
import { byId, tops, kids, pathOf, topOf, labelOf, visibleNotes, descendantIds, onAllNotes } from './selectors.js';
import { appointmentsHTML, upcomingCount } from './appointmentsView.js';
import { trashHTML } from './trash.js';
import { drawSide } from './side.js';
import { drawPaste } from './clipboard.js';
import { transcriptButton, snippetLine } from './transcriptView.js';

export function render() {
  if (store.sel && !byId(store.sel)) store.sel = null;
  if (store.viewRoot && !byId(store.viewRoot)) store.viewRoot = null;
  const top = store.sel ? topOf(store.sel) : null;
  const label = store.sel ? labelOf(store.sel) : pageName();
  const notes = visibleNotes();
  $('htitle').textContent = label;
  $('hcount').textContent = store.appsView ? upcomingCount() : store.trashView ? store.trash.length : notes.length;
  $('dNew').lastChild.textContent = store.appsView ? 'New appointment' : 'New note';
  $('hdot').style.setProperty('--c', top ? top.color : 'var(--line)');
  $('bColor').hidden = !top;
  $('bView').innerHTML = $('dView').innerHTML = icon(store.view === 'cards' ? 'rows' : 'grid');
  drawCrumb();
  drawSide();
  drawPaste();
  drawTabs(top);
  drawSubs(top);
  drawList(notes);
}

/* "Trip / Japan / Food": every folder name except the last one is a link to that folder */
const pageName = () => store.favView ? 'Favorites' : store.appsView ? 'Appointments' : store.trashView ? 'Trash' : 'All notes';

function drawCrumb() {
  const path = store.sel ? pathOf(store.sel) : [];
  $('crumb').innerHTML = path.length
    ? path.map((t, i) => i === path.length - 1
        ? `<span class="cur" dir="auto">${esc(t.name)}</span>`
        : `<button class="crumb-link" data-jump="${t.id}" dir="auto" title="Open ${esc(t.name)}">${esc(t.name)}</button>`).join('<span class="sep">/</span>')
    : `<span class="cur">${pageName()}</span>`;
}

function drawTabs(top) {
  $('tabs').style.borderBottomColor = top ? top.color : 'var(--line)';
  $('tabs').innerHTML =
    `<button class="tab all ${onAllNotes() ? 'on' : ''}" data-top="" aria-pressed="${onAllNotes()}">All</button>` +
    `<button class="tab fav ${store.favView ? 'on' : ''}" id="favTab" aria-pressed="${store.favView}">${icon('heart')}Favorites</button>` +
    `<button class="tab fav appt ${store.appsView ? 'on' : ''}" id="appsTab" aria-pressed="${store.appsView}">${icon('calendar')}Appointments</button>` +
    `<button class="tab fav trash ${store.trashView ? 'on' : ''}" id="trashTab" aria-pressed="${store.trashView}">${icon('trash')}Trash${store.trashCount ? ' ' + store.trashCount : ''}</button>` +
    tops().map(t => `<button class="tab ${top && t.id == top.id ? 'on' : ''}" data-top="${t.id}" aria-pressed="${!!top && t.id == top.id}" style="--c:${t.color}">${esc(t.name)}</button>`).join('') +
    `<button class="tab add" id="tabAdd" aria-label="Manage folders">${icon('folder')}</button>`;
}

/* one row of chips for every level that has sub-folders: sub-folders, then sub-sub-folders */
function drawSubs(top) {
  const path = store.sel ? pathOf(store.sel) : [];
  const rows = path.map((node, i) => ({node, list: kids(node.id), activeId: path[i + 1] ? path[i + 1].id : null}))
    .filter(r => r.list.length);
  $('subs').style.display = rows.length ? 'flex' : 'none';
  $('subs').style.setProperty('--c', top ? top.color : 'var(--line)');
  $('subs').innerHTML = rows.map(r => `<div class="subrow">
      <button class="sub ${r.activeId ? '' : 'on'}" data-sub="${r.node.id}" aria-pressed="${!r.activeId}">All ${esc(r.node.name)}</button>
      ${r.list.map(k => `<button class="sub ${k.id == r.activeId ? 'on' : ''}" data-sub="${k.id}" aria-pressed="${k.id == r.activeId}">${esc(k.name)}</button>`).join('')}
    </div>`).join('');
}

/* All notes (no search, not Favorites): the list of main folders, not the notes */
function foldersOnly() {
  return onAllNotes() && !store.full && store.query.trim() === '';
}

function folderCards(list = tops()) {
  if (!list.length) return '<div class="empty"><b>No folders yet</b>Tap the folder button to create the first one.</div>';
  return `<div class="folders">${list.map(t => {
    const ids = new Set(descendantIds(t.id));
    const count = store.notes.filter(n => ids.has(n.type_id)).length;
    const subs = kids(t.id).map(k => `<span class="fchip" dir="auto">${esc(k.name)}</span>`).join('');
    return `<button class="fcard" style="--c:${t.color}" data-open-folder="${t.id}">
      <span class="fname" dir="auto">${esc(t.name)}</span><span class="frename" role="button" tabindex="0" data-rename-folder="${t.id}" aria-label="Rename folder" title="Rename folder">${icon('edit')}</span><span class="frename fdelete" role="button" tabindex="0" data-delete-folder="${t.id}" aria-label="Delete folder" title="Delete folder">${icon('trash')}</span><span class="fcount">${count} ${count === 1 ? 'note' : 'notes'}</span>
      ${subs ? `<span class="fsubs">${subs}</span>` : ''}</button>`;
  }).join('')}</div>`;
}

function drawList(notes) {
  if (store.appsView) { $('list').innerHTML = appointmentsHTML(); return; }
  if (store.trashView) { $('list').innerHTML = trashHTML(); return; }
  if (foldersOnly()) { $('list').innerHTML = folderCards(); return; }
  const inner = store.sel && !store.full && store.query.trim() === '' ? kids(store.sel) : [];   // sub-folders of the open folder
  const head = tagBar() + (inner.length ? folderCards(inner) : '');
  drawNotes(notes, head);
}

/* all tags as chips; a tap shows only the notes with that tag */
function tagBar() {
  if (!store.tags.length) return '';
  return `<div class="tagbar" role="group" aria-label="Tags">${store.tags.map(t =>
    `<button class="tagchip ${store.tagFilter === t.tag ? 'on' : ''}" data-tag="${esc(t.tag)}" aria-pressed="${store.tagFilter === t.tag}" dir="auto">#${esc(t.tag)} <i>${t.count}</i></button>`).join('')}</div>`;
}

const tagChips = n => n.tags.length ? `<div class="tags">${n.tags.map(t => `<button class="tagchip ${store.tagFilter === t ? 'on' : ''}" data-tag="${esc(t)}" dir="auto">#${esc(t)}</button>`).join('')}</div>` : '';
const pinButton = (n, small) => `<button class="ib${small ? ' sm' : ''} pin${n.pinned ? ' on' : ''}" data-pin="${n.id}" aria-pressed="${n.pinned}" aria-label="${n.pinned ? 'Unpin' : 'Pin to the top'}" title="${n.pinned ? 'Unpin' : 'Pin to the top'}">${icon('pushpin')}</button>`;

function drawNotes(notes, head) {
  if (!notes.length) {
    const searching = store.query.trim() !== '' || !!store.tagFilter;
    const noFavs = !searching && !store.sel && store.favView;
    $('list').innerHTML = head + (searching
      ? '<div class="empty"><b>Nothing found</b>Try another word, or clear the search.</div>'
      : noFavs
        ? '<div class="empty"><b>No favorite notes yet</b>Tap the heart on a note to add it here.</div>'
      : head ? ''
      : store.sel && store.notes.length
        ? '<div class="empty"><b>This folder is empty</b>Tap + to add a note here, or drag one onto it.</div>'
        : '<div class="empty"><b>Nothing here yet</b>Tap the + button to add your first note.</div>');
    return;
  }
  $('list').innerHTML = head + (store.view === 'cards'
    ? `<div class="cards">${notes.map(cardHTML).join('')}</div>`
    : `<div class="rows"><div class="row head"><span class="hb">Type</span><span class="hrt">Title and text</span><span class="hl">Link</span><span class="hp">Pictures</span><span class="ha"></span></div>${notes.map(rowHTML).join('')}</div>`);
}

function cardHTML(n) {
  const t = topOf(n.type_id);
  const many = n.pictures.length > 1;
  const media = n.pictures.length
    ? `<div class="media"><div class="pics">${n.pictures.map(p => `<img class="pic" src="${p.url}" loading="lazy" alt="" draggable="false">`).join('')}</div>` +
      (many ? `<span class="pcount">1/${n.pictures.length}</span>` +
        `<button class="nav prev" data-slide="-1" aria-label="Previous picture">${icon('chev')}</button>` +
        `<button class="nav next" data-slide="1" aria-label="Next picture">${icon('chev')}</button>` +
        `<span class="dots">${n.pictures.map((_, i) => `<i class="${i ? '' : 'on'}"></i>`).join('')}</span>` : '') + '</div>'
    : '';
  return `<article class="card ${n.pinned ? 'pinned' : ''}" style="--c:${t.color}" draggable="true" data-drag-note="${n.id}">${media}
    <div class="body">
      <span class="badge">${esc(labelOf(n.type_id))}</span>
      <h3 dir="auto" class="editable" data-field="title" data-id="${n.id}" title="Click to edit the title">${esc(n.title)}</h3>
      <div class="comment editable" dir="auto" data-field="comment" data-id="${n.id}" title="Click to edit the text">${n.comment}</div>
      ${snippetLine(n)}
      ${tagChips(n)}
      <div class="acts">
        <span class="cdate" title="Created">${fmtDate(n.created)}</span>
        ${pinButton(n)}
        ${n.link ? `<a class="ib" href="${esc(fixLink(n.link))}" target="_blank" rel="noopener" aria-label="Open link">${icon('link')}</a>` : ''}
        <button class="ib fav ${n.favorite ? 'on' : ''}" data-fav="${n.id}" aria-pressed="${!!n.favorite}" aria-label="Favorite" title="Favorite">${icon('heart')}</button>
        ${transcriptButton(n)}
        <button class="ib" data-pdf-note="${n.id}" aria-label="Download PDF" title="Download PDF">${icon('download')}</button>
        <button class="ib" data-copy-note="${n.id}" aria-label="Copy note" title="Copy note">${icon('copy')}</button>
        <button class="ib" data-edit="${n.id}" aria-label="Edit note">${icon('edit')}</button>
        <button class="ib" data-del="${n.id}" aria-label="Delete note">${icon('trash')}</button>
      </div>
    </div></article>`;
}

/* comment HTML -> plain text for the short preview in rows view. Every line of the note stays on its own line. */
export function plainText(html) {
  const lines = html.replace(/<\/?(div|p)>|<br\s*\/?>/gi, '\n');
  const text = new DOMParser().parseFromString(lines, 'text/html').body.textContent;
  return text.split('\n').map(line => line.replace(/\s+/g, ' ').trim()).filter(Boolean).join('\n');
}

function rowHTML(n) {
  const t = topOf(n.type_id);
  const preview = plainText(n.comment);
  const thumbs = n.pictures.slice(0, 4).map((p, i) =>
    `<span class="thumb" data-max="${n.id}" data-pic="${i}"><img src="${p.url}" loading="lazy" alt="" draggable="false"></span>`).join('');
  const more = n.pictures.length > 4 ? `<span class="more" data-max="${n.id}" data-pic="4">+${n.pictures.length - 4}</span>` : '';
  const link = n.link
    ? `<a class="rlink" href="${esc(fixLink(n.link))}" target="_blank" rel="noopener" dir="ltr" title="${esc(n.link)}">${icon('link')}<span>${esc(n.link.replace(/^https?:\/\//i, ''))}</span></a>`
    : '';
  return `<div class="row ${n.pinned ? 'pinned' : ''}" role="button" tabindex="0" data-edit="${n.id}" draggable="true" data-drag-note="${n.id}" style="--c:${t.color}">
    <span class="badge">${esc(labelOf(n.type_id))}</span>
    <span class="rt">
      <span class="rtitle editable" dir="auto" data-field="title" data-id="${n.id}" title="Click to edit the title">${esc(n.title)}</span>
      ${preview ? `<span class="rprev editable" dir="auto" data-field="comment" data-id="${n.id}" title="Click to edit the text">${esc(preview)}</span>` : ''}
      ${snippetLine(n)}
      ${tagChips(n)}
      <span class="cdate" title="Created">${fmtDate(n.created)}</span>
    </span>
    ${link}
    <span class="rpics">${thumbs}${more}</span>
    <span class="ract">
      ${pinButton(n, true)}
      <button class="ib sm fav ${n.favorite ? 'on' : ''}" data-fav="${n.id}" aria-pressed="${!!n.favorite}" aria-label="Favorite" title="Favorite">${icon('heart')}</button>
      ${transcriptButton(n, true)}
      <button class="ib sm" data-pdf-note="${n.id}" aria-label="Download PDF" title="Download PDF">${icon('download')}</button>
      <button class="ib sm" data-copy-note="${n.id}" aria-label="Copy note" title="Copy note">${icon('copy')}</button>
      <button class="ib sm" data-del="${n.id}" aria-label="Delete note" title="Delete note">${icon('trash')}</button>
      <button class="ib sm" data-max="${n.id}" aria-label="Open bigger" title="Open bigger">${icon('expand')}</button>
    </span>
  </div>`;
}
