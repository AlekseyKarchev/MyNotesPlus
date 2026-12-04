/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* Appointments: the list, the form, the reminder message on top of the page, the e-mail address. */
import { $, toast } from './dom.js';
import { Api } from './api.js';
import { store, saveApptMode } from './state.js';
import { render } from './render.js';
import { confirmDelete } from './confirm.js';
import { openAccount } from './account.js';
import { whenText, remindText, shownMonth } from './appointmentsView.js';

const POLL_MS = 60000;
let editing = null;           // id of the appointment in the form (null = a new one)

export async function loadAppointments() {
  try {
    const data = await Api.getAppointments();
    store.appointments = data.appointments;
    store.mail = {email: data.email, enabled: data.email_enabled};
    render();
  } catch { /* the message is already on screen */ }
}

/* ---- the reminder message --------------------------------------------- */
export async function checkReminders() {
  try {
    store.due = (await Api.getDue()).due;
  } catch { return; }
  drawBar();
}

function drawBar() {
  const bar = $('remindBar');
  bar.hidden = !store.due.length;
  bar.innerHTML = store.due.map(a => `<div class="remind" role="alert" data-remind="${a.id}">
      <div class="rtext">
        <b dir="auto">${escapeHtml(a.title)}</b>
        <span>${escapeHtml(whenText(a))}</span>
        ${a.address ? `<span dir="auto">${escapeHtml(a.address)}</span>` : ''}
        ${a.phone ? `<span dir="ltr">${escapeHtml(a.phone)}</span>` : ''}
      </div>
      <button class="btn small" data-remind-open="${a.id}">Open</button>
      <button class="btn small" data-remind-close="${a.id}">Dismiss</button>
    </div>`).join('');
}

const escapeHtml = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

/* ---- the form ----------------------------------------------------------- */
function minutesFrom(n, unit) {
  const value = n.trim() === '' ? null : Math.round(Number(n));
  if (value === null || !Number.isFinite(value) || value < 0) return null;
  return value * (unit === 'days' ? 1440 : unit === 'hours' ? 60 : 1);
}

export function openAppointment(id, presetDate) {
  editing = id;
  const a = id ? store.appointments.find(x => x.id === id) : null;
  $('aTitleBar').textContent = a ? 'Edit appointment' : 'New appointment';
  $('aTitle').value = a ? a.title : '';
  $('aKind').value = a ? a.kind : 'Doctor';
  const soon = new Date(Date.now() + 86400000);
  $('aDate').value = a ? a.date : presetDate || `${soon.getFullYear()}-${String(soon.getMonth() + 1).padStart(2, '0')}-${String(soon.getDate()).padStart(2, '0')}`;
  $('aTime').value = a ? a.time : '09:00';
  $('aAddress').value = a ? a.address : '';
  $('aPhone').value = a ? a.phone : '';
  $('aComment').value = a ? a.comment : '';
  let n = '', unit = 'hours';
  if (a && a.remind_minutes !== null) {
    unit = a.remind_minutes > 0 && a.remind_minutes % 1440 === 0 ? 'days' : a.remind_minutes > 0 && a.remind_minutes % 60 === 0 ? 'hours' : 'minutes';
    n = String(a.remind_minutes / (unit === 'days' ? 1440 : unit === 'hours' ? 60 : 1));
  } else if (!a) { n = '1'; unit = 'days'; }     // a new one: remind a day before, delete the number for no reminder
  $('aRemindN').value = n;
  $('aRemindUnit').value = unit;
  $('aDelete').hidden = !a;
  $('appt').showModal();
  $('aTitle').focus();
}

async function save() {
  const remind = $('aRemindN').value.trim();
  const body = {
    title: $('aTitle').value, kind: $('aKind').value, date: $('aDate').value, time: $('aTime').value,
    tz: Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC',
    address: $('aAddress').value, phone: $('aPhone').value, comment: $('aComment').value,
    remind_minutes: remind === '' ? null : minutesFrom(remind, $('aRemindUnit').value),
  };
  if (remind !== '' && body.remind_minutes === null) return toast('Reminder: enter a number of minutes, hours or days');
  $('aSave').disabled = true;
  try {
    await Api.saveAppointment(editing, body);
    $('appt').close();
    toast('Saved');
    await loadAppointments();
    checkReminders();
  } catch { /* the server message is on screen; the form stays open */ }
  finally { $('aSave').disabled = false; }
}

async function remove(id) {
  const a = store.appointments.find(x => x.id === id);
  if (!a || !await confirmDelete(a.title, whenText(a))) return;
  await Api.deleteAppointment(id);
  if ($('appt').open) $('appt').close();
  toast('Deleted');
  await loadAppointments();
  checkReminders();
}

/* ---- wiring ------------------------------------------------------------- */
export function initAppointments() {
  document.addEventListener('appointments:show', loadAppointments);
  $('aSave').onclick = save;
  $('aDelete').onclick = () => remove(editing);
  $('appt').addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.tagName === 'INPUT') { e.preventDefault(); save(); } });

  $('remindBar').addEventListener('click', async e => {
    const open = e.target.closest('[data-remind-open]');
    if (open) {
      const id = +open.dataset.remindOpen;
      if (!store.appointments.some(a => a.id === id)) await loadAppointments();
      return openAppointment(id);
    }
    const close = e.target.closest('[data-remind-close]');
    if (!close) return;
    const id = +close.dataset.remindClose;
    store.due = store.due.filter(a => a.id !== id);
    drawBar();
    try { await Api.dismissAppointment(id); } catch { /* it comes back at the next check */ }
  });

  $('list').addEventListener('click', async e => {
    const done = e.target.closest('[data-appt-done]');
    if (done) {
      const id = +done.dataset.apptDone, a = store.appointments.find(x => x.id === id);
      try { await Api.doneAppointment(id, !a.done); } catch { return; }
      await loadAppointments();
      return checkReminders();
    }
    const edit = e.target.closest('[data-appt-edit]');
    if (edit) return openAppointment(+edit.dataset.apptEdit);
    const del = e.target.closest('[data-appt-del]');
    if (del) return remove(+del.dataset.apptDel);
    const mode = e.target.closest('[data-appt-mode]');
    if (mode) { saveApptMode(mode.dataset.apptMode); return render(); }
    const nav = e.target.closest('[data-cal-nav]');
    if (nav) {
      const shown = shownMonth(), step = +nav.dataset.calNav;
      const target = step === 0 ? new Date() : new Date(shown.y, shown.m + step, 1);
      store.apptMonth = {y: target.getFullYear(), m: target.getMonth()};
      return render();
    }
    const addDay = e.target.closest('[data-cal-add]');
    if (addDay) return openAppointment(null, addDay.dataset.calAdd);
    const calDay = e.target.closest('[data-cal-day]');
    if (calDay && !e.target.closest('[data-appt]')) { store.apptDay = calDay.dataset.calDay; return render(); }
    if (e.target.closest('#mailAccount')) return openAccount(false);
    if (e.target.closest('#mailSave')) return saveMail();
    if (e.target.closest('#mailTest')) return testMail();
    const card = e.target.closest('[data-appt]');
    if (card && !e.target.closest('a')) openAppointment(+card.dataset.appt);
  });

  document.addEventListener('mail:changed', loadAppointments);
  setInterval(checkReminders, POLL_MS);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) checkReminders(); });
  loadAppointments().then(checkReminders);
}

async function saveMail() {
  const email = $('mailTo').value.trim();
  try {
    await Api.saveMailSettings(email);
    store.mail.email = email;
    toast(email ? 'E-mail saved' : 'E-mails switched off');
    render();
  } catch { /* the server message is on screen */ }
}

async function testMail() {
  $('mailTest').disabled = true;
  try {
    await Api.testMail();
    toast('Test e-mail sent. Check your inbox.');
  } catch { /* the server message (for example a wrong password) is on screen */ }
  finally { if ($('mailTest')) $('mailTest').disabled = false; }
}
