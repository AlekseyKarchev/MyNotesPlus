/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* Every call to the Python server lives here. The contract is backend/openapi.yaml. */
import { toast } from './dom.js';

async function call(url, method = 'GET', body) {
  const options = {method};
  if (body instanceof FormData) {
    options.body = body;
  } else if (body) {
    options.headers = {'Content-Type': 'application/json'};
    options.body = JSON.stringify(body);
  }
  let res;
  try {
    res = await fetch(url, options);
  } catch {
    toast('Cannot reach the server');
    throw new Error('network');
  }
  const json = await res.json().catch(() => ({}));
  if (res.status === 401) {                    // the login ended (or was never made): go to the login page
    location.href = '/login';
    throw new Error('Login required');
  }
  if (!res.ok) {
    toast(json.error || 'Something went wrong. Try again.');
    // 404 on a change = it was deleted somewhere else (another tab or device): tell the app to reload
    if (res.status === 404 && method !== 'GET') document.dispatchEvent(new Event('data:stale'));
    const error = new Error(json.error || String(res.status));
    error.status = res.status;
    throw error;
  }
  return json;
}

export const Api = {
  getData: () => call('/api/data'),
  createType: body => call('/api/types', 'POST', body),
  updateType: (id, body) => call('/api/types/' + id, 'PUT', body),
  deleteType: id => call('/api/types/' + id, 'DELETE'),
  createNote: form => call('/api/notes', 'POST', form),
  updateNote: (id, form) => call('/api/notes/' + id, 'PUT', form),
  changePassword: (current, next) => call('/api/me/password', 'POST', {current, new: next}),
  listUsers: () => call('/api/users'),
  createUser: body => call('/api/users', 'POST', body),
  patchUser: (id, body) => call('/api/users/' + id, 'PATCH', body),
  resetUserPassword: (id, password) => call('/api/users/' + id + '/reset-password', 'POST', password ? {password} : {}),
  deleteUser: id => call('/api/users/' + id, 'DELETE'),
  patchNote: (id, fields) => call('/api/notes/' + id, 'PATCH', fields),
  moveType: (id, parentId) => call('/api/types/' + id, 'PUT', {parent_id: parentId}),
  copyType: (id, parentId) => call('/api/types/' + id + '/copy', 'POST', {parent_id: parentId}),
  copyNote: (id, typeId) => call('/api/notes/' + id + '/copy', 'POST', {type_id: typeId}),
  getTranscripts: () => call('/api/transcripts'),
  getTranscript: id => call('/api/notes/' + id + '/transcript'),
  startTranscript: id => call('/api/notes/' + id + '/transcript', 'POST'),
  writeTranscript: (id, text) => call('/api/notes/' + id + '/transcript', 'PUT', {text}),
  deleteTranscript: id => call('/api/notes/' + id + '/transcript', 'DELETE'),
  search: q => call('/api/search?q=' + encodeURIComponent(q)),
  getAppointments: () => call('/api/appointments'),
  saveAppointment: (id, body) => id ? call('/api/appointments/' + id, 'PUT', body) : call('/api/appointments', 'POST', body),
  deleteAppointment: id => call('/api/appointments/' + id, 'DELETE'),
  doneAppointment: (id, done) => call('/api/appointments/' + id + '/done', 'POST', {done}),
  dismissAppointment: id => call('/api/appointments/' + id + '/dismiss', 'POST'),
  getDue: () => call('/api/reminders/due'),
  getMailSettings: () => call('/api/appointment-settings'),
  saveMailSettings: email => call('/api/appointment-settings', 'PUT', {email}),
  testMail: () => call('/api/appointment-settings/test', 'POST'),
  getTemplates: () => call('/api/templates'),
  saveTemplate: body => call('/api/templates', 'POST', body),
  deleteTemplate: id => call('/api/templates/' + id, 'DELETE'),
  getTrash: () => call('/api/trash'),
  restoreNote: id => call('/api/notes/' + id + '/restore', 'POST'),
  purgeNote: id => call('/api/trash/' + id, 'DELETE'),
  emptyTrash: () => call('/api/trash', 'DELETE'),
  getVersions: id => call('/api/notes/' + id + '/versions'),
  restoreVersion: (id, versionId) => call('/api/notes/' + id + '/versions/' + versionId + '/restore', 'POST'),
  deleteNote: id => call('/api/notes/' + id, 'DELETE'),
};
