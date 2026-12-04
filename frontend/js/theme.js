/* Light / dark / auto (follows the phone or computer). A classic script in <head>: the theme is set before the page is drawn, no flash. */
(function () {
  var KEY = 'theme', ORDER = ['auto', 'light', 'dark'];
  var LABEL = {auto: 'Auto (follows the device)', light: 'Light', dark: 'Dark'};
  var ICON = {auto: 'i-contrast', light: 'i-sun', dark: 'i-moon'};
  function saved() { try { var v = localStorage.getItem(KEY); return ORDER.indexOf(v) >= 0 ? v : 'auto'; } catch (e) { return 'auto'; } }
  function apply(mode) {
    if (mode === 'auto') document.documentElement.removeAttribute('data-theme');
    else document.documentElement.setAttribute('data-theme', mode);
    var dark = mode === 'dark' || (mode === 'auto' && window.matchMedia('(prefers-color-scheme: dark)').matches);
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', dark ? '#0F141C' : '#172033');
  }
  function draw(mode) {
    var buttons = document.querySelectorAll('[data-theme-btn]');
    for (var i = 0; i < buttons.length; i++) {
      buttons[i].innerHTML = '<svg class="i"><use href="#' + ICON[mode] + '"/></svg>';
      buttons[i].title = 'Theme: ' + LABEL[mode] + ' (tap to change)';
      buttons[i].setAttribute('aria-label', buttons[i].title);
    }
  }
  var mode = saved();
  apply(mode);
  document.addEventListener('DOMContentLoaded', function () {
    draw(mode);
    document.addEventListener('click', function (e) {
      if (!e.target.closest('[data-theme-btn]')) return;
      mode = ORDER[(ORDER.indexOf(mode) + 1) % ORDER.length];
      try { localStorage.setItem(KEY, mode); } catch (err) { /* private mode: only for this visit */ }
      apply(mode);
      draw(mode);
    });
    if (window.matchMedia) window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', function () { if (mode === 'auto') apply(mode); });
  });
})();
