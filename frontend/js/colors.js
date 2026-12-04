/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* The color picker sheet: 8 presets and a custom color. */
import { $ } from './dom.js';
import { COLORS } from './state.js';
import { byId } from './selectors.js';
import { Api } from './api.js';
import { load } from './data.js';

export function openColors(typeId) {
  const t = byId(typeId);
  $('colorTitle').textContent = 'Color for ' + t.name;
  $('swatches').innerHTML =
    COLORS.map(c => `<button class="sw ${c.toLowerCase() === t.color.toLowerCase() ? 'on' : ''}" data-pick="${c}" style="--c:${c}" aria-label="${c}"></button>`).join('') +
    `<label class="sw custom" aria-label="Custom color"><input type="color" value="${t.color}" data-custom></label>`;
  $('swatches').dataset.type = typeId;
  $('colors').showModal();
}

async function setColor(color) {
  await Api.updateType($('swatches').dataset.type, {color});
  $('colors').close();
  await load();
  document.dispatchEvent(new Event('folders:changed'));
}

export function initColors() {
  $('swatches').addEventListener('click', e => { const b = e.target.closest('[data-pick]'); if (b) setColor(b.dataset.pick); });
  $('swatches').addEventListener('change', e => { if (e.target.dataset.custom !== undefined) setColor(e.target.value); });
}
