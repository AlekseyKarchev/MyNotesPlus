/* A big window for one note: all fields, a large picture gallery. Opened with the "maximize" button in rows view. */
import { $, esc, icon, fixLink } from './dom.js';
import { store } from './state.js';
import { topOf, labelOf } from './selectors.js';
import { openEditor } from './editor.js';
import { copyNote } from './clipboard.js';
import { downloadNote } from './export.js';

const view = {id: null, index: 0};
const note = () => store.notes.find(n => n.id === view.id);

function drawGallery(n) {
  const pics = n.pictures;
  if (!pics.length) { $('vGallery').innerHTML = ''; return; }
  view.index = Math.min(Math.max(view.index, 0), pics.length - 1);
  const many = pics.length > 1;
  $('vGallery').innerHTML = `
    <div class="vmain">
      <img src="${pics[view.index].url}" alt="">
      ${many ? `<span class="pcount">${view.index + 1}/${pics.length}</span>
        <button class="nav prev" data-vnav="-1" aria-label="Previous picture">${icon('chev')}</button>
        <button class="nav next" data-vnav="1" aria-label="Next picture">${icon('chev')}</button>` : ''}
    </div>
    ${many ? `<div class="vthumbs">${pics.map((p, i) =>
      `<button class="${i === view.index ? 'on' : ''}" data-vpic="${i}" aria-label="Picture ${i + 1}"><img src="${p.url}" alt=""></button>`).join('')}</div>` : ''}`;
}

function draw() {
  const n = note();
  const t = topOf(n.type_id);
  $('viewer').style.setProperty('--c', t.color);
  $('vBadge').textContent = labelOf(n.type_id);
  $('vTitle').textContent = n.title;
  const link = $('vLink');
  link.hidden = !n.link;
  if (n.link) {
    link.href = fixLink(n.link);
    link.innerHTML = icon('link') + `<span>${esc(n.link)}</span>`;
  }
  drawGallery(n);
  $('vText').innerHTML = n.comment;
}

export function openViewer(id, index = 0) {
  view.id = id;
  view.index = index;
  if (!note()) return;
  draw();
  $('viewer').showModal();
  $('viewer').scrollTop = 0;
}

function step(delta) {
  const n = note();
  if (!n || n.pictures.length < 2) return;
  view.index = (view.index + delta + n.pictures.length) % n.pictures.length;
  drawGallery(n);
}

export function initViewer() {
  const dialog = $('viewer');
  dialog.addEventListener('click', e => {
    const nav = e.target.closest('[data-vnav]');
    if (nav) return step(+nav.dataset.vnav);
    const pic = e.target.closest('[data-vpic]');
    if (pic) { view.index = +pic.dataset.vpic; return drawGallery(note()); }
    if (e.target.closest('#vEdit')) { dialog.close(); openEditor(view.id); }
    if (e.target.closest('#vPdf')) return downloadNote(view.id);
    if (e.target.closest('#vCopy')) { dialog.close(); copyNote(view.id); }   // close first: the message shows behind an open window
  });
  dialog.addEventListener('keydown', e => {
    if (e.key === 'ArrowRight') step(1);
    if (e.key === 'ArrowLeft') step(-1);
  });
}
