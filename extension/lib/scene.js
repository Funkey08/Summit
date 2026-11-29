// Summit scene renderer. Draws any mountain that follows docs/mountain-schema.md
// as layered SVG: in-game sky (sun, moon, stars, clouds), aerial-perspective
// ridges with biome colours, snow with alpenglow, mist, trees, optional lake
// reflection, and the trail with the hiker. All state is driven by progress.
import './core.js';
import { mix, mix3, shade, rgba } from './color.js';
import { dayOfYear, solarPosition, skyPalette } from './sky.js';
import { rng } from './noise.js';

const C = globalThis.SummitCore;
const NS = 'http://www.w3.org/2000/svg';
const W = 1600;
const H = 900;
const STEP = 4;
const NIGHT_INK = '#0b1430';
const MOONLIGHT = '#1d2c52';

export const BIOMES = {
  conifer: { near: '#1d3a35', mid: '#33585a', far: '#6d8c9c', rock: '#6f7c8c', tree: 'conifer', density: 0.95 },
  granite: { near: '#22362e', mid: '#46584f', far: '#8a9aa6', rock: '#a49d93', tree: 'conifer', density: 0.8 },
  alpine: { near: '#2c3f37', mid: '#506374', far: '#8ea3b8', rock: '#5d6976', tree: 'conifer', density: 0.3 },
  savanna: { near: '#463d24', mid: '#77694a', far: '#a3a7a2', rock: '#6c6159', tree: 'acacia', density: 0.35 },
  fynbos: { near: '#323f37', mid: '#58665b', far: '#93a3ab', rock: '#7f7c74', tree: 'shrub', density: 0.85 },
  glacier: { near: '#3b4654', mid: '#5f6e80', far: '#a3b3c6', rock: '#4c5563', tree: null, density: 0 },
  desert: { near: '#5f4330', mid: '#93694a', far: '#c3a891', rock: '#8a5d43', tree: null, density: 0 },
};

let sceneCount = 0;

function el(name, attrs, parent) {
  const n = document.createElementNS(NS, name);
  if (attrs) for (const k in attrs) if (attrs[k] != null) n.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(n);
  return n;
}

function wrap180(a) {
  return ((((a + 180) % 360) + 360) % 360) - 180;
}

function ridgeAt(ridge, x) {
  const f = Math.max(0, Math.min(ridge.length - 1, x / STEP));
  const i = Math.floor(f);
  const j = Math.min(ridge.length - 1, i + 1);
  return ridge[i] + (ridge[j] - ridge[i]) * (f - i);
}

function ridgePath(ridge) {
  let d = 'M0,' + H + 'L0,' + ridge[0].toFixed(1);
  for (let i = 1; i < ridge.length; i++) d += 'L' + i * STEP + ',' + ridge[i].toFixed(1);
  return d + 'L' + W + ',' + H + 'Z';
}

function treeShape(kind, x, y, h) {
  const f = (v) => v.toFixed(1);
  if (kind === 'conifer') {
    const w = h * 0.36;
    return 'M' + f(x) + ',' + f(y - h) + 'L' + f(x + w * 0.32) + ',' + f(y - h * 0.5) + 'L' + f(x + w * 0.18) + ',' + f(y - h * 0.5)
      + 'L' + f(x + w * 0.5) + ',' + f(y) + 'L' + f(x - w * 0.5) + ',' + f(y) + 'L' + f(x - w * 0.18) + ',' + f(y - h * 0.5)
      + 'L' + f(x - w * 0.32) + ',' + f(y - h * 0.5) + 'Z';
  }
  if (kind === 'acacia') {
    const w = h * 0.75;
    const top = y - h * 0.62;
    return 'M' + f(x - 0.8) + ',' + f(y) + 'L' + f(x - 0.8) + ',' + f(top) + 'L' + f(x + 0.8) + ',' + f(top) + 'L' + f(x + 0.8) + ',' + f(y) + 'Z'
      + 'M' + f(x - w) + ',' + f(top) + 'Q' + f(x) + ',' + f(top - h * 0.5) + ' ' + f(x + w) + ',' + f(top) + 'Q' + f(x) + ',' + f(top + h * 0.12) + ' ' + f(x - w) + ',' + f(top) + 'Z';
  }
  // low rounded shrub
  const w = h * 0.55;
  return 'M' + f(x - w) + ',' + f(y) + 'Q' + f(x - w) + ',' + f(y - h * 0.55) + ' ' + f(x) + ',' + f(y - h * 0.55) + 'Q' + f(x + w) + ',' + f(y - h * 0.55) + ' ' + f(x + w) + ',' + f(y) + 'Z';
}

function treesAlong(ridge, kind, scale, density, rand, maxY) {
  if (!kind || density <= 0) return '';
  let d = '';
  let x = rand() * 8;
  while (x < W) {
    const y = ridgeAt(ridge, x);
    const slope = Math.abs(ridgeAt(ridge, x + 6) - ridgeAt(ridge, x - 6)) / 12;
    if (y < maxY - 2 && slope < 0.9 && rand() < density) {
      const h = (kind === 'shrub' ? 7 + rand() * 7 : 13 + rand() * 22) * scale;
      d += treeShape(kind, x, y + 2.5 * scale, h);
    }
    x += (kind === 'acacia' ? 26 + rand() * 50 : 4 + rand() * 9) * scale;
  }
  return d;
}

/**
 * Create a scene in `container`.
 * @param {HTMLElement} container
 * @param {{mountain: object, progress?: number, mode?: 'full'|'compact', zoom?: number}} opts
 */
export function createScene(container, opts) {
  const id = 'sc' + (++sceneCount);
  const mode = opts.mode || 'full';
  const compact = mode === 'compact';
  const zoom = opts.zoom || 1;
  let m = opts.mountain;
  let progress = opts.progress || 0;
  let lastHour = null;
  let refs = {};

  const svg = el('svg', {
    class: 'summit-scene' + (compact ? ' is-compact' : ''),
    xmlns: NS,
    preserveAspectRatio: 'xMidYMid slice',
    role: 'img',
  });
  container.appendChild(svg);

  const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(() => fit()) : null;
  if (ro) ro.observe(container);

  function fit() {
    const r = container.getBoundingClientRect();
    const aspect = r.width > 0 && r.height > 0 ? r.width / r.height : W / H;
    let vbW;
    let vbH;
    if (aspect >= W / H) { vbW = W / zoom; vbH = vbW / aspect; } else { vbH = H / zoom; vbW = vbH * aspect; }
    const sx = m.summit.x;
    const cx = Math.max(vbW / 2, Math.min(W - vbW / 2, sx));
    const top = Math.max(0, Math.min(H - vbH, m.summit.y - 0.38 * vbH));
    svg.setAttribute('viewBox', [cx - vbW / 2, top, vbW, vbH].map((v) => v.toFixed(1)).join(' '));
  }

  // Gullies and spurs running down from the crests give the peak face structure.
  function buildSpurs(ridge, parent, defs, rand) {
    const clip = el('clipPath', { id: id + '-peakclip' }, defs);
    el('path', { d: ridgePath(ridge) }, clip);
    const soft = el('filter', { id: id + '-soft', x: '-10%', y: '-10%', width: '120%', height: '120%' }, defs);
    el('feGaussianBlur', { stdDeviation: compact ? 1.2 : 1.8 }, soft);
    const g = el('g', { class: 'spurs', 'clip-path': 'url(#' + id + '-peakclip)' }, parent);
    const base = Math.min(H, Math.max.apply(null, ridge));
    const top = Math.min.apply(null, ridge);
    const relief = base - top;
    if (relief < 60) return null;
    const crests = [];
    for (let i = 3; i < ridge.length - 3; i++) {
      const y = ridge[i];
      if (y <= ridge[i - 1] && y <= ridge[i + 1] && y <= ridge[i - 3] && y <= ridge[i + 3] && y < base - relief * 0.25) crests.push(i);
    }
    // also seed spurs at regular spacing along high ground
    for (let i = 6; i < ridge.length - 6; i += 9) if (ridge[i] < base - relief * 0.35 && rand() < 0.6) crests.push(i);
    const dark = el('g', { class: 'spur-dark', fill: 'none', 'stroke-linecap': 'round', 'stroke-linejoin': 'round', filter: 'url(#' + id + '-soft)' }, g);
    const light = el('g', { class: 'spur-light', fill: 'none', 'stroke-linecap': 'round', 'stroke-linejoin': 'round', filter: 'url(#' + id + '-soft)' }, g);
    const sx = m.summit.x;
    for (const i of crests) {
      let x = i * STEP + (rand() - 0.5) * 6;
      let y = ridge[i] + 3;
      const away = Math.sign(x - sx) || (rand() < 0.5 ? -1 : 1);
      const len = relief * (0.18 + rand() * 0.42);
      let d = 'M' + x.toFixed(1) + ',' + y.toFixed(1);
      let travelled = 0;
      let dx = away * (0.25 + rand() * 0.5);
      while (travelled < len) {
        const stepY = 7 + rand() * 5;
        dx += (rand() - 0.5) * 0.35;
        x += dx * stepY;
        y += stepY;
        travelled += stepY;
        d += 'L' + x.toFixed(1) + ',' + y.toFixed(1);
      }
      const w = 3 + rand() * 6;
      el('path', { d, 'stroke-width': w.toFixed(2) }, dark);
      el('path', { d, 'stroke-width': (w * 0.7).toFixed(2), transform: 'translate(' + (away * (w * 0.9)).toFixed(1) + ' 0)' }, light);
    }
    return { dark, light };
  }

  function build() {
    svg.textContent = '';
    refs = {};
    lastHour = null;
    const proj = m.projection;
    const layers = m.layers;
    const n = layers.length;
    const biome = BIOMES[m.biome] || BIOMES.alpine;
    const rand = rng(m.id + ':scene');
    const wy = m.water ? m.water.y : null;
    svg.setAttribute('aria-label', m.name + ', seen from ' + (m.view && m.view.name ? m.view.name : 'the valley'));

    const defs = el('defs', null, svg);
    // sky gradient
    const skyG = el('linearGradient', { id: id + '-sky', x1: 0, y1: 0, x2: 0, y2: 1, gradientUnits: 'userSpaceOnUse' }, defs);
    skyG.setAttribute('y2', String(proj.horizonY + 60));
    refs.skyStops = [0, 0.5, 1].map((o) => el('stop', { offset: o }, skyG));
    // sun glow
    const glowG = el('radialGradient', { id: id + '-glow' }, defs);
    refs.glowStops = [el('stop', { offset: 0 }, glowG), el('stop', { offset: 0.35 }, glowG), el('stop', { offset: 1 }, glowG)];
    // milky way
    const mwG = el('radialGradient', { id: id + '-mw' }, defs);
    el('stop', { offset: 0, 'stop-color': '#dfe6ff', 'stop-opacity': 0.22 }, mwG);
    el('stop', { offset: 1, 'stop-color': '#dfe6ff', 'stop-opacity': 0 }, mwG);
    // headlamp
    const lampG = el('radialGradient', { id: id + '-lamp' }, defs);
    el('stop', { offset: 0, 'stop-color': '#fff6d8', 'stop-opacity': 0.9 }, lampG);
    el('stop', { offset: 1, 'stop-color': '#fff6d8', 'stop-opacity': 0 }, lampG);
    // filters
    const cloudF = el('filter', { id: id + '-blur', x: '-20%', y: '-50%', width: '140%', height: '200%' }, defs);
    el('feGaussianBlur', { stdDeviation: compact ? 5 : 7 }, cloudF);
    const reflF = el('filter', { id: id + '-refl' }, defs);
    el('feGaussianBlur', { stdDeviation: '2 0.8' }, reflF);

    // per-layer gradients
    refs.layerStops = [];
    layers.forEach((L, i) => {
      const minY = Math.min.apply(null, L.ridge);
      const g = el('linearGradient', { id: id + '-L' + i, x1: 0, y1: minY, x2: 0, y2: Math.min(H, minY + 360), gradientUnits: 'userSpaceOnUse' }, defs);
      refs.layerStops.push([el('stop', { offset: 0 }, g), el('stop', { offset: 1 }, g)]);
    });
    // side light across the peak layer and its snow
    const sideG = el('linearGradient', { id: id + '-side', x1: 0, y1: 0, x2: W, y2: 0, gradientUnits: 'userSpaceOnUse' }, defs);
    refs.sideStops = [el('stop', { offset: 0 }, sideG), el('stop', { offset: 0.5 }, sideG), el('stop', { offset: 1 }, sideG)];
    const snowG = el('linearGradient', { id: id + '-snow', x1: 0, y1: 0, x2: W, y2: 0, gradientUnits: 'userSpaceOnUse' }, defs);
    refs.snowStops = [el('stop', { offset: 0 }, snowG), el('stop', { offset: 0.5 }, snowG), el('stop', { offset: 1 }, snowG)];
    // mist
    const mistG = el('linearGradient', { id: id + '-mist', x1: 0, y1: 0, x2: 0, y2: 1 }, defs);
    refs.mistStops = [el('stop', { offset: 0, 'stop-opacity': 0 }, mistG), el('stop', { offset: 0.7 }, mistG), el('stop', { offset: 1 }, mistG)];
    // water
    if (wy != null) {
      const waterG = el('linearGradient', { id: id + '-water', x1: 0, y1: wy, x2: 0, y2: H, gradientUnits: 'userSpaceOnUse' }, defs);
      refs.waterStops = [el('stop', { offset: 0 }, waterG), el('stop', { offset: 1 }, waterG)];
      const clip = el('clipPath', { id: id + '-below' }, defs);
      el('rect', { x: 0, y: wy, width: W, height: H - wy }, clip);
    }

    // --- sky ---
    const sky = el('g', { class: 'sky' }, svg);
    el('rect', { x: 0, y: 0, width: W, height: H, fill: 'url(#' + id + '-sky)' }, sky);
    refs.milky = el('ellipse', { cx: 820, cy: 210, rx: 820, ry: 70, fill: 'url(#' + id + '-mw)', transform: 'rotate(-24 820 210)' }, sky);
    refs.stars = el('g', { class: 'stars' }, sky);
    const starCount = compact ? 70 : 170;
    for (let i = 0; i < starCount; i++) {
      const x = rand() * W;
      const y = rand() * (proj.horizonY - 60);
      const r = 0.5 + Math.pow(rand(), 3) * 1.4;
      el('circle', { cx: x.toFixed(1), cy: y.toFixed(1), r: r.toFixed(2), fill: '#f4f6ff', class: rand() < 0.25 ? 'twinkle' : null, style: 'animation-delay:' + (rand() * 6).toFixed(2) + 's' }, refs.stars);
    }
    refs.glow = el('circle', { r: 520, fill: 'url(#' + id + '-glow)' }, sky);
    refs.sun = el('circle', { r: 20 }, sky);
    refs.moon = el('g', { class: 'moon' }, sky);
    el('circle', { r: 15, fill: '#f3eedf' }, refs.moon);
    refs.moonShadow = el('circle', { r: 15, cx: 7, cy: -3 }, refs.moon);
    refs.clouds = el('g', { class: 'clouds', filter: 'url(#' + id + '-blur)' }, sky);
    const cloudCount = compact ? 3 : 6;
    for (let i = 0; i < cloudCount; i++) {
      const cx = (i + 0.2 + rand() * 0.6) * (W / cloudCount);
      const wisp = rand() < 0.45;
      const cy = wisp ? 40 + rand() * 120 : 90 + rand() * Math.max(40, m.summit.y - 60);
      const s = 0.55 + rand() * 0.8;
      const g = el('g', { class: 'cloud' + (wisp ? ' wisp' : ''), style: 'animation-duration:' + (180 + rand() * 160).toFixed(0) + 's;animation-delay:-' + (rand() * 160).toFixed(0) + 's' }, refs.clouds);
      if (wisp) {
        for (let k = 0; k < 3; k++) {
          el('ellipse', { cx: (cx + (rand() - 0.5) * 120).toFixed(1), cy: (cy + k * 5).toFixed(1), rx: ((110 + rand() * 120) * s).toFixed(1), ry: ((2.5 + rand() * 3) * s).toFixed(1), opacity: 0.55 }, g);
        }
      } else {
        // a flat base with puffs stacked on top
        const span = (90 + rand() * 90) * s;
        el('ellipse', { cx: cx.toFixed(1), cy: cy.toFixed(1), rx: span.toFixed(1), ry: (8 * s).toFixed(1) }, g);
        const puffs = 3 + Math.floor(rand() * 4);
        for (let k = 0; k < puffs; k++) {
          const px = cx + ((k + 0.5) / puffs - 0.5) * span * 1.5 + (rand() - 0.5) * 14;
          const pr = (14 + rand() * 22) * s * (1 - Math.abs((k + 0.5) / puffs - 0.5));
          el('ellipse', { cx: px.toFixed(1), cy: (cy - pr * 0.55).toFixed(1), rx: (pr * 1.35).toFixed(1), ry: pr.toFixed(1) }, g);
        }
      }
    }

    // --- land ---
    const land = el('g', { id: id + '-land', class: 'land' }, svg);
    refs.layers = [];
    refs.mists = [];
    layers.forEach((L, i) => {
      if (i > 0) {
        // a mist band sitting just above this nearer layer's crest
        const crest = L.ridge.slice().sort((a, b) => a - b)[Math.floor(L.ridge.length * 0.35)];
        refs.mists.push(el('rect', { x: 0, y: (crest - 90).toFixed(1), width: W, height: 120, fill: 'url(#' + id + '-mist)' }, land));
      }
      let d = ridgePath(L.ridge);
      const nearest = i === n - 1;
      const second = i === n - 2 && i !== m.peakLayer;
      if (nearest) d += treesAlong(L.ridge, biome.tree, 1, biome.density, rand, wy != null ? wy : H + 10);
      else if (second) d += treesAlong(L.ridge, biome.tree, 0.55, biome.density * 0.7, rand, wy != null ? wy : H + 10);
      refs.layers.push(el('path', { d, fill: 'url(#' + id + '-L' + i + ')' }, land));
      if (i === m.peakLayer) {
        el('path', { d: ridgePath(L.ridge), fill: 'url(#' + id + '-side)' }, land);
        refs.spurs = buildSpurs(L.ridge, land, defs, rand);
        if (m.snow && m.snow.lower) {
          let sd = '';
          let run = [];
          const flush = () => {
            if (run.length > 1) {
              sd += 'M' + run.map((k) => k * STEP + ',' + L.ridge[k].toFixed(1)).join('L');
              sd += 'L' + run.slice().reverse().map((k) => k * STEP + ',' + Math.max(L.ridge[k], m.snow.lower[k]).toFixed(1)).join('L') + 'Z';
            }
            run = [];
          };
          m.snow.lower.forEach((v, k) => { if (v == null || v <= L.ridge[k] + 0.5) flush(); else run.push(k); });
          flush();
          if (sd) refs.snow = el('path', { d: sd, fill: 'url(#' + id + '-snow)' }, land);
        }
      }
    });

    // --- water ---
    if (wy != null) {
      const water = el('g', { class: 'water' }, svg);
      refs.water = el('rect', { x: 0, y: wy, width: W, height: H - wy, fill: 'url(#' + id + '-water)' }, water);
      const refl = el('g', { 'clip-path': 'url(#' + id + '-below)' }, water);
      refs.reflection = el('use', { href: '#' + id + '-land', transform: 'translate(0 ' + (2 * wy) + ') scale(1 -1)', filter: 'url(#' + id + '-refl)' }, refl);
      refs.ripples = el('g', { class: 'ripples' }, water);
      for (let k = 0; k < (compact ? 14 : 30); k++) {
        const y = wy + 4 + Math.pow(k / 30, 1.5) * (H - wy);
        const x = rand() * W;
        el('line', { x1: x.toFixed(1), x2: (x + 30 + rand() * 140).toFixed(1), y1: y.toFixed(1), y2: y.toFixed(1), 'stroke-width': (0.8 + k / 30).toFixed(2) }, refs.ripples);
      }
      refs.glitter = el('g', { class: 'glitter' }, water);
      for (let k = 0; k < 14; k++) {
        const y = wy + 6 + k * k * 1.3;
        el('line', { y1: y.toFixed(1), y2: y.toFixed(1), x1: 0, x2: 0, 'data-w': (10 + k * 3).toFixed(1), 'stroke-width': 1.6 }, refs.glitter);
      }
    }

    // --- trail ---
    const trailG = el('g', { class: 'trail' }, svg);
    const pts = m.trail.points;
    refs.runs = [];
    let start = 0;
    for (let k = 1; k <= pts.length; k++) {
      if (k === pts.length || pts[k][3] !== pts[start][3]) {
        const seg = pts.slice(start, Math.min(pts.length, k + 1));
        if (seg.length > 1) {
          const cum = [0];
          for (let q = 1; q < seg.length; q++) cum.push(cum[q - 1] + Math.hypot(seg[q][0] - seg[q - 1][0], seg[q][1] - seg[q - 1][1]));
          const d = 'M' + seg.map((p) => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join('L');
          const vis = !!seg[0][3];
          const base = el('path', { d, class: vis ? 'trail-base' : 'trail-hidden' }, trailG);
          const walked = el('path', { d, class: vis ? 'trail-walked' : 'trail-walked is-hidden' }, trailG);
          refs.runs.push({ seg, cum, len: cum[cum.length - 1], walked, base });
        }
        start = k;
      }
    }
    // camps
    refs.camps = [];
    let lastLabel = null;
    (m.trail.camps || []).forEach((camp, k) => {
      const p = C.trailPointAt(pts, camp.t);
      if (!p) return;
      const g = el('g', { class: 'camp', transform: 'translate(' + p.x.toFixed(1) + ' ' + p.y.toFixed(1) + ')' }, trailG);
      el('path', { d: 'M-6,0L0,-10L6,0Z', class: 'camp-tent' }, g);
      if (!compact && (!lastLabel || Math.hypot(p.x - lastLabel.x, p.y - lastLabel.y) > 70)) {
        const right = p.x < W - 260;
        const t = el('text', { x: right ? 10 : -10, y: -3, class: 'camp-label', 'text-anchor': right ? 'start' : 'end' }, g);
        t.textContent = camp.name;
        lastLabel = p;
      }
      refs.camps.push({ g, t: camp.t, k });
    });
    // summit flag
    const flagAt = el('g', { transform: 'translate(' + m.summit.x.toFixed(1) + ' ' + m.summit.y.toFixed(1) + ')' }, trailG);
    refs.flag = el('g', { class: 'flag' }, flagAt);
    const fs = compact ? 1.5 : 1;
    el('line', { x1: 0, y1: 0, x2: 0, y2: -30 * fs, class: 'flag-pole' }, refs.flag);
    el('path', { d: 'M0,' + (-30 * fs) + 'L' + (17 * fs) + ',' + (-25 * fs) + 'L0,' + (-20 * fs) + 'Z', class: 'flag-cloth' }, refs.flag);
    // hiker
    refs.hiker = el('g', { class: 'hiker' }, trailG);
    const hs = compact ? 1.5 : 1;
    refs.lamp = el('circle', { r: 26 * hs, fill: 'url(#' + id + '-lamp)', class: 'lamp' }, refs.hiker);
    el('circle', { r: 7 * hs, class: 'hiker-ring' }, refs.hiker);
    el('circle', { r: 5.5 * hs, class: 'hiker-dot', 'stroke-width': 2 * hs }, refs.hiker);

    fit();
  }

  function paint(hour) {
    const proj = m.projection;
    const n = m.layers.length;
    const biome = BIOMES[m.biome] || BIOMES.alpine;
    const doy = dayOfYear(m.trail.date);
    const solar = ((hour % 24) + 24) % 24;
    const sun = solarPosition(m.lat, doy, solar);
    const pal = skyPalette(sun.elevation, solar > 12);

    refs.skyStops[0].setAttribute('stop-color', pal.zenith);
    refs.skyStops[1].setAttribute('stop-color', pal.upper);
    refs.skyStops[2].setAttribute('stop-color', pal.horizon);
    refs.stars.setAttribute('opacity', pal.night.toFixed(3));
    refs.milky.setAttribute('opacity', (pal.night * 0.9).toFixed(3));

    // sun (or its glow off-screen)
    const rel = wrap180(sun.azimuth - proj.azimuth);
    const sx = W / 2 + rel * proj.pxPerDegX;
    const sy = proj.horizonY - sun.elevation * proj.pxPerDegY;
    const sunUp = sun.elevation > -2 && Math.abs(rel) < proj.fov / 2 + 4;
    refs.sun.setAttribute('cx', sx.toFixed(1));
    refs.sun.setAttribute('cy', sy.toFixed(1));
    refs.sun.setAttribute('fill', mix('#fff6dc', '#ffb36b', pal.alpenglow));
    refs.sun.setAttribute('opacity', sunUp ? '1' : '0');
    const gx = Math.max(-260, Math.min(W + 260, sx));
    const gy = Math.max(proj.horizonY - 380, Math.min(proj.horizonY + 40, sy));
    refs.glow.setAttribute('cx', gx.toFixed(1));
    refs.glow.setAttribute('cy', gy.toFixed(1));
    refs.glowStops[0].setAttribute('stop-color', pal.glow);
    refs.glowStops[0].setAttribute('stop-opacity', (0.75 * pal.glowStrength * (sun.elevation > -10 ? 1 : 0.2)).toFixed(3));
    refs.glowStops[1].setAttribute('stop-color', pal.glow);
    refs.glowStops[1].setAttribute('stop-opacity', (0.28 * pal.glowStrength).toFixed(3));
    refs.glowStops[2].setAttribute('stop-color', pal.glow);
    refs.glowStops[2].setAttribute('stop-opacity', '0');

    // moon: placed for composition, away from the summit, drifting with the hours
    const moonVis = Math.max(0, Math.min(1, (-sun.elevation - 1) / 6));
    const mx = (m.summit.x < W / 2 ? W * 0.76 : W * 0.24) + ((solar + 12) % 24 - 12) * 9;
    const my = 120 + Math.abs(((solar + 12) % 24) - 12) * 6;
    refs.moon.setAttribute('transform', 'translate(' + mx.toFixed(1) + ' ' + my.toFixed(1) + ')');
    refs.moon.setAttribute('opacity', moonVis.toFixed(3));
    refs.moonShadow.setAttribute('fill', pal.upper);

    // clouds
    const cloudLit = mix(mix('#ffffff', pal.horizon, 0.35), pal.glow, 0.25 * pal.glowStrength);
    const cloudCol = mix(shade(cloudLit, 0.45 + 0.55 * pal.level), NIGHT_INK, (1 - pal.level) * 0.4);
    refs.clouds.setAttribute('fill', cloudCol);
    refs.clouds.setAttribute('opacity', (0.35 + 0.5 * pal.level).toFixed(3));

    // land
    const colors = [];
    m.layers.forEach((L, i) => {
      const depth = n === 1 ? 0 : 1 - i / (n - 1);
      let c = i === m.peakLayer ? (m.rock || biome.rock) : mix3(biome.near, biome.mid, biome.far, depth);
      if (i === m.peakLayer && depth < 0.35) c = mix(c, biome.mid, 0.3);
      c = mix(c, pal.light, 0.16);
      c = shade(c, 0.4 + 0.6 * pal.level);
      c = mix(c, MOONLIGHT, (1 - pal.level) * 0.42);
      const haze = (0.06 + 0.6 * Math.pow(depth, 1.3)) * (0.5 + 0.5 * pal.level);
      c = mix(c, pal.horizon, haze);
      colors.push(c);
      const top = mix(c, pal.glow, 0.05 + 0.1 * pal.level);
      const bottom = depth > 0.3 ? mix(c, pal.horizon, 0.22 * pal.level + 0.05) : shade(c, 0.8);
      refs.layerStops[i][0].setAttribute('stop-color', top);
      refs.layerStops[i][1].setAttribute('stop-color', bottom);
    });

    // light and shadow across the peak, by the sun's side
    const side = Math.sin(Math.max(-90, Math.min(90, rel)) * Math.PI / 180);
    const backlit = Math.abs(rel) < 25 && sun.elevation > -4;
    const lightA = (backlit ? 0.04 : 0.2) * pal.level;
    const shadowA = (backlit ? 0.22 : 0.16) * (0.4 + 0.6 * pal.level);
    const lightCol = rgba(mix(pal.light, '#ffffff', 0.3), lightA);
    const shadowCol = rgba('#0b1626', shadowA);
    refs.sideStops[0].setAttribute('stop-color', side > 0 ? shadowCol : lightCol);
    refs.sideStops[1].setAttribute('stop-color', 'rgba(0,0,0,0)');
    refs.sideStops[2].setAttribute('stop-color', side > 0 ? lightCol : shadowCol);

    if (refs.spurs) {
      refs.spurs.dark.setAttribute('stroke', rgba('#0a1422', 0.09 + 0.05 * pal.level));
      refs.spurs.light.setAttribute('stroke', rgba(mix(pal.light, '#ffffff', 0.4), 0.09 * pal.level));
    }

    if (refs.snow) {
      let snow = mix('#fbfbf7', pal.light, 0.25);
      snow = mix(snow, '#ffb39a', 0.6 * pal.alpenglow);
      snow = mix(shade(snow, 0.38 + 0.62 * pal.level), '#7d8db0', (1 - pal.level) * 0.45);
      snow = mix(snow, pal.horizon, 0.18 * Math.pow(1 - m.peakLayer / Math.max(1, n - 1), 1.2));
      const snowShade = mix(snow, '#5a6c8c', 0.35);
      refs.snowStops[0].setAttribute('stop-color', side > 0 ? snowShade : snow);
      refs.snowStops[1].setAttribute('stop-color', mix(snow, snowShade, 0.5));
      refs.snowStops[2].setAttribute('stop-color', side > 0 ? snow : snowShade);
    }

    // mist: strongest in the morning
    const morning = solar > 3 && solar < 11 ? 1 : 0.45;
    const mistCol = mix(pal.horizon, pal.light, 0.25);
    refs.mistStops[1].setAttribute('stop-color', mistCol);
    refs.mistStops[1].setAttribute('stop-opacity', (0.38 * morning * (0.4 + 0.6 * pal.level)).toFixed(3));
    refs.mistStops[2].setAttribute('stop-color', mistCol);
    refs.mistStops[2].setAttribute('stop-opacity', '0');

    if (refs.water) {
      refs.waterStops[0].setAttribute('stop-color', mix(pal.horizon, pal.upper, 0.35));
      refs.waterStops[1].setAttribute('stop-color', mix(pal.zenith, NIGHT_INK, 0.35));
      refs.reflection.setAttribute('opacity', (0.32 + 0.22 * pal.level).toFixed(3));
      refs.ripples.setAttribute('stroke', rgba(mix(pal.upper, '#ffffff', 0.4), 0.18 + 0.12 * pal.level));
      const glitterOn = sunUp && sun.elevation > -1;
      refs.glitter.setAttribute('opacity', glitterOn ? (0.55 * pal.glowStrength + 0.2).toFixed(3) : '0');
      refs.glitter.setAttribute('stroke', mix(pal.glow, '#ffffff', 0.4));
      for (const ln of refs.glitter.children) {
        const w = Number(ln.getAttribute('data-w'));
        ln.setAttribute('x1', (sx - w).toFixed(1));
        ln.setAttribute('x2', (sx + w).toFixed(1));
      }
    }

    svg.style.setProperty('--trail-ink', pal.level > 0.45 ? 'rgba(255,248,236,0.9)' : 'rgba(225,232,255,0.75)');
    svg.style.setProperty('--label-ink', pal.level > 0.55 ? '#1f3446' : '#eef2fb');
    svg.style.setProperty('--label-halo', pal.level > 0.55 ? 'rgba(255,250,242,0.75)' : 'rgba(10,18,40,0.6)');
    refs.lamp.setAttribute('opacity', pal.level < 0.35 ? '1' : '0');
    return { sun, pal, colors };
  }

  function setProgress(p) {
    progress = Math.max(0, Math.min(1, p));
    const pts = m.trail.points;
    const pos = C.trailPointAt(pts, progress);
    const hour = C.clockHourAt(m.trail.clock, progress);
    if (lastHour == null || Math.abs(hour - lastHour) > 0.004) {
      refs.palette = paint(hour);
      lastHour = hour;
    }
    for (const r of refs.runs) {
      const t0 = r.seg[0][4];
      const t1 = r.seg[r.seg.length - 1][4];
      let l;
      if (progress <= t0) l = 0;
      else if (progress >= t1) l = r.len;
      else {
        let q = 1;
        while (q < r.seg.length - 1 && r.seg[q][4] < progress) q++;
        const a = r.seg[q - 1][4];
        const b = r.seg[q][4];
        const f = b === a ? 1 : (progress - a) / (b - a);
        l = r.cum[q - 1] + (r.cum[q] - r.cum[q - 1]) * f;
      }
      r.walked.setAttribute('stroke-dasharray', l.toFixed(1) + ' ' + (r.len + 10).toFixed(1));
    }
    refs.hiker.setAttribute('transform', 'translate(' + pos.x.toFixed(1) + ' ' + pos.y.toFixed(1) + ')');
    refs.hiker.classList.toggle('is-hidden', !pos.visible);
    for (const c of refs.camps) c.g.classList.toggle('is-reached', progress >= c.t - 1e-6);
    refs.flag.classList.toggle('is-reached', progress >= 1);
    return state();
  }

  function state() {
    const pos = C.trailPointAt(m.trail.points, progress);
    const hour = C.clockHourAt(m.trail.clock, progress);
    return {
      progress,
      elevation: progress >= 1 ? m.elevation : pos.elevation,
      hour,
      clock: C.formatClock(hour),
      nextCamp: C.nextCamp(m.trail.camps, progress),
      lastCamp: C.lastCamp(m.trail.camps, progress),
      night: refs.palette ? refs.palette.pal.night : 0,
      level: refs.palette ? refs.palette.pal.level : 1,
    };
  }

  build();
  setProgress(progress);

  return {
    setProgress,
    state,
    setMountain(next, p) {
      m = next;
      build();
      return setProgress(p == null ? 0 : p);
    },
    celebrate() {
      svg.classList.remove('is-celebrating');
      void svg.getBoundingClientRect();
      svg.classList.add('is-celebrating');
    },
    get mountain() { return m; },
    destroy() {
      if (ro) ro.disconnect();
      svg.remove();
    },
  };
}
