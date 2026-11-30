/**
 * Summit: the summit logbook, a hiker's field notebook with ink stamps.
 *
 *   const book = renderLogbook(container, { entries });
 *   book.update(nextEntries);          // new summits get stamped in
 *   book.destroy();
 *
 * Styles live in lib/logbook.css (every selector is scoped under .logbook);
 * the page must also load lib/tokens.css. Entries are sorted newest first, so
 * the first spread always shows the tally and the latest climbs; turning
 * forward goes back in time. Wide containers (>= 900px) show a two-page
 * spread, narrow ones a single page.
 */
import { stampSVG, stampStyle } from './stamps.js';

const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
  'September', 'October', 'November', 'December'];
const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const GENTLE = ['The mountain will wait.', 'Saving the top for next time.', 'Still a good walk.'];

const SPREAD_MIN = 900;
const COMPACT_MAX = 600;

/** Approximate rows of ruled paper used by the masthead on the first page. */
const MASTHEAD_ROWS = 5;

function esc(s) {
  return String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function hash(str) {
  let h = 0x811c9dc5;
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 0x01000193);
  }
  return h >>> 0;
}

const fmt = (n) => Math.round(Number(n) || 0).toLocaleString('en-US');

/** "45 min", "1 h 30 min", "2 h". */
function fmtMinutes(min) {
  const m = Math.max(0, Math.round(Number(min) || 0));
  if (m < 60) return `${m} min`;
  const h = Math.floor(m / 60);
  const r = m % 60;
  return r ? `${h} h ${r} min` : `${h} h`;
}

/** Hours with handwritten fractions: "11½". */
function fmtHours(totalMin) {
  const h = totalMin / 60;
  let whole = Math.floor(h);
  let q = Math.round((h - whole) * 4);
  if (q === 4) { whole += 1; q = 0; }
  const frac = ['', '¼', '½', '¾'][q];
  if (whole === 0 && !frac) return '0';
  return `${whole || ''}${frac}` || '0';
}

const dayKey = (ms) => {
  const d = new Date(ms);
  return `${d.getFullYear()}-${d.getMonth()}-${d.getDate()}`;
};
const monthKey = (ms) => {
  const d = new Date(ms);
  return `${d.getFullYear()}-${d.getMonth()}`;
};
const isoDate = (ms) => {
  const d = new Date(ms);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};

function sortEntries(entries) {
  return [...(entries || [])]
    .filter((e) => e && e.id != null)
    .sort((a, b) => (b.endedAt ?? b.startedAt ?? 0) - (a.endedAt ?? a.startedAt ?? 0));
}

function paginate(sorted, perPage, firstPage) {
  if (!sorted.length) return [[]];
  const pages = [sorted.slice(0, firstPage)];
  for (let i = firstPage; i < sorted.length; i += perPage) pages.push(sorted.slice(i, i + perPage));
  return pages;
}

function tally(entries) {
  const summits = entries.filter((e) => e.status === 'summited');
  const peaks = new Set(summits.map((e) => e.mountainId || e.name)).size;
  const metres = entries.reduce((sum, e) => {
    const top = Number(e.reachedElevation ?? (e.status === 'summited' ? e.elevation : e.startElevation));
    return sum + Math.max(0, top - Number(e.startElevation || 0));
  }, 0);
  const minutes = entries.reduce((sum, e) => sum + (Number(e.minutes) || 0), 0);
  return { summits: summits.length, peaks, metres, minutes };
}

/** Rows of ruled paper an entry needs (lines + one blank line after it). */
function entryRows(e) {
  return 3 + (e.note ? 1 : 0) + 1;
}

function pageRows(page, index) {
  let rows = 1; // printed column heads
  if (index === 0) rows += MASTHEAD_ROWS;
  let month = null;
  for (const e of page) {
    const mk = monthKey(e.endedAt ?? e.startedAt);
    if (mk !== month) { rows += 2; month = mk; }
    rows += entryRows(e);
  }
  return rows;
}

/* ---------------- small inline drawings ---------------- */

const SWASH = (seed) => {
  const a = 2 + (seed % 3);
  const b = 6 - (seed % 2);
  return `<svg class="logbook__swash" viewBox="0 0 120 8" preserveAspectRatio="none" aria-hidden="true" focusable="false">` +
    `<path d="M2 ${b} C 28 ${a}, 64 ${b + 1}, 118 ${a}" /></svg>`;
};

const PENCIL_FLAG =
  `<svg class="logbook__flag" viewBox="0 0 20 22" aria-hidden="true" focusable="false">` +
  `<path d="M4.5 20.5 L5.2 2.2" />` +
  `<path d="M5.3 2.6 C 9 3.6, 12 1.4, 16.4 3.2 L 14.2 6.4 L 16.6 9.6 C 12.4 8.4, 9.4 10.4, 5.4 9.4" />` +
  `<path d="M7 4.6 L 8.4 8.2 M 9.6 4.2 L 11 8 M 12.2 4 L 13.4 7.4" class="logbook__flag-hatch" />` +
  `<path d="M2.2 20.8 C 4 20.2, 6 20.4, 8.2 20.9" /></svg>`;

const MARK =
  `<svg class="logbook__mark" viewBox="0 0 24 16" aria-hidden="true" focusable="false">` +
  `<path d="M1 15 L8 5 L11 9 L15 2 L23 15 Z" /><path d="M13.2 5.2 L15 2 L16.9 5.4 L15.6 4.6 L14.5 5.8 Z" class="logbook__mark-snow" /></svg>`;

const ARROW_NEXT =
  `<svg viewBox="0 0 40 16" aria-hidden="true" focusable="false"><path d="M2 9 C 12 7.5, 24 8.6, 36 7.6" /><path d="M29.5 2.6 L 37 7.6 L 30.4 13.2" /></svg>`;
const ARROW_PREV =
  `<svg viewBox="0 0 40 16" aria-hidden="true" focusable="false"><path d="M38 9 C 28 7.5, 16 8.6, 4 7.6" /><path d="M10.5 2.6 L 3 7.6 L 9.6 13.2" /></svg>`;

const EMPTY_STAMP =
  `<svg class="logbook__ghost" viewBox="0 0 200 200" aria-hidden="true" focusable="false">` +
  `<circle cx="100" cy="100" r="92" stroke-width="2.4" stroke-dasharray="9 7" />` +
  `<circle cx="100" cy="100" r="80" stroke-width="1.2" stroke-dasharray="3 6" />` +
  `<path d="M70 118 L88 92 L96 101 L108 82 L130 118" stroke-width="2.2" />` +
  `<path d="M108 82 L108 66 L120 71 L108 76" stroke-width="1.8" /></svg>`;

/* ---------------- component ---------------- */

/**
 * Render the logbook into `container`.
 *
 * @param {HTMLElement} container
 * @param {object} options
 * @param {Array<object>} options.entries logbook entries (any order)
 * @param {string} [options.newEntryId] play the stamp-in animation for this entry and open its page
 * @param {number} [options.perPage=4] entries per page
 * @param {number} [options.firstPagePerPage=3] entries on the first page (it also carries the tally)
 * @param {string} [options.label='Summit logbook'] accessible name
 * @returns {{ update(entries: Array<object>, opts?: {newEntryId?: string}): void, destroy(): void, goTo(page: number): void, readonly page: number, readonly pageCount: number }}
 */
export function renderLogbook(container, {
  entries = [],
  newEntryId = null,
  perPage = 4,
  firstPagePerPage = 3,
  label = 'Summit logbook',
} = {}) {
  const motion = window.matchMedia('(prefers-reduced-motion: reduce)');

  const root = document.createElement('section');
  root.className = 'logbook';
  root.setAttribute('aria-label', label);
  root.innerHTML =
    `<div class="logbook__book">` +
      `<div class="logbook__spread">` +
        `<div class="logbook__page logbook__page--a"></div>` +
        `<div class="logbook__page logbook__page--b"></div>` +
      `</div>` +
      `<span class="logbook__corner" aria-hidden="true"></span>` +
      `<button type="button" class="logbook__turn logbook__turn--prev" aria-label="Newer entries">${ARROW_PREV}<span>newer</span></button>` +
      `<button type="button" class="logbook__turn logbook__turn--next" aria-label="Older entries"><span>older</span>${ARROW_NEXT}</button>` +
      `<span class="logbook__ribbon" aria-hidden="true"></span>` +
    `</div>` +
    `<p class="logbook__sr" aria-live="polite"></p>`;
  container.append(root);

  const book = root.querySelector('.logbook__book');
  const spread = root.querySelector('.logbook__spread');
  const pageA = root.querySelector('.logbook__page--a');
  const pageB = root.querySelector('.logbook__page--b');
  const prevBtn = root.querySelector('.logbook__turn--prev');
  const nextBtn = root.querySelector('.logbook__turn--next');
  const status = root.querySelector('.logbook__sr');

  const state = {
    sorted: [],
    pages: [[]],
    totals: tally([]),
    page: 0,
    layout: 'spread',
    newId: null,
    known: new Set(),
    flip: null,
  };

  /* ---------- rendering ---------- */

  function entryHTML(e, prev, animate) {
    const ended = e.endedAt ?? e.startedAt ?? Date.now();
    const d = new Date(ended);
    const sameDay = prev && dayKey(prev.endedAt ?? prev.startedAt) === dayKey(ended);
    const summited = e.status === 'summited';
    const isNew = animate && e.id === state.newId;
    const climbed = Math.max(0, Number(e.reachedElevation ?? e.elevation) - Number(e.startElevation || 0));
    const fullDate = `${WEEKDAYS[d.getDay()]} ${d.getDate()} ${MONTHS[d.getMonth()]}`;

    const when = sameDay
      ? `<span class="logbook__ditto" aria-hidden="true">〃</span><time class="logbook__sr" datetime="${isoDate(ended)}">${fullDate}</time>`
      : `<time datetime="${isoDate(ended)}" aria-label="${fullDate}">` +
        `<span class="logbook__day">${d.getDate()}</span><span class="logbook__dow">${WEEKDAYS[d.getDay()]}</span></time>`;

    const local = e.localName ? ` <span class="logbook__local">${esc(e.localName)}</span>` : '';
    const custom = e.custom ? ` <span class="logbook__tag">my own peak</span>` : '';
    const trail = e.trail ? `${esc(e.trail)}, ` : '';

    let lines = `<p class="logbook__peak">${esc(e.name)}${local}${custom}</p>` +
      `<p class="logbook__line">${trail}${esc(fmtMinutes(e.minutes))} on the trail</p>`;
    if (summited) {
      lines += `<p class="logbook__line">summit at ${esc(e.gameTime || '--:--')}` +
        `<span class="logbook__aside"> · ${fmt(climbed)} m up</span></p>`;
    } else {
      const gentle = GENTLE[hash(String(e.id)) % GENTLE.length];
      lines += `<p class="logbook__line logbook__pencil">${PENCIL_FLAG}` +
        `<span>Turned back at ${fmt(e.reachedElevation)} m. ${gentle}</span></p>`;
    }
    if (e.task) lines += `<p class="logbook__line logbook__note logbook__task">${esc(e.task)}</p>`;
    if (e.note) lines += `<p class="logbook__line logbook__note">${esc(e.note)}</p>`;

    let stamp = '';
    if (summited) {
      const st = stampStyle(e);
      const h = hash(`${e.id}:place`);
      const dx = (h % 29) - 12; // -12..16 px
      const dy = ((h >>> 5) % 13) - 6; // -6..6 px
      stamp = `<div class="logbook__stamp${isNew ? ' is-new' : ''}" style="--dx:${dx}px;--dy:${dy}px;--ink:${st.ink}">` +
        `<div class="logbook__stamp-press">${stampSVG(e, { size: 128 })}</div></div>`;
    }

    return `<li class="logbook__entry logbook__entry--${summited ? 'summited' : 'turned'}${isNew ? ' is-new' : ''}" data-id="${esc(e.id)}">` +
      `<div class="logbook__when">${when}</div>` +
      `<div class="logbook__what">${lines}</div>${stamp}</li>`;
  }

  function mastheadHTML(empty) {
    const t = state.totals;
    const title = `<div class="logbook__title-row">` +
      `<p class="logbook__title">${MARK}<span>Summit Logbook</span></p>` +
      `<p class="logbook__edition">Field record &middot; No.&nbsp;<span class="logbook__hand-inline">1</span></p></div>`;
    if (empty) return `<header class="logbook__masthead logbook__masthead--empty">${title}</header>`;
    const hours = t.minutes < 60 ? `${t.minutes}<small> min</small>` : `${fmtHours(t.minutes)}<small> hrs</small>`;
    const peaksNote = t.peaks && t.peaks < t.summits ? `<small class="logbook__tally-note">${t.peaks} different</small>` : '';
    return `<header class="logbook__masthead">${title}` +
      `<dl class="logbook__tally">` +
        `<div><dt>Peaks summited</dt><dd>${t.summits}${peaksNote}</dd></div>` +
        `<div><dt>Metres climbed</dt><dd>${fmt(t.metres)}<small> m</small></dd></div>` +
        `<div><dt>On the trail</dt><dd>${hours}</dd></div>` +
      `</dl></header>`;
  }

  const COLS = `<div class="logbook__cols" aria-hidden="true"><span>Date</span><span>Climb</span><span>Stamp</span></div>`;

  /**
   * Markup for one page. `animate` is false for the clones used in page turns.
   */
  function pageHTML(index, animate = true) {
    const folio = `<p class="logbook__folio" aria-hidden="true">${index + 1}</p>`;
    const entries = state.pages[index];
    if (!entries) {
      // Blank verso after the last page.
      return `<div class="logbook__sheet logbook__sheet--blank">${COLS}<div class="logbook__body"></div>${folio}</div>`;
    }
    if (!state.sorted.length) {
      return `<div class="logbook__sheet logbook__sheet--empty">${mastheadHTML(true)}${COLS}` +
        `<div class="logbook__body"><div class="logbook__empty">` +
        `<p class="logbook__empty-text">Your first summit will be stamped here.</p>${EMPTY_STAMP}` +
        `</div></div>${folio}</div>`;
    }
    let html = '';
    let month = null;
    let prev = null;
    for (const e of entries) {
      const ended = e.endedAt ?? e.startedAt;
      const mk = monthKey(ended);
      if (mk !== month) {
        if (month !== null) html += `</ol></section>`;
        const d = new Date(ended);
        html += `<section class="logbook__month"><h3 class="logbook__month-title">` +
          `<span>${MONTHS[d.getMonth()]} ${d.getFullYear()}</span>${SWASH(hash(mk))}</h3><ol class="logbook__entries">`;
        month = mk;
        prev = null;
      }
      html += entryHTML(e, prev, animate);
      prev = e;
    }
    html += `</ol></section>`;
    return `<div class="logbook__sheet">${index === 0 ? mastheadHTML(false) : ''}${COLS}` +
      `<div class="logbook__body">${html}</div>${folio}</div>`;
  }

  const step = () => (state.layout === 'spread' ? 2 : 1);
  const normalize = (p) => {
    const max = state.pages.length - 1;
    let n = Math.max(0, Math.min(max, p));
    if (state.layout === 'spread') n -= n % 2;
    return n;
  };

  function paint() {
    pageA.innerHTML = pageHTML(state.page);
    pageB.innerHTML = state.layout === 'spread' ? pageHTML(state.page + 1) : '';
    syncChrome();
  }

  function syncChrome() {
    const total = state.pages.length;
    const atStart = state.page <= 0;
    const atEnd = state.page + step() >= total;
    prevBtn.disabled = atStart;
    nextBtn.disabled = atEnd;
    root.dataset.single = total <= step() ? 'true' : 'false';
    if (state.layout === 'spread') {
      const last = Math.min(total, state.page + 2);
      status.textContent = last > state.page + 1
        ? `Pages ${state.page + 1} and ${last} of ${total}`
        : `Page ${state.page + 1} of ${total}`;
    } else {
      status.textContent = `Page ${state.page + 1} of ${total}`;
    }
  }

  function measureRows() {
    const rows = state.pages.reduce((m, p, i) => Math.max(m, pageRows(p, i)), 0);
    root.style.setProperty('--lb-rows', String(Math.max(rows, 18)));
  }

  /* ---------- page turns ---------- */

  function finishFlip() {
    if (state.flip) {
      const f = state.flip;
      state.flip = null;
      f.anims.forEach((a) => a.cancel());
      f.done();
    }
  }

  function turn(dir) {
    const target = normalize(state.page + dir * step());
    if (target === state.page) return;
    finishFlip();
    const from = state.page;
    state.page = target;

    const reduced = motion.matches || typeof spread.animate !== 'function';
    if (reduced) {
      paint();
      return;
    }

    const leaf = document.createElement('div');
    const shade = (cls) => `<i class="logbook__shade ${cls}"></i>`;
    let anims = [];
    let done;

    if (state.layout === 'spread') {
      const fwd = dir > 0;
      leaf.className = `logbook__leaf logbook__leaf--${fwd ? 'fwd' : 'back'}`;
      const frontSide = fwd ? 'b' : 'a';
      const backSide = fwd ? 'a' : 'b';
      const frontPage = fwd ? from + 1 : from;
      const backPage = fwd ? target : target + 1;
      leaf.innerHTML =
        `<div class="logbook__face logbook__face--front logbook__page logbook__page--${frontSide}">${pageHTML(frontPage, false)}${shade('logbook__shade--front')}</div>` +
        `<div class="logbook__face logbook__face--back logbook__page logbook__page--${backSide}">${pageHTML(backPage, false)}${shade('logbook__shade--back')}</div>`;
      // The page underneath the leaf already shows the destination.
      if (fwd) pageB.innerHTML = pageHTML(target + 1);
      else pageA.innerHTML = pageHTML(target);
      spread.append(leaf);
      const angle = fwd ? -180 : 180;
      const timing = { duration: 760, easing: 'cubic-bezier(0.45, 0.05, 0.3, 1)', fill: 'forwards' };
      anims.push(leaf.animate([
        { transform: 'rotateY(0deg)' },
        { transform: `rotateY(${angle / 2}deg) translateZ(1px)`, offset: 0.5 },
        { transform: `rotateY(${angle}deg)` },
      ], timing));
      anims.push(leaf.querySelector('.logbook__shade--front').animate(
        [{ opacity: 0 }, { opacity: 0.38, offset: 0.5 }, { opacity: 0.38 }], timing));
      anims.push(leaf.querySelector('.logbook__shade--back').animate(
        [{ opacity: 0.38 }, { opacity: 0.38, offset: 0.5 }, { opacity: 0 }], timing));
      done = () => {
        if (fwd) pageA.innerHTML = pageHTML(target);
        else pageB.innerHTML = pageHTML(target + 1);
        leaf.remove();
        syncChrome();
      };
    } else {
      const fwd = dir > 0;
      leaf.className = 'logbook__leaf logbook__leaf--single';
      leaf.innerHTML = `<div class="logbook__face logbook__face--front logbook__page logbook__page--a">` +
        `${pageHTML(fwd ? from : target, false)}${shade('logbook__shade--front')}</div>`;
      if (fwd) pageA.innerHTML = pageHTML(target);
      spread.append(leaf);
      const timing = {
        duration: 520,
        easing: fwd ? 'cubic-bezier(0.55, 0, 0.75, 0.4)' : 'cubic-bezier(0.25, 0.6, 0.45, 1)',
        fill: 'forwards',
      };
      const open = { transform: 'rotateY(0deg)', opacity: 1 };
      const away = { transform: 'rotateY(-92deg)', opacity: 0.6 };
      anims.push(leaf.animate(fwd ? [open, away] : [away, open], timing));
      anims.push(leaf.querySelector('.logbook__shade--front').animate(
        fwd ? [{ opacity: 0 }, { opacity: 0.4 }] : [{ opacity: 0.4 }, { opacity: 0 }], timing));
      done = () => {
        if (!fwd) pageA.innerHTML = pageHTML(target);
        leaf.remove();
        syncChrome();
      };
    }

    syncChrome();
    const flip = { anims, done };
    state.flip = flip;
    anims[0].finished.then(() => {
      if (state.flip !== flip) return;
      state.flip = null;
      done();
      anims.forEach((a) => a.cancel());
    }).catch(() => {});
  }

  /* ---------- layout ---------- */

  function applyLayout(width) {
    if (!width) return false;
    const layout = width >= SPREAD_MIN ? 'spread' : 'single';
    const size = width < COMPACT_MAX ? 'compact' : 'regular';
    root.dataset.size = size;
    if (layout === state.layout && root.dataset.layout === layout) return false;
    state.layout = layout;
    root.dataset.layout = layout;
    state.page = normalize(state.page);
    return true;
  }

  function setEntries(list, newId) {
    state.sorted = sortEntries(list);
    state.pages = paginate(state.sorted, Math.max(1, perPage), Math.max(1, firstPagePerPage));
    state.totals = tally(state.sorted);
    state.newId = newId || null;
    measureRows();
    root.dataset.empty = state.sorted.length ? 'false' : 'true';
    if (state.newId) {
      const idx = state.pages.findIndex((p) => p.some((e) => e.id === state.newId));
      if (idx >= 0) state.page = idx;
    }
    state.page = normalize(state.page);
  }

  /* ---------- events ---------- */

  prevBtn.addEventListener('click', () => turn(-1));
  nextBtn.addEventListener('click', () => turn(1));

  function onKey(ev) {
    if (ev.defaultPrevented || ev.altKey || ev.metaKey || ev.ctrlKey || ev.shiftKey) return;
    if (ev.key !== 'ArrowLeft' && ev.key !== 'ArrowRight') return;
    if (!root.isConnected || !root.getClientRects().length) return;
    const active = document.activeElement;
    const inside = active && root.contains(active);
    const idle = !active || active === document.body || active === document.documentElement;
    if (!inside && !idle) return;
    if (active && /^(INPUT|TEXTAREA|SELECT)$/.test(active.tagName)) return;
    if (active && active.isContentEditable) return;
    ev.preventDefault();
    turn(ev.key === 'ArrowRight' ? 1 : -1);
  }
  document.addEventListener('keydown', onKey);

  let ro = null;
  if (typeof ResizeObserver === 'function') {
    ro = new ResizeObserver((records) => {
      const w = records[records.length - 1].contentRect.width;
      if (applyLayout(w)) {
        finishFlip();
        paint();
      }
    });
    ro.observe(root);
  }

  // Clear the "new" flag once its animation has played so later repaints stay still.
  root.addEventListener('animationend', (ev) => {
    if (ev.animationName === 'logbook-thud') state.newId = null;
  });

  /* ---------- initial render ---------- */

  setEntries(entries, newEntryId);
  state.known = new Set(state.sorted.map((e) => e.id));
  applyLayout(root.getBoundingClientRect().width || SPREAD_MIN);
  root.dataset.layout = state.layout;
  state.page = normalize(state.page);
  paint();

  return {
    /**
     * Replace the entries. Summits whose ids were not seen before are stamped
     * in (unless opts.newEntryId says otherwise) and their page is opened.
     */
    update(nextEntries, opts = {}) {
      finishFlip();
      const fresh = sortEntries(nextEntries).filter((e) => !state.known.has(e.id) && e.status === 'summited');
      const newId = opts.newEntryId !== undefined ? opts.newEntryId : (fresh[0]?.id ?? null);
      setEntries(nextEntries, newId);
      state.known = new Set(state.sorted.map((e) => e.id));
      paint();
    },
    /** Open the spread or page holding page index `p` (0-based). */
    goTo(p) {
      finishFlip();
      state.page = normalize(p);
      paint();
    },
    get page() { return state.page; },
    get pageCount() { return state.pages.length; },
    destroy() {
      finishFlip();
      document.removeEventListener('keydown', onKey);
      if (ro) ro.disconnect();
      root.remove();
    },
  };
}
