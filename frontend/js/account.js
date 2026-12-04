/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* "Account": who is logged in, change my password, log out. With a temporary password it cannot be closed until
   the person has chosen their own. The users page (administrator) is admin.js. */
import { $, toast } from './dom.js';
import { store } from './state.js';
import { Api } from './api.js';

let forced = false;

const initial = user => (user.display_name || user.username).trim().charAt(0).toUpperCase() || '?';
const roleName = user => (user.role === 'admin' ? 'Administrator' : 'User');

function showUser(user) {
  $('sAvatar').textContent = $('accAvatar').textContent = initial(user);
  $('sName').textContent = $('accName').textContent = $('fName').textContent = user.display_name || user.username;
  $('sRole').textContent = $('accSub').textContent = roleName(user) + (user.display_name && user.display_name !== user.username ? ' · ' + user.username : '');
  $('pwUser').value = user.username;
  $('accUsers').hidden = user.role !== 'admin' || user.must_change;
  $('sAccountBox').hidden = false;
  $('foot').hidden = false;
}

/* asks the server who we are. Resolves true when the app may load its data. */
export async function startSession() {
  let session;
  try { session = await (await fetch('/api/session')).json(); }
  catch { return true; }                                                // the server is not reachable: the normal error handling shows it
  if (!session.loginRequired) return true;                              // single-user mode at home: no accounts
  if (!session.authenticated) { location.replace('/login'); return false; }
  store.user = session.user;
  showUser(session.user);
  if (session.user.must_change) { openAccount(true); return false; }
  return true;
}

/* the e-mail address of the person (their account details): where the appointment reminders are sent */
async function loadEmail() {
  try {
    const s = await Api.getMailSettings();
    store.mail = {email: s.email, enabled: s.email_enabled};
    $('accEmail').value = s.email;
    $('accEmailTest').disabled = !(s.email && s.email_enabled);
    $('accEmailNote').textContent = s.email_enabled ? 'One e-mail comes when the time of a reminder arrives. Empty = no e-mails.'
      : 'E-mail sending is not set up on this server yet (docs/APPOINTMENTS.md). The message in the app still works.';
  } catch { /* the message is on screen */ }
}

async function saveEmail() {
  const email = $('accEmail').value.trim();
  try {
    await Api.saveMailSettings(email);
    toast(email ? 'E-mail saved' : 'E-mails switched off');
    loadEmail();
    document.dispatchEvent(new Event('mail:changed'));
  } catch { /* the server message is on screen */ }
}

async function testEmail() {
  $('accEmailTest').disabled = true;
  try { await Api.testMail(); toast('Test e-mail sent. Check your inbox.'); }
  catch { /* the server message is on screen */ }
  finally { loadEmail(); }
}

export function openAccount(mustChange = false) {
  $('accEmail').closest('.accmail').hidden = mustChange;
  if (!mustChange) loadEmail();
  forced = mustChange;
  $('accForce').hidden = !forced;
  $('accClose').hidden = forced;
  $('pwErr').textContent = '';
  $('pwOk').textContent = '';
  $('pwForm').reset();
  if (!$('account').open) $('account').showModal();
  $('pwCur').focus();
}

export async function logOut() {
  await fetch('/api/logout', {method: 'POST'}).catch(() => {});
  location.href = '/login';
}

async function changePassword(event) {
  event.preventDefault();
  $('pwErr').textContent = '';
  $('pwOk').textContent = '';
  if ($('pwNew').value !== $('pwNew2').value) { $('pwErr').textContent = 'The two new passwords are different'; return; }
  $('pwGo').disabled = true;
  try {
    await Api.changePassword($('pwCur').value, $('pwNew').value);
    if (forced) return location.reload();                               // now the app can load
    $('pwForm').reset();
    $('pwOk').textContent = 'Password changed. Your other devices were logged out.';
  } catch (error) {
    $('pwErr').textContent = error.message;                             // inside the window: a toast would hide behind it
  } finally {
    $('pwGo').disabled = false;
  }
}

export function initAccount() {
  $('sAccount').onclick = () => openAccount(false);
  $('bAccount').onclick = () => openAccount(false);
  $('accLogout').onclick = logOut;
  $('accEmailSave').onclick = saveEmail;
  $('accEmailTest').onclick = testEmail;
  $('sLogout').onclick = logOut;
  $('bLogout').onclick = logOut;
  $('pwForm').addEventListener('submit', changePassword);
  $('account').addEventListener('cancel', e => { if (forced) e.preventDefault(); });      // Esc must not skip the password change
}
