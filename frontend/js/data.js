/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* Loads everything from the server and redraws. */
import { Api } from './api.js';
import { store } from './state.js';
import { render } from './render.js';

export async function load() {
  const data = await Api.getData();
  store.types = data.types;
  store.notes = data.notes;
  store.tags = data.tags || [];
  store.trashCount = data.trash_count || 0;
  if (store.tagFilter && !store.tags.some(t => t.tag === store.tagFilter)) store.tagFilter = null;
  render();
  document.dispatchEvent(new Event('data:loaded'));
}
