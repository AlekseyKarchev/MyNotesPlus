/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* The login page: send the password, then open the app. */
const form = document.getElementById('form');
const nameInput = document.getElementById('user');
const input = document.getElementById('pw');
const error = document.getElementById('err');
const button = document.getElementById('go');

// already logged in (or no password needed)? go straight to the app
fetch('/api/session').then(r => r.json()).then(s => {
  if (!s.loginRequired || s.authenticated) location.replace('/');
}).catch(() => {});

form.addEventListener('submit', async e => {
  e.preventDefault();
  error.textContent = '';
  button.disabled = true;
  button.textContent = 'Checking…';
  try {
    const res = await fetch('/api/login', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({username: nameInput.value, password: input.value}),
    });
    if (res.ok) return location.replace('/');
    const problem = await res.json().catch(() => ({}));
    error.textContent = problem.error || 'Could not log in. Try again.';
    input.select();
  } catch {
    error.textContent = 'Cannot reach the server';
  }
  button.disabled = false;
  button.textContent = 'Log in';
});
