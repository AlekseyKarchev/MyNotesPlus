/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* Small DOM helpers shared by every module. */
export const $ = id => document.getElementById(id);
export const icon = name => `<svg class="i"><use href="#i-${name}"/></svg>`;
export const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
/* the server stores UTC "2026-12-01 14:36:00"; show it in the local time of the device. Read only: no form changes it. */
export function fmtDate(created) {
  const d = new Date(String(created).replace(' ', 'T') + 'Z');
  return isNaN(d) ? '' : d.toLocaleString([], {year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'});
}
export const fixLink = u => /^https?:\/\//i.test(u) ? u : 'https://' + u;

export function toast(text) {
  const t = $('toast');
  if (!t) return;                    // pages without a message area (the users page shows errors itself)
  t.textContent = text;
  t.style.display = 'block';
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { t.style.display = 'none'; }, 3000);
}
