// assets-v1 board: the designed asset library placed into three real views.
// Prototype of the Swift placer: terrain-standing anchors, depth scaling,
// clustered (never gridded) placement, wind on cloth.
(function () {
  'use strict';
  const NS = 'http://www.w3.org/2000/svg';
  const W = 1600;
  const H = 900;
  const ASSETS = window.__ASSETS;          // name -> svg text
  const PEAKS = window.__PEAKS;            // id -> slim mountain
  const LAND = window.__SNOWLINES;         // id -> snowline fraction from data/landscapes
  const META = window.__META;              // id -> { elev, view } in metres
  for (const k in PEAKS) PEAKS[k].id = k;
  const REDUCED = matchMedia('(prefers-reduced-motion: reduce)').matches;

  // ---------- helpers ----------
  function rng(seed) {
    let a = seed >>> 0;
    return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  const gauss = (r) => { let u = 0; for (let i = 0; i < 4; i++) u += r(); return (u - 2) / 0.58; };
  const hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
  const toHex = (c) => '#' + c.map((v) => Math.round(Math.max(0, Math.min(255, v))).toString(16).padStart(2, '0')).join('');
  const mix = (a, b, t) => { const x = hex(a); const y = hex(b); return toHex(x.map((v, i) => v + (y[i] - v) * t)); };
  const el = (tag, attrs, parent) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; };
  function rdp(pts, eps) {
    if (pts.length < 3) return pts;
    let idx = 0; let dmax = 0;
    const [x1, y1] = pts[0]; const [x2, y2] = pts[pts.length - 1];
    const dx = x2 - x1; const dy = y2 - y1; const len = Math.hypot(dx, dy) || 1;
    for (let i = 1; i < pts.length - 1; i++) { const d = Math.abs(dy * pts[i][0] - dx * pts[i][1] + x2 * y1 - y2 * x1) / len; if (d > dmax) { dmax = d; idx = i; } }
    if (dmax <= eps) return [pts[0], pts[pts.length - 1]];
    return rdp(pts.slice(0, idx + 1), eps).slice(0, -1).concat(rdp(pts.slice(idx), eps));
  }
  const poly = (pts) => 'M' + pts.map((p) => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join('L') + 'Z';
  // smooth closed shape through points (Catmull-Rom to Bezier), for hand-drawn ground
  function smooth(pts, closed) {
    const n = pts.length; let d = 'M' + pts[0][0].toFixed(1) + ',' + pts[0][1].toFixed(1);
    const P = (i) => pts[closed ? (i + n) % n : Math.max(0, Math.min(n - 1, i))];
    for (let i = 0; i < (closed ? n : n - 1); i++) {
      const p0 = P(i - 1); const p1 = P(i); const p2 = P(i + 1); const p3 = P(i + 2);
      d += 'C' + (p1[0] + (p2[0] - p0[0]) / 6).toFixed(1) + ',' + (p1[1] + (p2[1] - p0[1]) / 6).toFixed(1) + ' ' +
        (p2[0] - (p3[0] - p1[0]) / 6).toFixed(1) + ',' + (p2[1] - (p3[1] - p1[1]) / 6).toFixed(1) + ' ' + p2[0].toFixed(1) + ',' + p2[1].toFixed(1);
    }
    return d + (closed ? 'Z' : '');
  }

  // ---------- asset library ----------
  const LIB = {};
  for (const name in ASSETS) {
    const t = ASSETS[name];
    const box = t.match(/viewBox="([^"]+)"/)[1].split(/\s+/).map(Number);
    const paths = [...t.matchAll(/<path class="(\w+) (\w+)" d="([^"]+)"([^>]*)\/>/g)].map((m) => ({ mat: m[1], tone: m[2], d: m[3], sw: (m[4].match(/stroke-width="([\d.]+)"/) || [])[1] }));
    const h = Number(t.match(/data-height-m="([\d.]+)"/)[1]);
    const tip = (t.match(/data-tip="([^"]+)"/) || [])[1];
    const species = (t.match(/data-species="([^"]+)"/) || [])[1];
    LIB[name] = { species, box, paths, h, top: t.includes('data-anchor="top"'), tip: tip ? tip.split(/[ ,]+/).map(Number) : null };
  }
  const variants = (prefix) => Object.keys(LIB).filter((k) => k.startsWith(prefix));

  // ---------- palettes per time (role colours; a theme owns these) ----------
  const TIME = {
    day: { sky: ['#9fc8d8', '#b3d4df', '#c6dfe3', '#d7e7e3'], haze: '#cfe1e2', sun: '#fffaf0', rockLit: null, light: 0, night: 0,
      M: { branch: ['#4e3d31', '#5e4a3b', '#3e3027'], cloud: ['#f4f6f7', '#ffffff', '#cbd6df'], bird: '#2e2a2b', pole: ['#c8b48a', '#d9c69e', '#a08c66'], foliage: ['#6f8f4e', '#93ad62', '#4f6d3e'], trunk: ['#6b5443', '#7d6552', '#54412f'], leaf: ['#7aa04c', '#9cbd62', '#5a7d3a'], stem: ['#8aa35a', '#9cb468', '#6d8746'],
        wall: ['#ece2cf', '#f6eee0', '#c9bca3'], paint: ['#3f7f8a', '#4f939e', '#326870'], roof: ['#a9a39a', '#c4beb3', '#8a847b'], rust: ['#a4674a', '#bb7c58', '#7e4e3a'], opening: ['#4a4038', '#4a4038', '#3a322b'],
        rock: ['#a59a8c', '#c2b8a9', '#82786c'], cloth: ['#3b72b0', '#4a82c0', '#2f5f95'], line: '#00000026' },
      ground: ['#a9a86c', '#9a9a62', '#8c905a', '#b3ac76'], field: ['#b9b071', '#8fa05a', '#c4b27a', '#a0a866'], water: '#79a9ba', ripple: '#b7d6dd', road: '#c9b38c' },
    golden: { sky: ['#e9b07e', '#f1c08e', '#f6d0a0', '#f8dcb2'], haze: '#f1d0ac', sun: '#fff0c8', light: 0.35, night: 0,
      M: { branch: ['#553c2e', '#6e4c38', '#3e2c24'], cloud: ['#f3cdb0', '#ffe5c6', '#c39aa2'], bird: '#3d2a2a', pole: ['#d4b086', '#ecc896', '#9a7c62'], foliage: ['#7a8a46', '#b3a75a', '#4e5e3c'], trunk: ['#6e4f3a', '#9a6a46', '#4e3a2c'], leaf: ['#8a9a44', '#c0b058', '#5c6c3c'], stem: ['#94984f', '#b9ac5f', '#6c7444'],
        wall: ['#f0d6b2', '#ffe3bd', '#b9a08a'], paint: ['#4c7a78', '#6a8f80', '#35575e'], roof: ['#b49a84', '#e0b58c', '#7e7280'], rust: ['#b86a44', '#d88a5a', '#7e4c40'], opening: ['#4a3a34', '#4a3a34', '#3a2e2a'],
        rock: ['#b39a84', '#e0b897', '#7c6e74'], cloth: ['#4a72a8', '#6a8cb8', '#38578a'], line: '#00000026' },
      ground: ['#b8a066', '#a8925c', '#9a8656', '#c4ac72'], field: ['#c9ad6c', '#a29a58', '#d4b678', '#b2a262'], water: '#9a9aa6', ripple: '#f0c79a', road: '#d6b88c' },
    night: { sky: ['#0f1834', '#142042', '#19284e', '#1f3058'], haze: '#22325a', sun: '#efe8cf', light: 0, night: 1,
      M: { branch: ['#161d2c', '#1c2436', '#10161f'], cloud: ['#36426a', '#465482', '#283152'], bird: null, pole: ['#3a4462', '#46506e', '#2c344c'], foliage: ['#22324a', '#2c3e5a', '#18243a'], trunk: ['#1c2436', '#232d42', '#141b2a'], leaf: ['#243652', '#2e4462', '#1a2840'], stem: ['#26364e', '#2e4058', '#1c2a3e'],
        wall: ['#4a5674', '#58668a', '#36405a'], paint: ['#2c4256', '#324a60', '#223444'], roof: ['#3e4a66', '#4c5a7a', '#2c3650'], rust: ['#43445e', '#525472', '#30314a'], opening: ['#1a2030', '#1a2030', '#141826'],
        rock: ['#3a4460', '#4a5676', '#2a3248'], cloth: ['#2e4470', '#3a5482', '#24365a'], line: '#00000040', glow: '#ffd98a' },
      ground: ['#1f2a42', '#1c263c', '#192236', '#222e48'], field: ['#222e46', '#1e2a40', '#26324c', '#202c44'], water: '#1a2850', ripple: '#3c5590', road: '#2e3a56' },
  };
  const CLOTH = { day: ['#2f6fb3', '#f1eee4', '#c8443a', '#3d8b5c', '#e7b73b'], golden: ['#4a6aa6', '#f6dcbc', '#d0583a', '#5a8a5a', '#f0b84a'], night: ['#2a3f6a', '#5d6888', '#4a3450', '#2a4a48', '#5a5440'] };

  const LEAF = {
    green: ['#6f8f4e', '#93ad62', '#4f6d3e'], fresh: ['#8fae55', '#b0ca6e', '#6a8a42'], deep: ['#55763f', '#6f9150', '#3e5a30'],
    mapleRed: ['#c4452f', '#df6a42', '#8e2f22'], mapleOrange: ['#d9782f', '#efa04a', '#a2541f'], mapleNomura: ['#8a3a3c', '#a8504c', '#62282c'],
    sakura: ['#f1c3cf', '#fde0e6', '#cf97aa'], sakuraAutumn: ['#c2683a', '#dc8a4e', '#8e4a2c'],
    ginkgo: ['#e0b13a', '#f3cd58', '#b28427'], zelkovaAutumn: ['#b8763c', '#d09552', '#86552e'],
    jacaranda: ['#8e7ec6', '#ab9ddf', '#6a5ca4'], flame: ['#d2512c', '#ea743e', '#9e3a22'], mango: ['#3f6a3a', '#567f46', '#2c4c2c'],
  };
  function tone(c, T) {
    if (T.night) return c.map((v, k) => mix(v, T.M.foliage[k], 0.82));
    if (T.light) return [mix(c[0], '#e8a060', 0.16), mix(c[1], '#ffcf8a', 0.22), mix(c[2], '#5a4a5c', 0.22)];
    return c;
  }
  // which tree grows where, by season: weights of [asset prefix, leaf palette]
  const SHORE = {
    spring: [['tree/sakura', 'sakura', 5], ['tree/broadleaf', 'fresh', 3], ['tree/maple', 'fresh', 1.5], ['tree/ginkgo', 'fresh', 0.6]],
    summer: [['tree/broadleaf', 'green', 4], ['tree/broadleaf', 'deep', 1.5], ['tree/maple', 'green', 1.6], ['tree/maple', 'mapleNomura', 1], ['tree/sakura', 'deep', 1.6], ['tree/ginkgo', 'green', 0.8]],
    autumn: [['tree/maple', 'mapleRed', 3], ['tree/maple', 'mapleOrange', 2.4], ['tree/ginkgo', 'ginkgo', 1.4], ['tree/broadleaf', 'zelkovaAutumn', 2], ['tree/broadleaf', 'green', 1], ['tree/sakura', 'sakuraAutumn', 1.4]],
  };
  function pickTree(table, r) {
    const tot = table.reduce((a, e) => a + e[2], 0); let u = r() * tot;
    for (const e of table) { u -= e[2]; if (u <= 0) { const v = variants(e[0]); return { name: v[Math.floor(r() * v.length)], leaf: e[1] }; } }
    return { name: variants(table[0][0])[0], leaf: table[0][1] };
  }

  // ---------- clouds and birds (animated) ----------
  const animators = [];
  // altitude to screen: the mountain's own scale at its distance; f > 1 = farther away (lower and smaller)
  function cloudLayer(parent, d, T, specs, mirror) {
    const meta = META[d.id];
    const pxPerM = (d.hz - d.summit[1]) / (meta.elev - meta.view);
    const cols = [T.M.cloud[0], T.M.cloud[1], T.M.cloud[2]];
    const groups = [];
    for (const c of specs) {
      if (T.night && c.day) continue;
      const s = pxPerM / c.f;
      const y = d.hz - (c.alt - meta.view) * s;
      const haze = Math.min(0.5, Math.max(0, (c.f - 1) * 0.22));
      const wrap = el('g', {}, parent);
      put(wrap, c.name, c.x, y, s, { T, flip: c.flip, haze, colors: { cloud: cols } });
      let mw = null;
      if (mirror) { mw = el('g', {}, mirror.g); put(mw, c.name, c.x, y, s, { T, flip: c.flip, haze: haze + 0.3, colors: { cloud: cols.map((v) => mix(v, T.water, 0.55)) } }); }
      groups.push({ wrap, mw, v: 2.2 / c.f });
    }
    animators.push((t) => { for (const g of groups) { const dx = (((g.v * t) % (W + 900)) + (W + 900)) % (W + 900); const x = dx > 450 + W / 2 ? dx - (W + 900) : dx; g.wrap.setAttribute('transform', `translate(${x.toFixed(1)},0)`); if (g.mw) g.mw.setAttribute('transform', `translate(${x.toFixed(1)},0)`); } });
  }
  function birdPath(w, lift) {
    const L = (sgn) => `M0,0 Q${(sgn * w * 0.22).toFixed(1)},${(-w * 0.15 - lift * 0.55).toFixed(1)} ${(sgn * w / 2).toFixed(1)},${(-lift).toFixed(1)} Q${(sgn * w * 0.24).toFixed(1)},${(-w * 0.05 - lift * 0.45).toFixed(1)} 0,${(w * 0.05).toFixed(1)}Z`;
    return L(-1) + L(1);
  }
  // kind 'soar': slow circles, glides with a few slow wingbeats; 'flock': small birds crossing, flapping fast
  function birds(svg, T, specs) {
    if (!T.M.bird) return;
    const g = el('g', {}, svg);
    const list = [];
    for (const b of specs) {
      if (b.kind === 'soar') list.push({ ...b, p: el('path', { fill: T.M.bird }, g) });
      else { const r = rng(b.seed || 3); for (let i = 0; i < b.n; i++) list.push({ ...b, ox: gauss(r) * b.spread, oy: gauss(r) * b.spread * 0.35, ph: r() * 6, ws: b.w * (0.8 + r() * 0.35), p: el('path', { fill: T.M.bird }, g) }); }
    }
    animators.push((t) => {
      for (const b of list) {
        let x; let y; let w; let lift; let rot = 0;
        if (b.kind === 'soar') {
          const a = b.a0 + t * b.om;
          x = b.cx + b.R * Math.cos(a); y = b.cy + b.R * 0.32 * Math.sin(a);
          w = b.w * (1 + 0.12 * Math.sin(a));
          const beat = Math.max(0, Math.sin(t * 0.45 + b.a0 * 3)) > 0.93 ? Math.sin(t * 9) : 0;
          lift = w * (0.1 + 0.2 * beat); rot = -10 * Math.cos(a);
        } else {
          const span = W + 400;
          x = ((b.x0 + b.v * t + b.ox) % span + span) % span - 200; y = b.y0 + b.oy + 7 * Math.sin(t * 1.4 + b.ph);
          w = b.ws; lift = w * 0.38 * Math.sin(t * 13 + b.ph * 2);
        }
        b.p.setAttribute('d', birdPath(w, lift));
        b.p.setAttribute('transform', `translate(${x.toFixed(1)},${y.toFixed(1)}) rotate(${rot.toFixed(1)})`);
      }
    });
  }

  // draw one asset instance: anchor at (x, y), `s` frame units per metre
  let clipN = 0;
  function put(g, name, x, y, s, opts) {
    const a = LIB[name];
    const T = opts.T;
    const unitH = a.top ? a.box[3] - 2 : -a.box[1] - 2;   // drawn height in asset units (viewBox margin excluded)
    const scale = (a.h * s) / unitH;                    // asset units -> frame units, by real height
    const flip = opts.flip ? -1 : 1;
    const outer = el('g', { transform: `translate(${x.toFixed(1)},${y.toFixed(1)}) rotate(${(opts.rot || 0).toFixed(2)}) ${opts.skew ? 'skewX(' + opts.skew.toFixed(2) + ')' : ''} scale(${(scale * flip).toFixed(4)},${scale.toFixed(4)})` }, g);
    const bases = {};
    for (const p of a.paths) if (p.tone === 'base') bases[p.mat] = p.d;
    const clips = {};
    for (const p of a.paths) {
      let mat = p.mat === 'roof' && opts.rust ? 'rust' : p.mat;
      const cols = (opts.colors && opts.colors[mat]) || T.M[mat] || ['#f0f', '#f0f', '#f0f'];
      let fill;
      if (p.tone === 'glow') { if (!T.M.glow || (opts.dark)) continue; fill = T.M.glow; }
      else if (p.tone === 'line') { el('path', { d: p.d, fill: 'none', stroke: T.M.line, 'stroke-width': p.sw || 1, 'stroke-linecap': 'round' }, outer); continue; }
      else fill = cols[{ base: 0, lit: 1, shade: 2 }[p.tone]];
      if (opts.haze) fill = mix(fill, T.haze, opts.haze);
      const attrs = { d: p.d, fill };
      if ((p.tone === 'lit' || p.tone === 'shade') && bases[p.mat]) {
        if (!clips[p.mat]) { const id = 'k' + (clipN++); const cp = el('clipPath', { id }, outer); el('path', { d: bases[p.mat] }, cp); clips[p.mat] = id; }
        attrs['clip-path'] = `url(#${clips[p.mat]})`;
      }
      el('path', attrs, outer);
    }
    return outer;
  }

  // ---------- the mountain: real ridges, a little block shading, a real snow cap ----------
  // One shaded face behind each real summit of a ridge: bounded by the ridge
  // down to the next col and a spine falling from the summit, away from the sun.
  function faces(ridge, away, seed, minProm, bottom) {
    const pts = rdp(ridge.map((y, j) => [j * 4, y]), 4);
    const out = [];
    const r = rng(seed);
    for (let i = 1; i < pts.length - 1; i++) {
      if (!(pts[i][1] < pts[i - 1][1] && pts[i][1] < pts[i + 1][1])) continue;
      let l = i; while (l > 0 && pts[l - 1][1] >= pts[l][1]) l--;
      let k = i; while (k < pts.length - 1 && pts[k + 1][1] >= pts[k][1]) k++;
      if (Math.min(pts[l][1], pts[k][1]) - pts[i][1] < minProm) continue;
      const edge = [pts[i]];
      let j = i;
      while (j + away >= 0 && j + away < pts.length && pts[j + away][1] >= pts[j][1]) { j += away; edge.push(pts[j]); }
      const [px, py] = pts[i];
      const depth = Math.max(60, bottom - py);
      const spine = [[px, py]];
      let x = px;
      for (let y = py + 20; y < bottom + 30; y += 22) { x += away * (2.5 + r() * 4) * (depth / 420) + (r() - 0.5) * 5; spine.push([x, y]); }
      const last = edge[edge.length - 1];
      const valley = [last[0] + away * (bottom - last[1]) * 0.55, bottom + 40];
      out.push(poly([...edge, valley, ...spine.slice().reverse()]));
    }
    return out;
  }

  // snow from the landscape's snowline fraction: an irregular lower edge with
  // streaks down the gullies, never a band of constant depth
  function snowCap(ridge, summitY, base, frac, seed) {
    if (!frac) return [];
    const r = rng(seed);
    const line = summitY + frac * (base - summitY);
    const ph = [r() * 6, r() * 6];
    const streaks = [];
    for (let n = 0; n < 5; n++) streaks.push({ j: r() * 400, w: 2 + r() * 5, len: (18 + r() * 60) * frac / 0.25 });
    const edge = [];
    for (let j = 0; j < 401; j++) {
      let e = line + 12 * Math.sin(j / 23 + ph[0]) + 5 * Math.sin(j / 7.7 + ph[1]);
      for (const st of streaks) { const u = Math.abs(j - st.j) / st.w; if (u < 1) e += st.len * (1 - u * u); }
      edge.push(e);
    }
    const shapes = [];
    let run = null;
    for (let j = 0; j <= 401; j++) {
      const on = j < 401 && edge[j] > ridge[j] + 4;
      if (on) { if (!run) run = []; run.push(j); }
      else if (run) {
        if (run.length > 2) shapes.push(poly([...rdp(run.map((q) => [q * 4, ridge[q] - 2]), 1), ...rdp(run.map((q) => [q * 4, edge[q]]).reverse(), 1.4)]));
        run = null;
      }
    }
    return shapes;
  }

  function mountain(svg, d, T, sunLeft, opts) {
    opts = opts || {};
    const hz = d.hz;
    const tones = [T.sky[0], mix(T.sky[0], T.sky[1], 0.5), T.sky[1], mix(T.sky[1], T.sky[2], 0.5), T.sky[2], mix(T.sky[2], T.sky[3], 0.5), T.sky[3]];
    const top = hz - 470; const cuts = [0, 0.34, 0.52, 0.66, 0.77, 0.86, 0.93];
    tones.forEach((c, i) => el('rect', { x: 0, y: i ? (top + (hz - top) * cuts[i]).toFixed(1) : 0, width: W, height: H, fill: c }, svg));
    // sun or moon on the lit side
    const sun = { x: sunLeft ? 300 : 1300, y: T.night ? 140 : T.light ? hz - 230 : 130, low: !!T.light, night: !!T.night };
    if (T.night) {
      const r = rng(9); for (let i = 0; i < 90; i++) el('circle', { cx: r() * W, cy: r() * (hz - 280), r: 0.7 + r() * 1.2, fill: '#e8ecff', opacity: 0.35 + r() * 0.6 }, svg);
      el('circle', { cx: sun.x, cy: sun.y, r: 26, fill: T.sun }, svg); el('circle', { cx: sun.x + 11, cy: sun.y - 7, r: 23, fill: T.sky[0] }, svg);
    } else if (T.light) {
      el('circle', { cx: sun.x, cy: sun.y, r: 92, fill: mix(T.sky[3], T.sun, 0.45) }, svg); el('circle', { cx: sun.x, cy: sun.y, r: 56, fill: T.sun }, svg);
    } else el('circle', { cx: sun.x, cy: sun.y, r: 26, fill: T.sun }, svg);

    const rock = T.night ? ['#2c3858', '#1e2742', '#253050'] : T.light ? ['#c09a84', '#6e6680', '#957f84'] : ['#8d929c', '#626774', '#777c88'];
    const away = sunLeft ? 1 : -1;
    const base = d.water != null ? d.water : H;
    for (let i = 0; i < d.peak; i++) {
      const t = 0.22 + 0.2 * i / Math.max(1, d.peak - 1);
      const P = poly([[0, H], ...rdp(d.ridges[i].map((y, j) => [j * 4, y]), 3), [W, H]]);
      el('path', { d: P, fill: mix(T.sky[3], rock[0], t) }, svg);
      const id = 'far' + i + svg.id; const cp = el('clipPath', { id }, svg); el('path', { d: P }, cp);
      const g = el('g', { 'clip-path': `url(#${id})` }, svg);
      for (const f of faces(d.ridges[i], away, 31 + i, 28, base)) el('path', { d: f, fill: mix(T.sky[3], rock[1], t) }, g);
    }
    if (opts.behind) opts.behind();
    const heroR = d.ridges[d.peak];
    const hero = rdp(heroR.map((y, j) => [j * 4, y]), 1.1);
    const heroD = poly([[0, H], ...hero, [W, H]]);
    el('path', { d: heroD, fill: rock[0] }, svg);
    const hid = 'hero' + svg.id; const cp = el('clipPath', { id: hid }, svg); el('path', { d: heroD }, cp);
    const g = el('g', { 'clip-path': `url(#${hid})` }, svg);
    const minor = faces(heroR, away, 77, 12, base);
    const major = faces(heroR, away, 5, 40, base);
    for (const f of minor) el('path', { d: f, fill: rock[2] }, g);   // a few small mid-tone facets
    for (const f of major) el('path', { d: f, fill: rock[1] }, g);   // one shaded face per real summit
    const sid = 'shd' + svg.id; const scp = el('clipPath', { id: sid }, svg); for (const f of major) el('path', { d: f }, scp);
    const snowCol = T.night ? ['#b6c5e6', '#7f91c0'] : T.light ? ['#ffe2c6', '#b4a3c0'] : ['#fbfaf5', '#c3d4e3'];
    const snow = snowCap(heroR, d.summit[1], base, opts.snowline, 41);
    for (const sh of snow) { el('path', { d: sh, fill: snowCol[0] }, g); el('path', { d: sh, fill: snowCol[1], 'clip-path': `url(#${sid})` }, g); }
    for (let i = d.peak + 1; i < d.ridges.length; i++) {
      const pts = rdp(d.ridges[i].map((y, j) => [j * 4, y]), 2);
      const P = poly([[0, H], ...pts, [W, H]]);
      el('path', { d: P, fill: opts.nearRock ? mix(rock[0], '#000000', 0.12) : mix(rock[1], T.ground[2], 0.55) }, svg);
      if (opts.nearRock) {
        const id = 'near' + i + svg.id; const ncp = el('clipPath', { id }, svg); el('path', { d: P }, ncp);
        const ng = el('g', { 'clip-path': `url(#${id})` }, svg);
        const nf = faces(d.ridges[i], away, 13, 30, H);
        for (const f of nf) el('path', { d: f, fill: mix(rock[1], '#000000', 0.12) }, ng);
        const nid = 'nsh' + i + svg.id; const ns = el('clipPath', { id: nid }, svg); for (const f of nf) el('path', { d: f }, ns);
        for (const sh of snowCap(d.ridges[i], Math.min(...d.ridges[i]), H, opts.nearSnow || 0.3, 57)) { el('path', { d: sh, fill: snowCol[0] }, ng); el('path', { d: sh, fill: snowCol[1], 'clip-path': `url(#${nid})` }, ng); }
      }
    }
    return { sun, heroD, major, minor, snow, rock, snowCol, summitY: d.summit[1] };
  }

  // the mountain and the sky mirrored in still water, with the sun's or moon's glitter path
  function reflect(svg, M, T, wy) {
    const id = 'water' + svg.id; const cp = el('clipPath', { id }, svg); el('rect', { x: 0, y: wy, width: W, height: H - wy }, cp);
    const g = el('g', { 'clip-path': `url(#${id})` }, svg);
    const fit = Math.min(1, ((H - wy) * 0.92) / Math.max(1, wy - M.summitY));
    const m = el('g', { transform: `translate(0,${wy}) scale(1,${-fit}) translate(0,${-wy})` }, g);
    g.dataset.fit = fit.toFixed(2);
    const k = 0.34;   // water tints the reflection
    el('path', { d: M.heroD, fill: mix(M.rock[0], T.water, k) }, m);
    const hid = 'rh' + svg.id; const hcp = el('clipPath', { id: hid }, svg); el('path', { d: M.heroD }, hcp);
    const mg = el('g', { 'clip-path': `url(#${hid})` }, m);
    for (const f of M.minor) el('path', { d: f, fill: mix(M.rock[2], T.water, k) }, mg);
    for (const f of M.major) el('path', { d: f, fill: mix(M.rock[1], T.water, k) }, mg);
    for (const sh of M.snow) el('path', { d: sh, fill: mix(M.snowCol[0], T.water, k + 0.08) }, mg);
    // wind lines break the mirror, closer together near the far shore
    const r = rng(23);
    for (let i = 0; i < 9; i++) {
      const y = wy + 10 + i * i * 2.6 + r() * 3;
      for (let x = -40 + r() * 200; x < W; x += 260 + r() * 240) el('rect', { x: x.toFixed(0), y: y.toFixed(1), width: (90 + r() * 200).toFixed(0), height: 2 + i * 0.3, rx: 1, fill: T.water, opacity: 0.85 }, g);
    }
    // glitter: long and bright under a low sun or the moon, a soft sheen under a high sun
    const S = M.sun;
    const col = S.night ? '#c9d3f2' : mix(T.sun, '#ffffff', 0.2);
    const reach = S.night ? 0.8 : S.low ? 1 : 0.35;
    for (let i = 0; i < 26 * reach; i++) {
      const t = i / 26;
      const y = wy + 4 + (H - wy) * t * t * 1.05;
      const w = (10 + 140 * t) * (S.low ? 1 : 0.6) * (0.5 + r());
      el('rect', { x: (S.x - w / 2 + (r() - 0.5) * 30 * t).toFixed(1), y: y.toFixed(1), width: w.toFixed(1), height: (1.2 + 2.5 * t).toFixed(1), rx: 1, fill: col, opacity: (S.night ? 0.6 : S.low ? 1 : 0.55) * (1 - 0.4 * t) }, g);
    }
    return g;
  }

  // ---------- vignette 1: Lake Kawaguchi shore ----------
  function kawaguchi(svg, T, seed) {
    const d = PEAKS.fuji;
    const table = SHORE[state.season];
    const M = mountain(svg, d, T, true, { snowline: LAND.fuji, behind: () => cloudLayer(svg, d, T, [
      { name: 'cloud/cumulus-c', alt: 2700, f: 1.9, x: 1290 }, { name: 'cloud/cumulus-a', alt: 2300, f: 1.5, x: 170, day: true },
      { name: 'cloud/cumulus-b', alt: 1900, f: 3.2, x: 1500 }]) });
    const wy = d.water || 760;
    el('rect', { x: 0, y: wy, width: W, height: H - wy, fill: T.water }, svg);
    const wg = reflect(svg, M, T, wy);
    const fit = Number(wg.dataset.fit);
    const mirror = { g: el('g', { transform: `translate(0,${wy}) scale(1,${-fit}) translate(0,${-wy})` }, wg) };
    // the cloud belt across Fuji's flank, and its reflection
    cloudLayer(svg, d, T, [{ name: 'cloud/stratus-a', alt: 2250, f: 1, x: 1010 }, { name: 'cloud/stratus-b', alt: 2450, f: 1.1, x: 560, flip: true }], mirror);
    // far shore: a soft band of broadleaf forest, drawn as one lumpy silhouette with a few crowns standing out
    const r = rng(seed);
    const far = []; for (let x = -20; x <= W + 20; x += 26) far.push([x, wy - 10 - 8 * Math.sin(x / 180) - r() * 7]);
    const farD = smooth([[-20, wy + 2], ...far, [W + 20, wy + 2]], false) + `L${W + 20},${wy + 2}L-20,${wy + 2}Z`;
    const farCol = mix(tone(LEAF[{ spring: 'fresh', summer: 'deep', autumn: 'zelkovaAutumn' }[state.season]], T)[2], T.haze, 0.45);
    el('path', { d: farD, fill: farCol }, svg);
    el('path', { d: farD, fill: mix(farCol, T.water, 0.4), transform: `translate(0,${wy}) scale(1,${-Number(wg.dataset.fit)}) translate(0,${-wy})` }, wg);
    const farG = el('g', {}, svg);
    for (let i = 0; i < 30; i++) { const x = r() * W; const tr = pickTree(table, r); put(farG, tr.name, x, wy + 1, 0.85 + r() * 0.5, { T, haze: 0.42, colors: { foliage: tone(LEAF[tr.leaf], T) } }); }
    // near shore: grassy bank with a clump of broadleaf trees on the left and a lone tree on the right
    const bank = [[-20, 812], [140, 806], [300, 818], [460, 838], [620, 860], [800, 872], [1000, 868], [1200, 852], [1380, 836], [1620, 828]];
    el('path', { d: smooth(bank, false) + `L${W + 20},${H + 10}L-20,${H + 10}Z`, fill: T.ground[1] }, svg);
    const groundAt = (x) => { for (let i = 1; i < bank.length; i++) if (x <= bank[i][0]) { const t = (x - bank[i - 1][0]) / (bank[i][0] - bank[i - 1][0]); return bank[i - 1][1] + (bank[i][1] - bank[i - 1][1]) * t; } return bank[bank.length - 1][1]; };
    const items = [];
    const clump = (cx, n, spread, sBase) => { for (let i = 0; i < n; i++) { const x = cx + gauss(r) * spread; const tr = pickTree(table, r); items.push({ ...tr, x, y: groundAt(x) + 2 + r() * 10, s: sBase * (0.88 + r() * 0.24) }); } };
    clump(140, 8, 110, 19); clump(470, 3, 60, 15); clump(1400, 4, 70, 16); clump(860, 2, 50, 11);
    items.push({ ...pickTree(table, r), x: 1590, y: H + 6, s: 34 });
    for (let i = 0; i < 3; i++) { const x = 380 + r() * 900; items.push({ name: 'rock/boulder-' + 'ab'[i % 2], x, y: groundAt(x) + 4, s: 9 }); }
    items.sort((a, b) => a.y - b.y).forEach((it) => put(svg, it.name, it.x, it.y, it.s, { T, colors: it.leaf ? { foliage: tone(LEAF[it.leaf], T) } : null }));
    birds(svg, T, [{ kind: 'soar', cx: 1010, cy: 560, R: 130, om: 0.16, a0: 0.4, w: 26 }, { kind: 'soar', cx: 1180, cy: 500, R: 80, om: -0.21, a0: 2.2, w: 19 },
      { kind: 'flock', n: 6, x0: 300, y0: 712, v: 34, spread: 26, w: 9, seed: 4 }]);
  }

  // ---------- vignette 2: Kilimanjaro above the Moshi foothills ----------
  function moshi(svg, T, seed) {
    const d = PEAKS.kilimanjaro;
    mountain(svg, d, T, true, { snowline: LAND.kilimanjaro, behind: () => cloudLayer(svg, d, T, [{ name: 'cloud/cumulus-a', alt: 3200, f: 1.6, x: 230, day: true }, { name: 'cloud/cumulus-c', alt: 2400, f: 2.6, x: 1460 }]) });
    // Kilimanjaro's cloud belt sits on the forest zone, with Kibo's snow above it
    cloudLayer(svg, d, T, [{ name: 'cloud/stratus-a', alt: 2500, f: 1, x: 640 }, { name: 'cloud/stratus-b', alt: 2750, f: 1.05, x: 1330, flip: true }, { name: 'cloud/cumulus-b', alt: 2900, f: 1, x: 960 }]);
    const r = rng(seed);
    // the plain as depth: d=0 at the far edge (y0), d=1 at the bottom of the frame
    const y0 = 690; const y1 = H + 40;
    const depthY = (t, x) => y0 + (y1 - y0) * Math.pow(t, 1.5) + 8 * Math.sin(x / 210 + t * 4) * (1 - t * 0.6);
    const scaleAt = (t) => 1.6 + 12 * Math.pow(t, 1.5);
    // ground with hand-drawn field patches, larger and fewer toward the viewer
    el('path', { d: `M0,${y0 - 6} ` + smooth([[0, y0 - 6], [400, y0 - 12], [800, y0 - 4], [1200, y0 - 14], [1600, y0 - 6]], false).slice(1) + `L${W},${H}L0,${H}Z`, fill: T.ground[0] }, svg);
    for (let row = 0; row < 7; row++) {
      const t = (row + 0.5) / 7;
      for (let x = -60 + r() * 80; x < W + 60;) {
        const w = 80 + 260 * t + r() * 120; const h = 6 + 40 * t * t;
        const cx = x + w / 2; const cy = depthY(t, cx);
        const pts = []; for (let k = 0; k < 9; k++) { const a = (k / 9) * Math.PI * 2; pts.push([cx + Math.cos(a) * w / 2 * (0.86 + r() * 0.2), cy + Math.sin(a) * h / 2 * (0.8 + r() * 0.3)]); }
        if (r() < 0.62) el('path', { d: smooth(pts, true), fill: T.field[Math.floor(r() * 4)] }, svg);
        x += w + 10 + r() * 60;
      }
    }
    // a red-earth road winding toward the viewer
    const road = []; for (let t = 0; t <= 1.001; t += 0.05) { const x = 900 + 260 * Math.sin(t * 2.6) - 300 * t; road.push([x, depthY(t, x)]); }
    const left = road.map(([x, y], i) => [x - (1.2 + 26 * Math.pow(i / 20, 1.5)), y]); const right = road.map(([x, y], i) => [x + (1.2 + 26 * Math.pow(i / 20, 1.5)), y]).reverse();
    el('path', { d: smooth([...left, ...right], true), fill: T.road }, svg);
    // villages: three clusters along the road and on the flat, gardens of bananas and trees around houses
    const items = [];
    const houses = variants('house/moshi');
    const cluster = (cx, ct, n) => {
      const placed = [];
      for (let i = 0, tries = 0; i < n && tries < n * 20; tries++) {
        const t = Math.max(0.02, Math.min(0.98, ct + gauss(r) * 0.06));
        const s = scaleAt(t);
        const x = cx + gauss(r) * (60 + 220 * t);
        if (placed.some((p) => Math.abs(p.x - x) < 24 * s / 1.6 && Math.abs(p.t - t) < 0.035)) continue;
        placed.push({ x, t }); i++;
        const y = depthY(t, x) + 1;
        items.push({ name: houses[Math.floor(r() * houses.length)], x, y, s, rust: r() < 0.55, colors: r() < 0.35 ? { wall: [['#e9c9a6', '#f4d7b6', '#c4a688'], ['#cfdcd2', '#dfe9e0', '#a9b9ae'], ['#e8d6a8', '#f3e3b8', '#c4b086']][Math.floor(r() * 3)] } : null });
        const garden = 1 + Math.floor(r() * 3);
        for (let k = 0; k < garden; k++) { const bx = x + (r() < 0.5 ? -1 : 1) * (14 + r() * 14) * s / 1.6; items.push({ name: variants('plant/banana')[Math.floor(r() * 2)], x: bx, y: depthY(t, bx) + 2 + r() * 3, s: s * (0.9 + r() * 0.3), rot: (r() - 0.5) * 6 }); }
        if (r() < 0.6) { const tx = x + (r() - 0.5) * 50 * s / 1.6; const u = r(); const sp = u < 0.45 ? ['tree/mango-a', 'mango'] : u < 0.72 ? ['tree/jacaranda-a', 'jacaranda'] : u < 0.9 ? ['tree/flame-a', 'flame'] : ['tree/broadleaf-' + 'ab'[Math.floor(r() * 2)], 'green']; items.push({ name: sp[0], leaf: sp[1], x: tx, y: depthY(t, tx) + 3, s: s * 0.85, flip: r() < 0.5 }); }
      }
    };
    cluster(860, 0.16, 8); cluster(330, 0.34, 7); cluster(1250, 0.52, 6); cluster(620, 0.74, 4);
    // a big umbrella thorn close to the viewer frames the view, cropped by the edge
    items.push({ name: 'tree/acacia-a', x: 1520, y: depthY(0.97, 1520) + 2, s: scaleAt(0.97) * 1.05 });
    for (let i = 0; i < 5; i++) { const x = 1380 + r() * 220; items.push({ name: variants('plant/banana')[i % 2], x, y: depthY(0.9, x) + r() * 20, s: scaleAt(0.92) }); }
    // acacias in the open, more of them far away, never in a row
    for (let i = 0; i < 16; i++) { const t = Math.pow(r(), 1.6) * 0.9; const x = r() * W; items.push({ name: variants('tree/acacia')[Math.floor(r() * 2)], x, y: depthY(t, x) + 1, s: scaleAt(t) * (0.85 + r() * 0.3), haze: (1 - t) * 0.25 }); }
    items.sort((a, b) => a.y - b.y).forEach((it) => put(svg, it.name, it.x, it.y, it.s, { T, rust: it.rust, flip: it.flip, colors: it.leaf ? { foliage: tone(LEAF[it.leaf], T) } : it.colors, rot: it.rot, haze: it.haze }));
    birds(svg, T, [{ kind: 'flock', n: 10, x0: 100, y0: 610, v: 46, spread: 34, w: 8, seed: 9 }, { kind: 'soar', cx: 420, cy: 430, R: 100, om: 0.13, a0: 1, w: 22 }]);
  }

  // ---------- vignette 3: Everest from Kala Patthar, with prayer flags in the wind ----------
  const flagLines = [];
  function everest(svg, T, seed) {
    const d = PEAKS.everest;
    mountain(svg, d, T, false, { snowline: LAND.everest, nearRock: true, nearSnow: 0.3, behind: () => cloudLayer(svg, d, T, [{ name: 'cloud/cumulus-a', alt: 6600, f: 2.2, x: 150, day: true }]) });
    // afternoon cloud on Nuptse's flank, and a sea of cloud filling the valley below the viewpoint
    cloudLayer(svg, d, T, [{ name: 'cloud/cumulus-b', alt: 6250, f: 1.1, x: 1220 }, { name: 'cloud/stratus-a', alt: 4950, f: 1.25, x: 1150 }, { name: 'cloud/stratus-b', alt: 5050, f: 1.5, x: 1500, flip: true }]);
    const r = rng(seed);
    // the rocky top of Kala Patthar in front
    const crest = [[-20, 790], [140, 760], [260, 742], [330, 738], [420, 752], [600, 790], [820, 820], [1100, 840], [1400, 846], [1620, 840]];
    el('path', { d: smooth(crest, false) + `L${W + 20},${H + 10}L-20,${H + 10}Z`, fill: mix(T.M.rock[2], T.ground[2], 0.5) }, svg);
    const items = [];
    for (let i = 0; i < 9; i++) { const x = r() * 900; const y = 770 + r() * 110; items.push({ name: 'rock/boulder-' + 'ab'[i % 2], x, y, s: 10 + r() * 10 }); }
    // the summit cairn: stacked boulders of decreasing size, slightly off-axis
    let cy = 786; const cx = 300;
    for (const [s, off] of [[46, 0], [36, 10], [29, -8], [22, 5], [16, -3]]) { items.push({ name: 'rock/boulder-' + (s > 30 ? 'b' : 'a'), x: cx + off, y: cy, s, top: true }); cy -= s * (s > 30 ? 0.95 : 1.4); }
    // a bamboo pole on the crest carries the far end of one string
    const poleX = 1060; const poleY = crestAt(crest, poleX) + 4; const poleS = 42;
    items.push({ name: 'structure/flag-pole-a', x: poleX, y: poleY, s: poleS, rot: 4 });
    items.push({ name: 'rock/boulder-b', x: poleX - 6, y: poleY + 6, s: 8 }); items.push({ name: 'rock/boulder-a', x: poleX + 12, y: poleY + 8, s: 6 });
    items.sort((a, b) => a.y - b.y).forEach((it) => put(svg, it.name, it.x, it.y, it.s, { T, rot: it.rot }));
    const poleTop = tipOf('structure/flag-pole-a', poleX, poleY, poleS, 4);
    birds(svg, T, [{ kind: 'soar', cx: 1180, cy: 400, R: 150, om: 0.09, a0: 0.3, w: 34 }, { kind: 'soar', cx: 560, cy: 640, R: 70, om: 0.3, a0: 1.7, w: 15 }, { kind: 'soar', cx: 600, cy: 610, R: 50, om: -0.36, a0: 4, w: 14 }]);
    const anchors = [[cx, cy + 8], [cx + 6, cy + 6], [cx - 4, cy + 10], poleTop];
    // three strings of lungta from the cairn: to off-frame anchors and to the pole
    const g = el('g', { class: 'flags' }, svg);
    const strings = [[cx, cy + 8, -40, 560, 60], [cx + 6, cy + 6, poleTop[0], poleTop[1], 70], [cx - 4, cy + 10, 60, 960, 40]];
    const supported = (x, y) => x < 0 || x > W || y > H || anchors.some(([ax, ay]) => Math.hypot(ax - x, ay - y) < 3);
    unsupported += strings.filter(([x1, y1, x2, y2]) => !supported(x1, y1) || !supported(x2, y2)).length;
    strings.forEach(([x1, y1, x2, y2, sag], si) => flagLines.push({ g: el('g', {}, g), x1, y1, x2, y2, sag, seed: seed + si * 17, T, n: Math.round(Math.hypot(x2 - x1, y2 - y1) / 46) }));
  }
  function drawFlags(time) {
    for (const L of flagLines) {
      L.g.textContent = '';
      const r = rng(L.seed);
      const gust = 0.6 + 0.4 * Math.sin(time * 0.7 + L.seed);
      const sag = L.sag * (1 - 0.18 * gust);
      const at = (t) => [L.x1 + (L.x2 - L.x1) * t, L.y1 + (L.y2 - L.y1) * t + sag * 4 * t * (1 - t)];
      const pts = []; for (let i = 0; i <= 24; i++) pts.push(at(i / 24));
      el('path', { d: 'M' + pts.map((p) => p.join(',')).join('L'), fill: 'none', stroke: L.T.night ? '#56607e' : '#6b5a4a', 'stroke-width': 1.4 }, L.g);
      const cols = CLOTH[L.T.night ? 'night' : L.T.light ? 'golden' : 'day'];
      for (let i = 1; i < L.n; i++) {
        const t = i / L.n; const [x, y] = at(t); const [xa, ya] = at(t + 0.01);
        const tangent = Math.atan2(ya - y, xa - x) * 180 / Math.PI;
        const flutter = Math.sin(time * 3.1 + i * 0.9 + L.seed) * 9 * gust + (r() - 0.5) * 10;
        const skew = 10 * gust + Math.sin(time * 2.3 + i) * 6;
        const name = r() < 0.6 ? 'cloth/prayer-flag-a' : 'cloth/prayer-flag-b';
        const col = cols[(i - 1) % 5]; const fade = r() * 0.25;
        put(L.g, name, x, y, 115 * (0.85 + r() * 0.3), { T: L.T, rot: tangent + flutter, skew, colors: { cloth: [mix(col, '#d8d2c4', fade), mix(col, '#ffffff', 0.12 + fade), mix(col, '#000000', 0.22)] } });
      }
    }
  }

  function crestAt(pts, x) { for (let i = 1; i < pts.length; i++) if (x <= pts[i][0]) { const t = (x - pts[i - 1][0]) / (pts[i][0] - pts[i - 1][0]); return pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * t; } return pts[pts.length - 1][1]; }
  // top point of a placed asset (its viewBox top centre, after scale and rotation)
  function tipOf(name, x, y, s, rot) {
    const a = LIB[name]; const unitH = -a.box[1] - 2; const k = (a.h * s) / unitH;
    const tx = (a.tip ? a.tip[0] : 0) * k; const ty = (a.tip ? a.tip[1] : a.box[1] + 2) * k;
    const c = Math.cos(rot * Math.PI / 180); const sn = Math.sin(rot * Math.PI / 180);
    return [x + tx * c - ty * sn, y + tx * sn + ty * c];
  }
  let unsupported = 0;

  // ---------- board ----------
  const state = { time: 'day', season: 'autumn' };
  function render() {
    flagLines.length = 0; unsupported = 0; animators.length = 0;
    document.querySelectorAll('svg.scene').forEach((svg) => {
      svg.textContent = '';
      const T = TIME[state.time];
      ({ kawaguchi, moshi, everest })[svg.dataset.v](svg, T, Number(svg.dataset.seed));
    });
    drawFlags(0); animators.forEach((f) => f(0));
    document.querySelectorAll('[data-season]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.season === state.season)));
    document.querySelectorAll('[data-time]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.time === state.time)));
  }
  document.querySelectorAll('[data-time]').forEach((b) => b.addEventListener('click', () => { state.time = b.dataset.time; render(); }));
  document.querySelectorAll('[data-season]').forEach((b) => b.addEventListener('click', () => { state.season = b.dataset.season; render(); }));
  document.querySelectorAll('[data-reseed]').forEach((b) => b.addEventListener('click', () => {
    const svg = document.getElementById(b.dataset.reseed); svg.dataset.seed = String(Math.floor(Math.random() * 1e6)); render();
  }));
  const q = new URLSearchParams(location.search);
  if (q.get('time')) state.time = q.get('time');
  if (q.get('season')) state.season = q.get('season');
  render();
  if (!REDUCED && !q.has('static')) { const t0 = performance.now(); const tick = (now) => { const t = (now - t0) / 1000; drawFlags(t); for (const f of animators) f(t); requestAnimationFrame(tick); }; requestAnimationFrame(tick); }
  window.__assets = { scenes: document.querySelectorAll('svg.scene path').length > 100, assets: Object.keys(LIB).length, unsupportedStrings: unsupported };
})();
