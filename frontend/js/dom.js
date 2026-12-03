/* Small DOM helpers shared by every module. */
export const $ = id => document.getElementById(id);
export const icon = name => `<svg class="i"><use href="#i-${name}"/></svg>`;
export const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
export const fixLink = u => /^https?:\/\//i.test(u) ? u : 'https://' + u;

export function toast(text) {
  const t = $('toast');
  if (!t) return;                    // pages without a message area (the users page shows errors itself)
  t.textContent = text;
  t.style.display = 'block';
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { t.style.display = 'none'; }, 3000);
}
