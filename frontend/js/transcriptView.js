/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* Pure helpers that turn a transcript state into HTML. No server calls here. */
import { esc, icon } from './dom.js';
import { store } from './state.js';

/* keep in sync with VideoLink in backend/mynotes/video_link.py */
const HOSTS = ['youtube.com', 'youtu.be', 'youtube-nocookie.com', 'facebook.com', 'fb.watch', 'fb.com'];

export function canTranscribe(link) {
  try {
    const url = new URL(/^https?:\/\//i.test(link) ? link : 'https://' + link);
    if (url.port && !['80', '443'].includes(url.port)) return false;
    return HOSTS.some(h => url.hostname === h || url.hostname.endsWith('.' + h));
  } catch { return false; }
}

export const isActive = n => !!n.transcript && ['queued', 'working'].includes(n.transcript.status);

const TITLES = {
  none: 'Make a transcript of the link',
  queued: 'Waiting in line for a transcript',
  working: 'Making the transcript…',
  done: 'Open the transcript',
  error: 'The transcript failed. Tap to try again',
};

/* the small icon button of cards and rows (only for YouTube / Facebook links) */
export function transcriptButton(n, small = false) {
  if (!n.transcript && (!n.link || !canTranscribe(n.link))) return '';   // a note with hand-written text has the button too
  const state = n.transcript ? n.transcript.status : 'none';
  const title = state === 'error' && n.transcript.error ? `${TITLES.error}: ${n.transcript.error}` : TITLES[state];
  return `<button class="ib tbtn ${small ? 'sm' : ''} t-${state}" data-transcript="${n.id}" aria-label="${esc(title)}" title="${esc(title)}">${icon('transcript')}</button>`;
}

/* words of the search box, as a regular expression (letters of any language) */
function wordsRegExp(query) {
  const words = (query.match(/[\p{L}\p{N}_]+/gu) || []).slice(0, 8);
  return words.length ? new RegExp('(' + words.map(w => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')', 'giu') : null;
}

/* text -> HTML with the searched words marked; the text is escaped piece by piece */
export function highlight(text, query) {
  const re = wordsRegExp(query || '');
  if (!re) return linkify(text);
  return text.split(re).map((part, i) => i % 2 ? `<mark>${esc(part)}</mark>` : linkify(part)).join('');
}

/* escape the text and turn http(s) addresses into links */
function linkify(text) {
  return text.split(/(https?:\/\/[^\s<>"']+)/g).map((part, i) => {
    if (!(i % 2)) return esc(part);
    const url = part.replace(/[.,;:!?)\]]+$/, '');
    return `<a href="${esc(url)}" target="_blank" rel="noopener" dir="ltr">${esc(url)}</a>${esc(part.slice(url.length))}`;
  }).join('');
}

/* the found fragment under a note in the list */
export function snippetLine(n) {
  const snippet = store.hits.get(n.id);
  if (!snippet) return '';
  const html = esc(snippet).replace(/\x02/g, '<mark>').replace(/\x03/g, '</mark>');
  return `<div class="tsnip" dir="auto" title="Found in the transcript">${icon('transcript')}<span>${html}</span></div>`;
}
