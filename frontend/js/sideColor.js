/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* Left side, part 2: the color of the selected folder (8 presets + custom). */
import { $, esc } from './dom.js';
import { store, COLORS } from './state.js';
import { topOf } from './selectors.js';
import { Api } from './api.js';
import { load } from './data.js';

export function drawColor() {
  const top = store.sel ? topOf(store.sel) : null;
  if (!top) {
    $('sideColor').innerHTML = '<div class="slabel hint">Select a folder to change its color</div>';
    return;
  }
  $('sideColor').innerHTML = `<div class="scolor" style="--c:${top.color}">
      <div class="slabel">Color for ${esc(top.name)}</div>
      <div class="swrow">
        ${COLORS.map(c => `<button class="sw sm ${c.toLowerCase() === top.color.toLowerCase() ? 'on' : ''}" data-setcolor="${c}" style="--c:${c}" aria-label="${c}"></button>`).join('')}
        <label class="sw sm custom" aria-label="Custom color"><input type="color" value="${top.color}" data-customcolor></label>
      </div></div>`;
}

async function setColor(color) {
  if (!store.sel) return;
  await Api.updateType(topOf(store.sel).id, {color});
  await load();
}

export function initColor() {
  const part = $('sideColor');
  part.addEventListener('click', e => {
    const swatch = e.target.closest('[data-setcolor]');
    if (swatch) setColor(swatch.dataset.setcolor);
  });
  part.addEventListener('change', e => {
    if (e.target.dataset.customcolor !== undefined) setColor(e.target.value);
  });
}
