/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* Transcripts of YouTube / Facebook links: start, follow the progress, search inside them. */
import { Api } from './api.js';
import { toast } from './dom.js';
import { store } from './state.js';
import { render } from './render.js';
import { isActive } from './transcriptView.js';

let timer = null;
let searchTimer = null;
let searchToken = 0;

const changed = id => document.dispatchEvent(new CustomEvent('transcripts:changed', {detail: id}));

/* ask the server about every transcript until none is waiting or working any more */
function follow() {
  clearTimeout(timer);
  if (!store.notes.some(isActive)) return;
  timer = setTimeout(async () => {
    try {
      const {transcripts} = await Api.getTranscripts();
      let redraw = false;
      for (const n of store.notes) {
        const fresh = transcripts[n.id] || null;
        if (JSON.stringify(fresh) !== JSON.stringify(n.transcript || null)) {
          const finished = isActive(n) && fresh && !['queued', 'working'].includes(fresh.status);
          n.transcript = fresh;
          redraw = true;
          changed(n.id);
          if (finished) toast(fresh.status === 'done' ? `Transcript ready: ${n.title}` : `Transcript failed: ${fresh.error || n.title}`);
        }
      }
      if (redraw) render();
    } catch { /* offline for a moment: try again */ }
    follow();
  }, 3000);
}

export async function startTranscript(id) {
  const n = store.notes.find(x => x.id === id);
  if (!n || isActive(n)) return;
  const reply = await Api.startTranscript(id);
  n.transcript = {status: reply.status, source: '', language: '', error: '', size: 0};
  toast('Making the transcript. You can keep working');
  render();
  changed(id);
  follow();
}

export async function removeTranscript(id) {
  await Api.deleteTranscript(id);
  const n = store.notes.find(x => x.id === id);
  if (n) n.transcript = null;
  render();
  changed(id);
}

/* search: the words are also looked up in the transcripts (on the server), a moment after typing stops */
export function searchTranscripts() {
  clearTimeout(searchTimer);
  const query = store.query.trim();
  const token = ++searchToken;
  if (query.length < 2) {
    if (store.hits.size) { store.hits = new Map(); render(); }
    return;
  }
  searchTimer = setTimeout(async () => {
    try {
      const {hits} = await Api.search(query);
      if (token !== searchToken) return;                      // a newer search started meanwhile
      store.hits = new Map(hits.map(h => [h.note_id, h.snippet]));
      render();
    } catch { /* the notes themselves are still searched on this device */ }
  }, 250);
}

export function initTranscripts() {
  follow();
  document.addEventListener('data:loaded', follow);
}
