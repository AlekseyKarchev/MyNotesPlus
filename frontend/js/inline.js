/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* Edit ONE field of a note right where it is shown (cards view and rows view), without opening the full editor.
   Click the title or the text. Enter saves (Ctrl/Cmd+Enter for the text). Esc cancels. Leaving the field saves too.
   It sends only that field: PATCH /api/notes/{id}. */
import { $, toast } from './dom.js';
import { store } from './state.js';
import { Api } from './api.js';
import { plainText } from './render.js';

let active = null;   // {el, field, id, original, done}

const noteOf = id => store.notes.find(n => n.id === id);

/* put the saved value into the element: the rows view shows a short plain-text preview of the text */
function show(el, field, note) {
  if (!note) return;
  if (field === 'title') el.textContent = note.title;
  else if (el.classList.contains('rprev')) el.textContent = plainText(note.comment);
  else el.innerHTML = note.comment;
}

function caretToEnd(el) {
  const range = document.createRange();
  range.selectNodeContents(el);
  range.collapse(false);
  const selection = getSelection();
  selection.removeAllRanges();
  selection.addRange(range);
}

function start(el) {
  if (active || store.full) return;
  const field = el.dataset.field;
  const id = +el.dataset.id;
  const note = noteOf(id);
  if (!note) return;
  if (field === 'comment') el.innerHTML = note.comment;       // the full formatted text, also in the rows view
  active = {el, field, id, original: field === 'title' ? el.textContent : el.innerHTML, done: false};
  const holder = el.closest('[draggable]');
  if (holder) { holder.draggable = false; active.holder = holder; }   // so selecting text does not drag the card
  el.contentEditable = 'true';
  el.classList.add('editing');
  el.focus();
  caretToEnd(el);
}

function finish(restore) {
  const {el, field, id} = active;
  if (restore) show(el, field, noteOf(id));
  el.contentEditable = 'false';
  el.classList.remove('editing', 'saving');
  if (active.holder) active.holder.draggable = true;
  active = null;
}

function cancel() {
  if (!active || active.done) return;
  active.done = true;
  finish(true);
}

async function commit() {
  if (!active || active.done) return;
  active.done = true;
  const {el, field, id, original} = active;
  const value = field === 'title' ? el.textContent.replace(/\s+/g, ' ').trim() : el.innerHTML;
  if (value === original) return finish(true);
  if (field === 'title' && !value) { toast('Enter a title'); return finish(true); }

  el.contentEditable = 'false';
  el.classList.add('saving');
  try {
    const {note} = await Api.patchNote(id, {[field]: value});
    const index = store.notes.findIndex(n => n.id === id);
    if (index >= 0) store.notes[index] = note;
    show(el, field, note);
    el.classList.remove('editing', 'saving');
    if (active.holder) active.holder.draggable = true;
    active = null;
    toast('Saved');
  } catch {
    finish(true);       // the server message is already on screen: put the old text back
  }
}

export function initInline() {
  const list = $('list');

  list.addEventListener('click', e => {
    const el = e.target.closest('[data-field]');
    if (el && !el.isContentEditable) start(el);
  });

  list.addEventListener('keydown', e => {
    if (!active || e.target !== active.el) return;
    e.stopPropagation();                                      // typing in a field must not trigger the row
    if (e.key === 'Escape') { e.preventDefault(); return cancel(); }
    if (e.key !== 'Enter' || e.isComposing) return;
    if (active.field === 'title' || e.ctrlKey || e.metaKey) { e.preventDefault(); commit(); }
  });

  list.addEventListener('focusout', e => {
    if (active && e.target === active.el) commit();
  });

  /* paste as plain text, like in the note editor */
  list.addEventListener('paste', e => {
    if (!active || e.target !== active.el) return;
    e.preventDefault();
    document.execCommand('insertText', false, e.clipboardData.getData('text/plain'));
  });
}
