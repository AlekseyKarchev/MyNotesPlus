/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* Note templates: a few ready-made ones, and the ones the person saved. A template fills the title, the text and the tags of a NEW note. */
import { $, esc, toast } from './dom.js';
import { store } from './state.js';
import { Api } from './api.js';
import { confirmDelete } from './confirm.js';

const line = (text, bold) => `<div>${bold ? '<b>' + text + '</b>' : text}</div>`;
const gap = '<div><br></div>';

export const BUILT_IN = [
  {key: 'b:recipe', name: 'Recipe', title: 'Recipe: ', tags: ['recipe'],
    comment: line('Ingredients', true) + line('- ') + gap + line('Steps', true) + line('1. ') + gap + line('Time and notes', true) + line('')},
  {key: 'b:trip', name: 'Trip', title: 'Trip to ', tags: ['trip'],
    comment: line('Dates', true) + line('') + gap + line('Where to stay', true) + line('') + gap + line('Places to visit', true) + line('- ') + gap + line('Packing list', true) + line('- ')},
  {key: 'b:flight', name: 'Flight', title: 'Flight ', tags: ['trip', 'flight'],
    comment: line('Airline and flight number', true) + line('') + gap + line('From - To', true) + line('') + gap + line('Date and time', true) + line('') + gap + line('Booking code', true) + line('') + gap + line('Seat and baggage', true) + line('')},
  {key: 'b:meeting', name: 'Meeting notes', title: 'Meeting: ', tags: ['meeting'],
    comment: line('Date and people', true) + line('') + gap + line('Agenda', true) + line('- ') + gap + line('Decisions', true) + line('- ') + gap + line('Next steps', true) + line('- ')},
  {key: 'b:shopping', name: 'Shopping list', title: 'Shopping list', tags: ['shopping'],
    comment: line('☐ ') + line('☐ ') + line('☐ ') + line('☐ ')},
  {key: 'b:idea', name: 'Idea', title: 'Idea: ', tags: ['idea'],
    comment: line('What is it?', true) + line('') + gap + line('Why?', true) + line('') + gap + line('First step', true) + line('')},
];

export async function loadTemplates() {
  try { store.templates = (await Api.getTemplates()).templates; } catch { /* the message is on screen; only the ready-made ones are shown */ }
}

/* the list in the editor: no template, ready-made ones, saved ones */
export function drawTemplatePicker() {
  const mine = store.templates.map(t => `<option value="t:${t.id}">${esc(t.name)}</option>`).join('');
  $('fTemplate').innerHTML = '<option value="">Start from a template (optional)</option>' +
    `<optgroup label="Ready-made">${BUILT_IN.map(t => `<option value="${t.key}">${esc(t.name)}</option>`).join('')}</optgroup>` +
    (mine ? `<optgroup label="Mine">${mine}</optgroup>` : '');
  $('fTplDel').hidden = true;
}

const find = key => key.startsWith('b:') ? BUILT_IN.find(t => t.key === key) : store.templates.find(t => 't:' + t.id === key);

/* the person picked a template: it fills the empty fields, and the text when the text is empty or untouched */
export async function applyTemplate(key) {
  $('fTplDel').hidden = !key.startsWith('t:');
  const t = key && find(key);
  if (!t) return;
  const textEmpty = !$('rte').textContent.trim();
  if (!textEmpty && !confirm('Replace the text of this note with the template?')) { $('fTemplate').value = ''; $('fTplDel').hidden = true; return; }
  if (!$('fTitle').value.trim() || $('fTitle').value === store.edit.templateTitle) $('fTitle').value = t.title;
  store.edit.templateTitle = t.title;
  $('rte').innerHTML = t.comment;
  const tags = new Set($('fTags').value.split(',').map(x => x.trim()).filter(Boolean));
  (Array.isArray(t.tags) ? t.tags : []).forEach(x => tags.add(x));
  $('fTags').value = [...tags].join(', ');
}

/* "Save as template": the title, text and tags of the form become a template */
export async function saveAsTemplate() {
  const name = prompt('Name of the template', $('fTitle').value.trim().slice(0, 60));
  if (!name || !name.trim()) return;
  try {
    await Api.saveTemplate({name: name.trim(), title: $('fTitle').value.trim(), comment: $('rte').innerHTML, tags: $('fTags').value.split(',')});
    await loadTemplates();
    drawTemplatePicker();
    toast('Template saved');
  } catch { /* the server message is on screen */ }
}

export async function deleteTemplate() {
  const key = $('fTemplate').value;
  const t = key.startsWith('t:') ? find(key) : null;
  if (!t || !await confirmDelete(t.name, 'The template is deleted. Notes made from it stay.')) return;
  try { await Api.deleteTemplate(t.id); } catch { return; }
  await loadTemplates();
  drawTemplatePicker();
  toast('Template deleted');
}
