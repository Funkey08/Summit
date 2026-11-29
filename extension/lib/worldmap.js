// Dot-matrix world map with mountain pins, for the picker.
const NS = 'http://www.w3.org/2000/svg';
const CELL = 10;

function el(name, attrs, parent) {
  const n = document.createElementNS(NS, name);
  for (const k in attrs || {}) n.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(n);
  return n;
}

let dotsPromise = null;
function loadDots() {
  if (!dotsPromise) dotsPromise = fetch(new URL('../data/world-dots.json', import.meta.url)).then((r) => r.json());
  return dotsPromise;
}

/**
 * @param {HTMLElement} container
 * @param {{mountains: object[], onSelect: (id: string) => void}} opts
 */
export async function createWorldMap(container, opts) {
  const dots = await loadDots();
  const rows = dots.rows.length;
  const cols = dots.rows[0].length;
  const vw = cols * CELL;
  const vh = rows * CELL;
  const svg = el('svg', { class: 'worldmap', viewBox: '0 0 ' + vw + ' ' + vh, role: 'group', 'aria-label': 'World map of mountains' }, container);
  let d = '';
  dots.rows.forEach((row, r) => {
    for (let c = 0; c < row.length; c++) if (row[c] === '1') d += 'M' + (c * CELL + CELL / 2) + ' ' + (r * CELL + CELL / 2) + 'h0';
  });
  el('path', { d, class: 'worldmap-dots' }, svg);

  const project = (lat, lon) => [((lon + 180) / dots.step) * CELL, ((dots.latMax - lat) / dots.step) * CELL + CELL / 2];
  const pins = new Map();
  const layer = el('g', { class: 'worldmap-pins' }, svg);
  for (const m of opts.mountains) {
    const [x, y] = project(m.lat, m.lon);
    const g = el('g', { class: 'pin', transform: 'translate(' + x.toFixed(1) + ' ' + y.toFixed(1) + ')', tabindex: '0', role: 'button', 'aria-label': m.name + ', ' + m.minutes + ' minutes' }, layer);
    el('circle', { r: 26, class: 'pin-halo' }, g);
    el('circle', { r: 9, class: 'pin-dot' }, g);
    const label = el('g', { class: 'pin-label' }, g);
    const flip = x > vw - 260;
    const t = el('text', { x: flip ? -18 : 18, y: 6, 'text-anchor': flip ? 'end' : 'start' }, label);
    t.textContent = m.name + ' · ' + m.minutes + ' min';
    g.addEventListener('click', () => opts.onSelect(m.id));
    g.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); opts.onSelect(m.id); } });
    pins.set(m.id, { g, m });
  }

  return {
    update(selectedId, minutes) {
      for (const [id, p] of pins) {
        p.g.classList.toggle('is-selected', id === selectedId);
        p.g.classList.toggle('is-near', Math.abs(p.m.minutes - minutes) <= 15);
        if (id === selectedId) layer.appendChild(p.g);
      }
    },
  };
}
