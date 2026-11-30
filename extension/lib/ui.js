// Small UI helpers shared by the popup and the full page.
import './core.js';

const C = globalThis.SummitCore;

/** Press-and-hold confirmation. Fills via the --hold custom property. */
export function holdButton(button, ms, onConfirm) {
  let start = 0;
  let raf = 0;
  const reset = () => {
    cancelAnimationFrame(raf);
    start = 0;
    button.style.setProperty('--hold', '0');
    button.classList.remove('is-holding');
  };
  const tick = (t) => {
    if (!start) start = t;
    const f = Math.min(1, (t - start) / ms);
    button.style.setProperty('--hold', f.toFixed(3));
    if (f >= 1) { reset(); onConfirm(); return; }
    raf = requestAnimationFrame(tick);
  };
  const down = (e) => {
    if (e.type === 'keydown' && e.key !== ' ' && e.key !== 'Enter') return;
    if (e.repeat) return;
    e.preventDefault();
    button.classList.add('is-holding');
    raf = requestAnimationFrame(tick);
  };
  button.addEventListener('pointerdown', down);
  button.addEventListener('keydown', down);
  ['pointerup', 'pointerleave', 'pointercancel', 'keyup', 'blur'].forEach((ev) => button.addEventListener(ev, reset));
}

export function h(tag, attrs, ...children) {
  const n = document.createElement(tag);
  if (attrs) {
    for (const k in attrs) {
      const v = attrs[k];
      if (v == null || v === false) continue;
      if (k === 'class') n.className = v;
      else if (k.startsWith('on') && typeof v === 'function') n.addEventListener(k.slice(2), v);
      else if (k === 'html') n.innerHTML = v;
      else n.setAttribute(k, v === true ? '' : v);
    }
  }
  for (const c of children.flat()) {
    if (c == null || c === false) continue;
    n.appendChild(typeof c === 'string' || typeof c === 'number' ? document.createTextNode(String(c)) : c);
  }
  return n;
}

export const fmt = {
  m: (v) => C.formatElevation(v),
  min: (v) => C.formatMinutes(v),
  clock: (hour) => C.formatClock(hour),
  remaining: (ms) => C.formatRemaining(ms),
};

/** Runs `fn(progress)` as a slow looping time-lapse; returns a stop function. */
export function timelapse(fn, seconds, from) {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce) { fn(from == null ? 0.9 : from); return () => {}; }
  let raf = 0;
  let last = 0;
  const t0 = performance.now() - (from || 0) * seconds * 1000;
  const loop = (t) => {
    raf = requestAnimationFrame(loop);
    if (document.hidden || t - last < 90) return;
    last = t;
    const p = (((t - t0) / 1000) % seconds) / seconds;
    fn(p);
  };
  raf = requestAnimationFrame(loop);
  return () => cancelAnimationFrame(raf);
}

export const DURATIONS = C.DURATIONS;   // defined in core.js with the other product rules
