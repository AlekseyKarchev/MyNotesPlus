/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* The users page (administrators only): add people, set or reset a password, switch an account off, delete it.
   The administrator sees how many folders and notes an account holds, never the notes. */
import { $, esc } from './dom.js';
import { store } from './state.js';
import { Api } from './api.js';

let people = [];
let settingFor = null;            // id of the person whose "set password" form is open

const label = u => u.display_name || u.username;
const roleName = role => (role === 'admin' ? 'Administrator' : 'User');
const when = text => (text ? text.slice(0, 16).replace('T', ' ') : 'never');

function secret(user, password) {
  $('uSecretWho').textContent = label(user);
  $('uSecretPw').textContent = password;
  $('uSecret').hidden = false;
  $('uSecret').scrollIntoView({block: 'nearest', behavior: 'smooth'});
}

function rowHTML(u) {
  const me = u.id === store.user.id;
  const state = u.disabled ? '<span class="tag off">Switched off</span>' : u.must_change ? '<span class="tag new">Temporary password</span>' : '';
  const actions = me ? '<span class="uyou">This is you. Change your own password in My notes &rarr; Account.</span>' : `
    <button class="ulink" data-act="password" data-id="${u.id}">Set password</button>
    <button class="ulink" data-act="${u.disabled ? 'on' : 'off'}" data-id="${u.id}">${u.disabled ? 'Switch on' : 'Switch off'}</button>
    <button class="ulink" data-act="role" data-id="${u.id}">${u.role === 'admin' ? 'Make user' : 'Make administrator'}</button>
    <button class="ulink danger" data-act="delete" data-id="${u.id}">Delete</button>`;
  const form = settingFor === u.id ? `
    <form class="ureset" data-id="${u.id}" autocomplete="off">
      <input class="field" name="password" placeholder="New password (empty = make one)" autocomplete="off" aria-label="New password for ${esc(label(u))}">
      <button class="btn main" type="submit">Set</button>
      <button class="btn" type="button" data-act="cancel">Cancel</button>
    </form>` : '';
  return `<div class="urow ${u.disabled ? 'dim' : ''}">
      <span class="av">${esc((label(u).trim().charAt(0) || '?').toUpperCase())}</span>
      <div class="uinfo">
        <div class="uname"><b dir="auto">${esc(label(u))}</b> <small>${esc(u.username)}</small> <span class="tag ${u.role}">${roleName(u.role)}</span> ${state}</div>
        <div class="umeta">${u.folders} folder${u.folders === 1 ? '' : 's'} · ${u.notes} note${u.notes === 1 ? '' : 's'} · last login ${esc(when(u.last_login))}</div>
        <div class="uacts">${actions}</div>
        ${form}
      </div>
    </div>`;
}

async function refresh() {
  people = (await Api.listUsers()).users;
  $('uList').innerHTML = people.map(rowHTML).join('');
  const field = $('uList').querySelector('.ureset input');
  if (field) field.focus();
}

const fail = error => { $('uErr').textContent = error.message; };

async function act(button) {
  const what = button.dataset.act;
  const user = people.find(u => u.id === +button.dataset.id);
  $('uErr').textContent = '';
  try {
    if (what === 'password') { settingFor = user.id; return await refresh(); }
    if (what === 'cancel') { settingFor = null; return await refresh(); }
    if (what === 'off' || what === 'on') {
      if (what === 'off' && !confirm(`Switch off ${label(user)}? They are logged out at once. Their notes stay.`)) return;
      await Api.patchUser(user.id, {disabled: what === 'off'});
    } else if (what === 'role') {
      const to = user.role === 'admin' ? 'user' : 'admin';
      if (!confirm(`${to === 'admin' ? 'Make an administrator of' : 'Take the administrator rights from'} ${label(user)}?`)) return;
      await Api.patchUser(user.id, {role: to});
    } else if (what === 'delete') {
      if (!confirm(`Delete ${label(user)} with ${user.folders} folders and ${user.notes} notes and all their pictures?\nThis cannot be undone.`)) return;
      await Api.deleteUser(user.id);
    }
    await refresh();
  } catch (error) { fail(error); }
}

async function setPassword(form) {
  const user = people.find(u => u.id === +form.dataset.id);
  const typed = form.elements.password.value;
  $('uErr').textContent = '';
  try {
    const result = await Api.resetUserPassword(user.id, typed || undefined);
    settingFor = null;
    secret(user, result.temporary_password);
    await refresh();
  } catch (error) { fail(error); }
}

async function create(event) {
  event.preventDefault();
  $('uErr').textContent = '';
  const body = {username: $('uName').value.trim(), display_name: $('uDisplay').value.trim(), role: $('uRole').value};
  if ($('uPw').value) body.password = $('uPw').value;
  try {
    const made = await Api.createUser(body);
    secret(made.user, made.temporary_password);
    $('uForm').reset();
    await refresh();
  } catch (error) { fail(error); }
}

async function start() {
  let session;
  try { session = await (await fetch('/api/session')).json(); } catch { $('uErr').textContent = 'Cannot reach the server'; return; }
  if (!session.loginRequired) return location.replace('/');                       // no accounts yet: nothing to manage here
  if (!session.authenticated) return location.replace('/login');
  if (session.user.role !== 'admin' || session.user.must_change) return location.replace('/');
  store.user = session.user;
  $('aWho').textContent = `${label(session.user)} · ${roleName(session.user.role)}`;
  $('aLogout').onclick = async () => { await fetch('/api/logout', {method: 'POST'}).catch(() => {}); location.href = '/login'; };
  $('uList').addEventListener('click', e => { const b = e.target.closest('[data-act]'); if (b) act(b); });
  $('uList').addEventListener('submit', e => { e.preventDefault(); setPassword(e.target); });
  $('uForm').addEventListener('submit', create);
  $('uCopy').onclick = async () => {
    const text = $('uSecretPw').textContent;
    try { await navigator.clipboard.writeText(text); $('uCopy').textContent = 'Copied'; }
    catch {
      const range = document.createRange(); range.selectNodeContents($('uSecretPw'));
      getSelection().removeAllRanges(); getSelection().addRange(range); $('uCopy').textContent = 'Press Cmd+C';
    }
    setTimeout(() => { $('uCopy').textContent = 'Copy'; }, 2500);
  };
  try { await refresh(); } catch (error) { fail(error); }
}

start();
