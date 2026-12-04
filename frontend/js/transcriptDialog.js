/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* The transcript in a window of its own: read it (links are clickable, searched words are marked), correct it, copy it. */
import { confirmDelete } from './confirm.js';
import { $, esc, toast } from './dom.js';
import { store } from './state.js';
import { Api } from './api.js';
import { render } from './render.js';
import { canTranscribe, highlight, isActive } from './transcriptView.js';
import { startTranscript, removeTranscript } from './transcripts.js';

const SOURCES = {'manual': 'written by you', 'captions': 'subtitles', 'auto-captions': 'automatic subtitles', 'speech': 'speech recognition', 'screen': 'text on screen'};
const win = {id: null, text: '', editing: false};
const note = () => store.notes.find(n => n.id === win.id);

async function fetchText() {
  const n = note();
  win.text = '';
  if (n && n.transcript && n.transcript.status === 'done') {
    const id = win.id;
    try {
      const got = await Api.getTranscript(id);
      if (win.id === id) win.text = got.text;
    } catch { /* the message is already on screen */ }
  }
}

function draw() {
  const n = note();
  if (!n) return $('tdialog').close();
  const t = n.transcript;
  const state = t ? t.status : 'none';
  const fromLink = !!n.link && canTranscribe(n.link);
  $('tdTitle').textContent = n.title;
  $('tdMeta').textContent = state === 'done' ? [SOURCES[t.source], t.language].filter(Boolean).join(' · ') : '';
  $('tdMsg').hidden = state === 'done' || win.editing;
  $('tdMsg').textContent = {
    none: fromLink ? 'No transcript yet. Make it from the link, or write your own text.' : 'No text yet. Write your own text.',
    queued: 'Waiting in line…',
    working: 'Making the transcript. The text will appear here by itself.',
    error: t && t.error ? t.error : 'The transcript failed.',
    done: '',
  }[state];
  $('tdView').hidden = win.editing || state !== 'done';
  $('tdView').innerHTML = highlight(win.text, store.query);
  $('tdEdit').hidden = !win.editing;
  const busy = isActive(n);
  $('tdWrite').hidden = win.editing || busy;
  $('tdWrite').textContent = state === 'done' ? 'Edit' : 'Write text';
  $('tdSave').hidden = $('tdCancel').hidden = !win.editing;
  $('tdCopy').hidden = win.editing || state !== 'done';
  $('tdStart').hidden = win.editing || !fromLink;
  $('tdStart').disabled = busy;
  $('tdStart').textContent = state === 'done' ? 'Transcribe again' : state === 'error' ? 'Try again' : 'Transcribe this link';
  $('tdDelete').hidden = win.editing || !t || busy;
}

export async function openTranscript(id) {
  win.id = id;
  win.editing = false;
  await fetchText();
  draw();
  if (!$('tdialog').open) $('tdialog').showModal();
  $('tdialog').scrollTop = 0;
}

async function save() {
  const text = $('tdEdit').value.trim();
  if (!text) return toast('The text is empty. Use Delete to remove the transcript');
  $('tdSave').disabled = true;
  try {
    await Api.writeTranscript(win.id, text);
    const n = note();
    if (n) n.transcript = {status: 'done', source: 'manual', language: '', error: '', size: text.length};
    win.text = text;
    win.editing = false;
    toast('Saved');
    render();
    document.dispatchEvent(new CustomEvent('transcripts:changed', {detail: win.id}));
    draw();
  } catch { /* the server message is already on screen */ }
  finally { $('tdSave').disabled = false; }
}

export function initTranscriptDialog() {
  const dialog = $('tdialog');
  $('tdWrite').onclick = () => { win.editing = true; $('tdEdit').value = win.text; draw(); $('tdEdit').focus(); };
  $('tdCancel').onclick = () => { win.editing = false; draw(); };
  $('tdSave').onclick = save;
  $('tdStart').onclick = () => startTranscript(win.id);
  $('tdDelete').onclick = async () => { if (await confirmDelete('this transcript', 'The note stays.')) { await removeTranscript(win.id); win.text = ''; draw(); } };
  $('tdCopy').onclick = async () => {
    try { await navigator.clipboard.writeText(win.text); toast('Text copied'); } catch { toast('Cannot copy here. Select the text and copy it'); }
  };
  document.addEventListener('transcripts:changed', async e => {          // progress or a change made somewhere else
    if (!dialog.open || e.detail !== win.id || win.editing) return;
    await fetchText();
    draw();
  });
}
