/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* Drag and drop (mouse): drag a folder in the left tree onto another folder to move it there (with everything inside),
   drag a note card or row onto a folder to move the note. A folder can also be dropped on "Types" (or "Main root")
   to become a main folder. */
import { $, toast } from './dom.js';
import { store } from './state.js';
import { byId, descendantIds, depthOf, heightOf, MAX_DEPTH } from './selectors.js';
import { Api } from './api.js';
import { load } from './data.js';

let drag = null;     // {kind: 'note' | 'folder', id}
let busy = false;    // one move at a time
const TARGETS = '[data-drop-folder],[data-drop-main]';

function canDrop(target) {
  if (!drag) return false;
  if (target.hasAttribute('data-drop-main')) return drag.kind === 'folder' && !!byId(drag.id)?.parent_id;
  const to = +target.dataset.dropFolder;
  if (drag.kind === 'note') {
    const note = store.notes.find(n => n.id === drag.id);
    return !!note && note.type_id !== to;
  }
  if (to === drag.id || descendantIds(drag.id).includes(to)) return false;
  if (byId(drag.id)?.parent_id == to) return false;
  return depthOf(to) + heightOf(drag.id) <= MAX_DEPTH;
}

function clearMarks() {
  document.querySelectorAll('.drop-over').forEach(el => el.classList.remove('drop-over'));
}

async function dropOn(target) {
  if (busy) return;
  busy = true;
  const {kind, id} = drag;
  try {
    if (kind === 'note') {
      await Api.patchNote(id, {type_id: +target.dataset.dropFolder});
      toast('Note moved');
    } else if (target.hasAttribute('data-drop-main')) {
      await Api.moveType(id, null);
      toast('Folder is now a main folder');
    } else {
      const to = +target.dataset.dropFolder;
      await Api.moveType(id, to);
      store.open.add(to);
      toast('Folder moved');
    }
  } catch { return; }          // the server message is already on screen
  finally { busy = false; }
  await load();
}

export function initDnd() {
  document.addEventListener('dragstart', e => {
    const folder = e.target.closest?.('[data-drag-folder]');
    const note = e.target.closest?.('[data-drag-note]');
    if (!folder && !note) return;
    drag = folder ? {kind: 'folder', id: +folder.dataset.dragFolder} : {kind: 'note', id: +note.dataset.dragNote};
    e.dataTransfer.effectAllowed = 'move';
    e.dataTransfer.setData('text/plain', String(drag.id));          // Firefox needs some data to start a drag
    document.body.classList.add('dragging-' + drag.kind);
  });

  document.addEventListener('dragend', () => {
    drag = null;
    clearMarks();
    document.body.classList.remove('dragging-folder', 'dragging-note');
  });

  $('side').addEventListener('dragover', e => {
    const target = e.target.closest(TARGETS);
    clearMarks();
    if (target && canDrop(target)) {
      e.preventDefault();                                           // this is what allows the drop
      e.dataTransfer.dropEffect = 'move';
      target.classList.add('drop-over');
    }
  });

  $('side').addEventListener('dragleave', e => {
    if (!$('side').contains(e.relatedTarget)) clearMarks();
  });

  $('side').addEventListener('drop', e => {
    const target = e.target.closest(TARGETS);
    clearMarks();
    if (!target || !canDrop(target)) return;
    e.preventDefault();
    dropOn(target);
  });
}
