/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* Day mode or dark mode, chosen with two buttons (sun / moon). A classic script in <head>: the theme is set before the page is drawn, no flash.
   Before the first choice the device decides (its own dark setting); after that the saved choice wins. */
(function () {
  var KEY = 'theme';
  function saved() {
    try {
      var v = localStorage.getItem(KEY);
      if (v === 'light' || v === 'dark') return v;
    } catch (e) { /* private mode */ }
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }
  function apply(mode) {
    document.documentElement.setAttribute('data-theme', mode);
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', mode === 'dark' ? '#0F141C' : '#172033');
  }
  function draw(mode) {
    var buttons = document.querySelectorAll('[data-theme-set]');
    for (var i = 0; i < buttons.length; i++) {
      var on = buttons[i].getAttribute('data-theme-set') === mode;
      buttons[i].classList.toggle('on', on);
      buttons[i].setAttribute('aria-pressed', on ? 'true' : 'false');
    }
  }
  var mode = saved();
  apply(mode);
  document.addEventListener('DOMContentLoaded', function () {
    draw(mode);
    document.addEventListener('click', function (e) {
      var button = e.target.closest('[data-theme-set]');
      if (!button) return;
      mode = button.getAttribute('data-theme-set');
      try { localStorage.setItem(KEY, mode); } catch (err) { /* only for this visit */ }
      apply(mode);
      draw(mode);
    });
  });
})();
