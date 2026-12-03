/* A modal "are you sure?" window. Resolves true on OK, false on Cancel / Esc. */
import { $ } from './dom.js';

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
