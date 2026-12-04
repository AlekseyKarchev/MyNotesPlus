/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* What the Appointments page looks like (only builds HTML; appointments.js reacts to taps). */
import { icon, esc } from './dom.js';
import { store } from './state.js';

const COLORS = {doctor: '#1D9E75', dentist: '#1D9E75', meeting: '#378ADD', other: '#7F77DD'};
const PALETTE = ['#D4537E', '#BA7517', '#D85A30', '#639922', '#E24B4A', '#378ADD', '#1D9E75', '#7F77DD'];
/* a known type has its color; any other word gets one of the palette colors, always the same for the same word */
const kindColor = kind => {
  const key = (kind || 'other').trim().toLowerCase();
  if (COLORS[key]) return COLORS[key];
  let sum = 0;
  for (const ch of key) sum = (sum * 31 + ch.charCodeAt(0)) % 997;
  return PALETTE[sum % PALETTE.length];
};

const label = kind => { const k = (kind || 'other').trim(); return k.charAt(0).toUpperCase() + k.slice(1); };

export const isPast = a => new Date(a.starts_at) < new Date();
export const upcomingCount = () => store.appointments.filter(a => !a.done && !isPast(a)).length;

/* "Mon, 24 Dec 2030, 10:30" in the time zone the time was chosen in */
export function whenText(a) {
  try {
    return new Date(a.starts_at).toLocaleString([], {weekday: 'short', day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit', timeZone: a.tz});
  } catch { return a.date + ' ' + a.time; }
}

export function remindText(minutes) {
  if (minutes === null || minutes === undefined) return '';
  if (minutes === 0) return 'Reminder at the start';
  if (minutes === 1) return 'Reminder 1 minute before';
  if (minutes % 1440 === 0) return `Reminder ${minutes / 1440} day${minutes === 1440 ? '' : 's'} before`;
  if (minutes % 60 === 0) return `Reminder ${minutes / 60} hour${minutes === 60 ? '' : 's'} before`;
  return `Reminder ${minutes} min before`;
}

/* which part of the list: Today, Tomorrow, This week, Later, Past */
function group(a) {
  if (a.done || isPast(a)) return 'Past';
  const start = new Date(a.starts_at), now = new Date();
  const day = d => new Date(d.getFullYear(), d.getMonth(), d.getDate());
  const days = Math.round((day(start) - day(now)) / 86400000);
  return days <= 0 ? 'Today' : days === 1 ? 'Tomorrow' : days <= 7 ? 'This week' : 'Later';
}

const mapLink = address => 'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent(address);

function cardHTML(a) {
  const past = group(a) === 'Past';
  return `<article class="appt-card ${a.done ? 'done' : ''} ${past ? 'past' : ''}" style="--c:${kindColor(a.kind)}" data-appt="${a.id}">
    <div class="appt-main">
      <span class="badge" dir="auto">${esc(label(a.kind))}</span>
      <div class="appt-when">${esc(whenText(a))}</div>
      <h3 dir="auto">${esc(a.title)}</h3>
      ${a.address ? `<a class="appt-line" href="${mapLink(a.address)}" target="_blank" rel="noopener" dir="auto">${icon('pin')}<span>${esc(a.address)}</span></a>` : ''}
      ${a.phone ? `<a class="appt-line" href="tel:${esc(a.phone.replace(/[^0-9+*#]/g, ''))}" dir="ltr">${icon('phone')}<span>${esc(a.phone)}</span></a>` : ''}
      ${a.comment ? `<p class="appt-comment" dir="auto">${esc(a.comment)}</p>` : ''}
      ${a.remind_minutes !== null ? `<div class="appt-remind">${icon('bell')}${esc(remindText(a.remind_minutes))}</div>` : ''}
    </div>
    <div class="acts">
      <button class="ib" data-appt-done="${a.id}" aria-pressed="${a.done}" aria-label="${a.done ? 'Mark as not done' : 'Mark as done'}" title="${a.done ? 'Mark as not done' : 'Mark as done'}">${icon('check')}</button>
      <button class="ib" data-appt-edit="${a.id}" aria-label="Edit appointment" title="Edit">${icon('edit')}</button>
      <button class="ib" data-appt-del="${a.id}" aria-label="Delete appointment" title="Delete">${icon('trash')}</button>
    </div>
  </article>`;
}

function mailBox() {
  const m = store.mail;
  if (store.user) {          // with accounts the address belongs to the person: it is in Account
    return `<div class="mailbox"><label>Reminders go to</label>
      <div class="mailrow"><span class="mailaddr" dir="ltr">${m.email ? esc(m.email) : 'no e-mail yet'}</span>
      <button class="btn" id="mailAccount">${m.email ? 'Change in Account' : 'Add in Account'}</button></div>
      ${m.enabled ? '' : '<p class="mailnote">E-mail sending is not set up on this server yet (see docs/APPOINTMENTS.md). The message in the app still works.</p>'}</div>`;
  }
  return `<div class="mailbox">
    <label for="mailTo">Send reminders to this e-mail</label>
    <div class="mailrow">
      <input class="field" id="mailTo" type="email" inputmode="email" autocomplete="email" placeholder="name@example.com" value="${esc(m.email)}" dir="ltr">
      <button class="btn" id="mailSave">Save</button>
      <button class="btn" id="mailTest" ${m.email && m.enabled ? '' : 'disabled'}>Send test</button>
    </div>
    <p class="mailnote">${m.enabled ? 'The e-mail comes when the reminder time arrives. Leave it empty for no e-mails.' : 'E-mail is not set up on this server yet (see docs/APPOINTMENTS.md). The message in the app still works.'}</p>
  </div>`;
}

/* ---- month grid -------------------------------------------------------- */
const pad = n => String(n).padStart(2, '0');
const dayKey = (y, m, d) => `${y}-${pad(m + 1)}-${pad(d)}`;
const todayKey = () => { const t = new Date(); return dayKey(t.getFullYear(), t.getMonth(), t.getDate()); };

export function shownMonth() {
  if (!store.apptMonth) { const t = new Date(); store.apptMonth = {y: t.getFullYear(), m: t.getMonth()}; }
  return store.apptMonth;
}

function calendarHTML() {
  const {y, m} = shownMonth();
  const first = new Date(y, m, 1).getDay();                       // 0 = Sunday: the week starts on Sunday
  const days = new Date(y, m + 1, 0).getDate();
  const byDay = {};
  store.appointments.forEach(a => (byDay[a.date] = byDay[a.date] || []).push(a));
  Object.values(byDay).forEach(list => list.sort((a, b) => a.time.localeCompare(b.time)));
  const names = [0, 1, 2, 3, 4, 5, 6].map(i => new Date(2023, 0, 1 + i).toLocaleDateString([], {weekday: 'short'}));   // 2023-01-01 is a Sunday
  const today = todayKey();
  let cells = '';
  for (let i = 0; i < first; i++) cells += '<div class="cal-cell blank"></div>';
  for (let d = 1; d <= days; d++) {
    const key = dayKey(y, m, d), list = byDay[key] || [];
    const chips = list.slice(0, 2).map(a => `<span class="cal-chip ${a.done ? 'done' : ''}" style="--c:${kindColor(a.kind)}" data-appt="${a.id}" dir="auto" title="${esc(a.time + ' ' + a.title)}">${esc(a.time)} ${esc(a.title)}</span>`).join('');
    cells += `<div class="cal-cell ${key === today ? 'today' : ''} ${key === store.apptDay ? 'sel' : ''}" data-cal-day="${key}" role="button" tabindex="0" aria-label="${key}, ${list.length} appointment${list.length === 1 ? '' : 's'}">
      <span class="cal-num">${d}</span>${chips}${list.length > 2 ? `<span class="cal-more">+${list.length - 2}</span>` : ''}</div>`;
  }
  const title = new Date(y, m, 1).toLocaleDateString([], {month: 'long', year: 'numeric'});
  const day = store.apptDay;
  const dayList = day ? (byDay[day] || []) : [];
  const dayBlock = day ? `<section class="appt-group"><h2>${esc(new Date(day + 'T12:00:00').toLocaleDateString([], {weekday: 'long', day: 'numeric', month: 'long'}))}</h2>
      ${dayList.length ? dayList.map(cardHTML).join('') : '<p class="cal-empty">Nothing planned on this day.</p>'}
      <button class="btn" data-cal-add="${day}">+ Add on this day</button></section>` : '<p class="cal-empty">Tap a day to see its appointments.</p>';
  return `<div class="cal">
      <div class="cal-head">
        <button class="ib" data-cal-nav="-1" aria-label="Previous month">${icon('chev')}</button>
        <b>${esc(title)}</b>
        <button class="ib" data-cal-nav="1" aria-label="Next month">${icon('chev')}</button>
        <button class="btn small" data-cal-nav="0">Today</button>
      </div>
      <div class="cal-grid"><div class="cal-names">${names.map(n => `<span>${esc(n)}</span>`).join('')}</div><div class="cal-days">${cells}</div></div>
    </div>${dayBlock}`;
}

const modeBar = () => `<div class="apptmode" role="group" aria-label="View">
    <button class="${store.apptMode === 'list' ? 'on' : ''}" data-appt-mode="list" aria-pressed="${store.apptMode === 'list'}">List</button>
    <button class="${store.apptMode === 'month' ? 'on' : ''}" data-appt-mode="month" aria-pressed="${store.apptMode === 'month'}">Month</button></div>`;

export function appointmentsHTML() {
  if (store.apptMode === 'month') return mailBox() + modeBar() + calendarHTML();
  const order = ['Today', 'Tomorrow', 'This week', 'Later', 'Past'];
  const groups = Object.fromEntries(order.map(name => [name, []]));
  store.appointments.forEach(a => groups[group(a)].push(a));
  groups.Past.reverse();                                  // the latest finished one first
  const body = store.appointments.length
    ? order.filter(name => groups[name].length).map(name => `<section class="appt-group"><h2>${name}</h2>${groups[name].map(cardHTML).join('')}</section>`).join('')
    : '<div class="empty"><b>No appointments yet</b>Tap + to add a doctor visit or a meeting, with a reminder.</div>';
  return mailBox() + modeBar() + `<div class="appts">${body}</div>`;
}
