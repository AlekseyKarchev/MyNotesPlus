/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* A big window for one note: all fields, a large picture gallery. Opened with the "maximize" button in rows view. */
import { $, esc, icon, fixLink, fmtDate } from './dom.js';
import { store } from './state.js';
import { topOf, labelOf } from './selectors.js';
import { openEditor } from './editor.js';
import { copyNote } from './clipboard.js';
import { downloadNote } from './export.js';
import { Api } from './api.js';
import { canTranscribe, highlight, isActive } from './transcriptView.js';
import { startTranscript, removeTranscript } from './transcripts.js';
import { openTranscript } from './transcriptDialog.js';
import { openHistory } from './historyDialog.js';

const view = {id: null, index: 0, text: null, textFor: null};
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
  $('vDate').textContent = 'Created ' + fmtDate(n.created);
  const link = $('vLink');
  link.hidden = !n.link;
  if (n.link) {
    link.href = fixLink(n.link);
    link.innerHTML = icon('link') + `<span>${esc(n.link)}</span>`;
  }
  $('vTags').innerHTML = n.tags.map(t => `<span class="tagchip" dir="auto">#${esc(t)}</span>`).join('');
  drawGallery(n);
  $('vText').innerHTML = n.comment;
}

const SOURCES = {'manual': 'written by you', 'captions': 'subtitles', 'auto-captions': 'automatic subtitles', 'speech': 'speech recognition', 'screen': 'text on screen'};

/* the transcript part of the window: what can be done now, and the text */
async function drawTranscript() {
  const n = note();
  const box = $('vTrans');
  const fromLink = !!n && !!n.link && canTranscribe(n.link);
  box.hidden = !n || (!fromLink && !n.transcript);
  $('vtStart').hidden = !fromLink;
  if (box.hidden) return;
  const t = n.transcript;
  const state = t ? t.status : 'none';
  const start = $('vtStart');
  start.textContent = state === 'done' ? 'Transcribe again' : state === 'error' ? 'Try again' : 'Transcribe this link';
  start.disabled = isActive(n);
  $('vtDelete').hidden = !t || isActive(n);
  $('vtMeta').textContent = state === 'done' ? [SOURCES[t.source], t.language].filter(Boolean).join(' · ') : '';
  $('vtState').textContent = {
    none: 'Make a text from the video of this link. Then you can search for words that are said in it.',
    queued: 'Waiting in line…',
    working: 'Making the transcript. It can take a few minutes for a long video.',
    error: t && t.error ? t.error : 'The transcript failed.',
    done: '',
  }[state];
  $('vtState').hidden = state === 'done';
  const text = $('vtText');
  text.hidden = state !== 'done';
  if (state !== 'done') { view.text = null; return; }
  if (view.textFor !== n.id || view.text === null || view.stamp !== t.size) {
    text.textContent = 'Loading…';
    const id = n.id;
    try {
      const got = await Api.getTranscript(id);
      if (view.id !== id) return;
      view.text = got.text; view.textFor = id; view.stamp = t.size;
    } catch { return; }
  }
  text.innerHTML = highlight(view.text, store.query);
}

export function openViewer(id, index = 0, toTranscript = false) {
  view.id = id;
  view.index = index;
  if (!note()) return;
  draw();
  drawTranscript();
  $('viewer').showModal();
  $('viewer').scrollTop = 0;
  if (toTranscript) $('vTrans').scrollIntoView({block: 'start'});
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
    if (e.target.closest('#vHist')) return openHistory(view.id);
    if (e.target.closest('#vtOpen')) return openTranscript(view.id);
    if (e.target.closest('#vtStart')) return startTranscript(view.id);
    if (e.target.closest('#vtDelete')) return removeTranscript(view.id);
    if (e.target.closest('#vPdf')) return downloadNote(view.id);
    if (e.target.closest('#vCopy')) { dialog.close(); copyNote(view.id); }   // close first: the message shows behind an open window
  });
  document.addEventListener('note:restored', e => { if (dialog.open && e.detail === view.id && note()) { view.text = null; draw(); drawTranscript(); } });
  document.addEventListener('transcripts:changed', e => { if (dialog.open && e.detail === view.id) { view.text = null; drawTranscript(); } });
  dialog.addEventListener('keydown', e => {
    if (e.key === 'ArrowRight') step(1);
    if (e.key === 'ArrowLeft') step(-1);
  });
}
