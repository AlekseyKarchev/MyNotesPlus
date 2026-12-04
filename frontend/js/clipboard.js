/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* Copy / Paste with buttons. Copy a note (card, row or big view) or a whole folder (tree), open the target
   folder and press Paste: the copy is made on the server (pictures included), the original stays where it is. */
import { $, toast } from './dom.js';
import { store } from './state.js';
import { labelOf } from './selectors.js';
import { Api } from './api.js';
import { load } from './data.js';
import { render } from './render.js';

const short = text => text.length > 24 ? text.slice(0, 23) + '…' : text;

export function copyNote(id) {
  const note = store.notes.find(n => n.id === id);
  if (!note) return;
  store.clip = {kind: 'note', id, label: note.title};
  toast(`Copied "${short(note.title)}". Open a folder and press Paste`);
  render();
}

export function copyFolder(id) {
  store.clip = {kind: 'folder', id, label: labelOf(id)};
  toast(`Copied folder "${short(labelOf(id))}". Open the target folder and press Paste`);
  render();
}

/* the text of the Paste buttons, '' when nothing is copied */
export function pasteLabel() {
  const clip = store.clip;
  if (!clip) return '';
  return `Paste ${clip.kind} "${short(clip.label)}"`;
}

export function drawPaste() {
  const label = pasteLabel();
  for (const id of ['dPaste', 'bPaste', 'sPaste']) {
    const button = $(id);
    if (!button) continue;
    button.hidden = !label;
    button.title = label;
    button.setAttribute('aria-label', label || 'Paste');
  }
  if ($('dPasteLabel')) $('dPasteLabel').textContent = store.clip ? `Paste ${store.clip.kind}` : 'Paste';
}

let pasting = false;      // a second click while the first paste is running must not paste again

export async function paste() {
  const clip = store.clip;
  if (!clip || pasting) return;
  pasting = true;
  try {
    if (clip.kind === 'note') {
      if (!store.sel) return toast('Open a folder first, then press Paste');
      await Api.copyNote(clip.id, store.sel);
      toast('Note pasted');
    } else {
      const result = await Api.copyType(clip.id, store.sel);      // no folder open = as a main folder
      if (store.sel) store.open.add(store.sel);
      toast(`Folder pasted (${result.notes} note${result.notes === 1 ? '' : 's'})`);
    }
    await load();
  } catch (error) {
    if (error.status === 404) { store.clip = null; render(); }     // the copied note / folder no longer exists
  } finally {
    pasting = false;
  }
}
