/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* A modal "are you sure?" window. Resolves true on OK, false on Cancel / Esc. */
import { $ } from './dom.js';

/* "Are you sure you want to delete <name>?" Yes / No. Resolves true only on Yes (No, Esc or a tap outside = false: nothing is deleted). */
export function confirmDelete(name, text = '') {
  return askConfirm({title: `Are you sure you want to delete "${name}"?`, text, ok: 'Yes, delete', cancel: 'No'});
}

export function askConfirm({title, text = '', ok = 'OK', cancel = 'Cancel'}) {
  return new Promise(resolve => {
    const dialog = $('confirm');
    $('confirmTitle').textContent = title;
    $('confirmText').textContent = text;
    $('confirmOk').textContent = ok;
    $('confirmCancel').textContent = cancel;
    let answer = false;
    $('confirmOk').onclick = () => { answer = true; dialog.close(); };
    $('confirmCancel').onclick = () => dialog.close();
    dialog.addEventListener('close', () => resolve(answer), {once: true});
    dialog.showModal();
    $('confirmOk').focus();
  });
}
