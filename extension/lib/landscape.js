// Landscape details for the Colour Block renderer: the trees, towns, meadows
// and moving things that make each real view recognisable (Moshi's tin roofs
// under Kilimanjaro, Cape Town across Table Bay, lavender at Lake Kawaguchi,
// the cog railway above Riffelsee). Features are listed per peak in
// data/landscapes.json (see docs/mountain-schema.md) and generated from the
// biome for custom mountains. Everything is drawn in 1600x900 frame units as
// flat shapes with crisp edges.
import { rng, valueNoise } from './noise.js';
import { W, H, css, mix, darken, lighten, clamp, timed, litOf } from './palette.js';

const TAU = Math.PI * 2;

// ---------------------------------------------------------------------------
// trees
// ---------------------------------------------------------------------------

/**
 * Draw one tree with its base at (x, y) and height h. `c` = { dark, lit, trunk,
 * bloom } colours, `s` = which side the light comes from (-1 left, 1 right).
 */
export function tree(g, kind, x, y, h, c, s) {
  const poly = (pts, col) => { g.fillStyle = col; g.beginPath(); g.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i < pts.length; i++) g.lineTo(pts[i][0], pts[i][1]); g.closePath(); g.fill(); };
  const ell = (cx, cy, rx, ry, col, rot) => { g.fillStyle = col; g.beginPath(); g.ellipse(cx, cy, Math.max(0.1, rx), Math.max(0.1, ry), rot || 0, 0, TAU); g.fill(); };
  const halfEll = (cx, cy, rx, ry, col) => { g.fillStyle = col; g.beginPath(); g.ellipse(cx, cy, rx, ry, 0, Math.PI, TAU); g.closePath(); g.fill(); };
  const trunk = (w, top, col) => { g.fillStyle = col || c.trunk; g.fillRect(x - w / 2, y - top, w, top); };
  switch (kind) {
    case 'fir': { // subalpine or red fir: a notched spire
      const w = h * 0.17;
      const side = (k) => [[x, y - h], [x + k * w * 0.42, y - h * 0.66], [x + k * w * 0.26, y - h * 0.64], [x + k * w * 0.72, y - h * 0.38], [x + k * w * 0.48, y - h * 0.36], [x + k * w, y - h * 0.09]];
      poly(side(1).concat(side(-1).slice(1).reverse()), c.dark);
      poly(side(s).concat([[x, y - h * 0.09]]), c.lit);
      trunk(h * 0.045, h * 0.1);
      return;
    }
    case 'spruce': { // three stacked tiers
      const w = h * 0.24;
      for (let i = 0; i < 3; i++) {
        const top = y - h + i * h * 0.27, bot = top + h * 0.42, hw = w * (0.55 + 0.32 * i);
        poly([[x, top], [x + hw, bot], [x - hw, bot]], c.dark);
        poly([[x, top], [x + s * hw, bot], [x, bot]], c.lit);
      }
      trunk(h * 0.05, h * 0.12);
      return;
    }
    case 'cedar': { // tall, slightly rounded cone (Japanese cedar)
      const w = h * 0.2;
      poly([[x, y - h], [x + w * 0.6, y - h * 0.6], [x + w, y - h * 0.15], [x - w, y - h * 0.15], [x - w * 0.6, y - h * 0.6]], c.dark);
      poly([[x, y - h], [x + s * w * 0.6, y - h * 0.6], [x + s * w, y - h * 0.15], [x, y - h * 0.15]], c.lit);
      trunk(h * 0.05, h * 0.16);
      return;
    }
    case 'pine': { // Jeffrey or ponderosa pine: tall bare trunk, layered flat pads
      trunk(h * 0.05, h * 0.86);
      g.strokeStyle = c.trunk; g.lineWidth = h * 0.02; g.lineCap = 'round';
      const pads = [[0.02, 0.97, 0.36, 0.1], [-0.17, 0.8, 0.32, 0.085], [0.18, 0.7, 0.3, 0.08], [-0.12, 0.58, 0.24, 0.07], [0.13, 0.48, 0.2, 0.06]];
      for (const [dx, hy, pw, pt] of pads) { g.beginPath(); g.moveTo(x, y - hy * h + pt * h * 0.4); g.lineTo(x + dx * h, y - hy * h); g.stroke(); }
      for (const [dx, hy, pw, pt] of pads) pad(g, x + dx * h, y - hy * h, pw * h, pt * h, c, s);
      return;
    }
    case 'redpine': { // Japanese red pine: crooked trunk, flat cloud-pruned pads
      g.strokeStyle = c.trunk; g.lineCap = 'round'; g.lineWidth = h * 0.06;
      g.beginPath(); g.moveTo(x, y); g.bezierCurveTo(x - s * h * 0.22, y - h * 0.3, x + s * h * 0.12, y - h * 0.55, x + s * h * 0.02, y - h * 0.86); g.stroke();
      g.lineWidth = h * 0.028;
      g.beginPath(); g.moveTo(x - s * h * 0.06, y - h * 0.42); g.quadraticCurveTo(x - s * h * 0.2, y - h * 0.5, x - s * h * 0.42, y - h * 0.52); g.stroke();
      g.beginPath(); g.moveTo(x + s * h * 0.06, y - h * 0.62); g.quadraticCurveTo(x + s * h * 0.22, y - h * 0.66, x + s * h * 0.38, y - h * 0.7); g.stroke();
      pad(g, x + s * h * 0.02, y - h * 0.86, h * 0.5, h * 0.11, c, s);
      pad(g, x - s * h * 0.4, y - h * 0.52, h * 0.38, h * 0.085, c, s);
      pad(g, x + s * h * 0.36, y - h * 0.7, h * 0.34, h * 0.08, c, s);
      return;
    }
    case 'round': case 'flame': case 'jacaranda': case 'blossom': { // broadleaf
      trunk(h * 0.07, h * 0.45);
      const r = h * 0.3, cy = y - h * 0.66;
      const top = kind === 'round' ? c.dark : c.bloom;
      if (kind === 'flame' || kind === 'jacaranda') { // umbrella crowns
        ell(x, cy + r * 0.25, r * 1.35, r * 0.62, kind === 'round' ? c.dark : mix2(c.bloom, c.dark));
        halfEll(x, cy + r * 0.15, r * 1.3, r * 0.75, top);
        halfEll(x + s * r * 0.35, cy, r * 0.75, r * 0.5, c.lit);
      } else {
        ell(x, cy, r, r * 0.92, top);
        g.save(); g.beginPath(); g.ellipse(x, cy, r, r * 0.92, 0, 0, TAU); g.clip();
        ell(x + s * r * 0.45, cy - r * 0.35, r * 0.8, r * 0.7, c.lit); g.restore();
      }
      return;
    }
    case 'aspen': {
      g.fillStyle = c.trunkPale || c.trunk; g.fillRect(x - h * 0.025, y - h * 0.5, h * 0.05, h * 0.5);
      ell(x, y - h * 0.62, h * 0.15, h * 0.36, c.dark);
      g.save(); g.beginPath(); g.ellipse(x, y - h * 0.62, h * 0.15, h * 0.36, 0, 0, TAU); g.clip();
      ell(x + s * h * 0.08, y - h * 0.72, h * 0.12, h * 0.3, c.lit); g.restore();
      return;
    }
    case 'acacia': { // flat-topped umbrella thorn
      g.strokeStyle = c.trunk; g.lineCap = 'round'; g.lineWidth = h * 0.04;
      g.beginPath(); g.moveTo(x, y); g.lineTo(x, y - h * 0.42); g.lineTo(x - h * 0.22, y - h * 0.78); g.moveTo(x, y - h * 0.42); g.lineTo(x + h * 0.25, y - h * 0.8); g.stroke();
      poly([[x - h * 0.62, y - h * 0.76], [x - h * 0.45, y - h * 0.94], [x + h * 0.5, y - h * 0.96], [x + h * 0.66, y - h * 0.78]], c.dark);
      poly([[x - h * 0.45, y - h * 0.94], [x + h * 0.5, y - h * 0.96], [x + h * 0.56, y - h * 0.88], [x - h * 0.5, y - h * 0.86]], c.lit);
      return;
    }
    case 'palm': {
      g.strokeStyle = c.trunk; g.lineCap = 'round'; g.lineWidth = h * 0.045;
      const tx = x + s * h * 0.12, ty = y - h;
      g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x - s * h * 0.05, y - h * 0.55, tx, ty); g.stroke();
      g.lineWidth = h * 0.05; g.strokeStyle = c.dark;
      for (let i = 0; i < 7; i++) {
        const a = -Math.PI / 2 + (i - 3) * 0.48, len = h * (0.3 + 0.05 * (3 - Math.abs(i - 3)));
        const ex = tx + Math.cos(a) * len * 1.25, ey = ty + Math.sin(a) * len * 0.55 + len * 0.42;
        g.beginPath(); g.moveTo(tx, ty); g.quadraticCurveTo(tx + Math.cos(a) * len * 0.8, ty + Math.sin(a) * len * 0.9, ex, ey); g.stroke();
      }
      g.strokeStyle = c.lit; g.lineWidth = h * 0.03;
      for (const i of [s > 0 ? 4 : 2, s > 0 ? 5 : 1]) {
        const a = -Math.PI / 2 + (i - 3) * 0.48, len = h * 0.3;
        g.beginPath(); g.moveTo(tx, ty); g.quadraticCurveTo(tx + Math.cos(a) * len * 0.8, ty + Math.sin(a) * len * 0.9, tx + Math.cos(a) * len * 1.25, ty + Math.sin(a) * len * 0.55 + len * 0.42); g.stroke();
      }
      return;
    }
    case 'banana': {
      g.fillStyle = c.trunk; g.fillRect(x - h * 0.04, y - h * 0.45, h * 0.08, h * 0.45);
      const leaves = [[-0.9, 0.32], [-0.35, 0.36], [0.3, 0.36], [0.85, 0.32], [0, 0.3]];
      leaves.forEach(([a, len], i) => {
        const ang = -Math.PI / 2 + a;
        ell(x + Math.cos(ang) * h * len * 0.6, y - h * 0.5 + Math.sin(ang) * h * len * 0.6, h * len * 0.62, h * 0.07, i === 4 ? c.lit : c.dark, ang);
      });
      return;
    }
    case 'shrub': case 'kochia': {
      halfEll(x, y, h * 0.62, h, c.dark);
      halfEll(x + s * h * 0.2, y - h * 0.12, h * 0.34, h * 0.75, c.lit);
      return;
    }
    case 'restio': { // fynbos reeds
      g.strokeStyle = c.dark; g.lineWidth = Math.max(0.6, h * 0.06); g.lineCap = 'butt';
      for (let i = -2; i <= 2; i++) { g.beginPath(); g.moveTo(x + i * h * 0.06, y); g.lineTo(x + i * h * 0.2, y - h * (0.75 + 0.25 * (1 - Math.abs(i) / 2))); g.stroke(); }
      return;
    }
    default: {
      halfEll(x, y, h * 0.5, h * 0.8, c.dark);
    }
  }
}
const mix2 = (a) => a; // umbrella underside stays the bloom colour

// A flat-bottomed foliage pad with a bumpy top (pines), lit on the sun's side.
function pad(g, cx, cy, w, t, c, s) {
  const path = () => {
    g.beginPath(); g.moveTo(cx - w / 2, cy);
    const n = 3;
    for (let i = 0; i < n; i++) {
      const bx = cx - w / 2 + (w * (i + 0.5)) / n;
      const r = w / n / 2;
      g.ellipse(bx, cy - t * 0.45, r * 1.08, t * (i === 1 ? 0.62 : 0.5), 0, Math.PI, Math.PI * 2);
    }
    g.lineTo(cx + w / 2, cy); g.closePath();
  };
  g.fillStyle = c.dark; path(); g.fill();
  g.save(); path(); g.clip();
  g.fillStyle = c.lit; g.beginPath();
  g.moveTo(cx + s * w, cy - t * 2); g.lineTo(cx - s * w * 0.05, cy - t * 2); g.lineTo(cx + s * w * 0.28, cy - t * 0.3); g.lineTo(cx + s * w, cy - t * 0.3);
  g.closePath(); g.fill(); g.restore();
}

// colours for a tree kind at this time of day
const TREE_MAT = {
  fir: 'fir', spruce: 'spruce', cedar: 'cedar', pine: 'pine', redpine: 'pine', round: 'leaf', aspen: 'aspen',
  acacia: 'acacia', palm: 'palm', banana: 'banana', shrub: 'shrub', kochia: 'kochia', restio: 'restio',
  flame: 'leafDark', jacaranda: 'leafDark', blossom: 'leaf',
};
const BLOOM = { flame: 'flame', jacaranda: 'jacaranda', blossom: 'blossom' };
function treeColors(env, kind, haze) {
  const P = env.P;
  const dark = timed(P, TREE_MAT[kind] || 'leaf', haze);
  return {
    dark: css(dark),
    lit: css(mix(dark, P.light, 0.2 * (1 - 0.75 * P.night))),
    trunk: css(timed(P, kind === 'redpine' ? 'roofBrown' : 'trunk', haze)),
    trunkPale: css(timed(P, 'trunkPale', haze)),
    bloom: BLOOM[kind] ? css(timed(P, BLOOM[kind], haze)) : null,
  };
}

// ---------------------------------------------------------------------------
// buildings
// ---------------------------------------------------------------------------

const ROOFS = {
  japan: ['roofDark', 'roofDark', 'roofBlue', 'roofDark', 'roofBrown'],
  tin: ['roofRust', 'roofTeal', 'roofTin', 'roofRust', 'roofRed', 'roofTin'],
  alpine: ['roofDark', 'roofBrown', 'roofDark'],
  lodge: ['roofBlue', 'roofGreen', 'roofRed', 'roofBlue'],
  city: ['concrete', 'wall', 'wall2'],
  cape: ['wall', 'wall2', 'concrete', 'roofRed'],
};
const WALLS = {
  japan: ['wall', 'wall2', 'wall'], tin: ['wall', 'wall2', 'wall3', 'wall'], alpine: ['roofBrown', 'wall2', 'roofBrown'],
  lodge: ['wall3', 'moraine', 'wall2'], city: ['wall', 'concrete', 'wall2'], cape: ['wall', 'wall2', 'wall'],
};

function house(g, env, x, y, w, h, style, r, haze) {
  const P = env.P;
  const pick = (arr) => arr[Math.floor(r() * arr.length)];
  const wall = timed(P, pick(WALLS[style] || WALLS.japan), haze);
  const roof = timed(P, pick(ROOFS[style] || ROOFS.japan), haze);
  const s = env.sunSide;
  g.fillStyle = css(wall); g.fillRect(x, y - h, w, h);
  // shaded end wall
  g.fillStyle = css(darken(wall, 0.14)); const ew = w * 0.28; g.fillRect(s > 0 ? x : x + w - ew, y - h, ew, h);
  const o = w * 0.08;
  g.fillStyle = css(roof); g.beginPath();
  if (style === 'tin' || style === 'lodge') { // low single pitch
    g.moveTo(x - o, y - h); g.lineTo(x - o, y - h - h * 0.28); g.lineTo(x + w + o, y - h - h * 0.12); g.lineTo(x + w + o, y - h);
  } else if (style === 'city' || style === 'cape') { // flat roof
    g.rect(x - o * 0.4, y - h - Math.max(0.8, h * 0.08), w + o * 0.8, Math.max(0.8, h * 0.08));
  } else if (r() < 0.55) { // side-on ridge
    const rh = h * (style === 'alpine' ? 0.62 : 0.48);
    g.moveTo(x - o, y - h); g.lineTo(x + w * 0.2, y - h - rh); g.lineTo(x + w * 0.8, y - h - rh); g.lineTo(x + w + o, y - h);
  } else { // gable end
    const rh = h * (style === 'alpine' ? 0.8 : 0.6);
    g.moveTo(x - o, y - h); g.lineTo(x + w / 2, y - h - rh); g.lineTo(x + w + o, y - h);
  }
  g.closePath(); g.fill();
  // windows: dark by day, some lit at night
  const win = h > 3 && w > 4;
  if (win) {
    const lit = P.night > 0.35;
    const n = Math.max(1, Math.floor(w / 4));
    const ws = Math.max(0.7, Math.min(1.6, h * 0.22));
    for (let i = 0; i < n; i++) {
      const wx = x + (i + 0.5) * (w / n) - ws / 2, wy = y - h * 0.62;
      if (lit) {
        if (r() < 0.55) { g.fillStyle = css(env.lampColor); g.fillRect(wx, wy, ws, ws * 1.2); if (env.lights && y > env.wy - 14) env.lights.push([wx + ws / 2, y]); }
      } else { r(); g.fillStyle = css(darken(wall, 0.42)); g.fillRect(wx, wy, ws, ws * 1.2); }
    }
  }
}

function tower(g, env, x, y, w, h, r, haze) {
  const P = env.P, s = env.sunSide;
  const base = timed(P, ['tower', 'concrete', 'glass', 'wall', 'tower'][Math.floor(r() * 5)], haze);
  g.fillStyle = css(base); g.fillRect(x, y - h, w, h);
  g.fillStyle = css(darken(base, 0.16)); const sw = w * 0.35; g.fillRect(s > 0 ? x : x + w - sw, y - h, sw, h);
  if (r() < 0.35) { g.fillStyle = css(darken(base, 0.08)); g.fillRect(x + w * 0.2, y - h - h * 0.08, w * 0.6, h * 0.08); }
  const lit = P.night > 0.35;
  for (let yy = y - h + 2; yy < y - 2; yy += 2.6) {
    for (let xx = x + 1.2; xx < x + w - 1.2; xx += 2.2) {
      const on = r() < (lit ? 0.42 : 0.0);
      if (lit && on) { g.fillStyle = css(env.lampColor); g.fillRect(xx, yy, 1, 1.2); }
    }
  }
  if (!lit) { g.fillStyle = css(darken(base, 0.28)); for (let yy = y - h + 2.5; yy < y - 2; yy += 3.2) g.fillRect(x + w * 0.12, yy, w * 0.76, 0.7); }
}

function crane(g, env, x, y, h, haze) {
  const c = timed(env.P, 'crane', haze);
  g.strokeStyle = css(c); g.lineWidth = Math.max(0.9, h * 0.035); g.lineCap = 'butt';
  g.beginPath();
  g.moveTo(x - h * 0.18, y); g.lineTo(x - h * 0.12, y - h * 0.7); g.lineTo(x + h * 0.12, y - h * 0.7); g.lineTo(x + h * 0.18, y);
  g.moveTo(x - h * 0.5, y - h * 0.7); g.lineTo(x + h * 0.55, y - h * 0.7);
  g.moveTo(x - h * 0.1, y - h * 0.7); g.lineTo(x, y - h); g.lineTo(x + h * 0.1, y - h * 0.7);
  g.moveTo(x, y - h); g.lineTo(x + h * 0.55, y - h * 0.7); g.moveTo(x, y - h); g.lineTo(x - h * 0.5, y - h * 0.7);
  g.stroke();
}

function landmark(g, env, lm, y, haze) {
  const P = env.P, x = lm.x, h = lm.h || 40;
  const wall = timed(P, 'wall', haze), shade = darken(wall, 0.15);
  g.fillStyle = css(wall);
  switch (lm.kind) {
    case 'minaret': {
      const w = h * 0.075;
      g.fillRect(x - w / 2, y - h, w, h);
      g.fillStyle = css(shade); g.fillRect(x + (env.sunSide > 0 ? -w / 2 : 0), y - h, w / 2, h);
      g.fillStyle = css(wall); g.fillRect(x - w * 0.9, y - h * 0.72, w * 1.8, h * 0.035);
      g.fillStyle = css(timed(P, 'roofGreen', haze)); g.beginPath(); g.moveTo(x - w * 0.6, y - h); g.lineTo(x, y - h * 1.14); g.lineTo(x + w * 0.6, y - h); g.closePath(); g.fill();
      if (lm.dome) { g.fillStyle = css(wall); g.beginPath(); g.ellipse(x + h * 0.3, y - h * 0.24, h * 0.16, h * 0.14, 0, Math.PI, TAU); g.fill(); g.fillRect(x + h * 0.12, y - h * 0.24, h * 0.36, h * 0.24); }
      return;
    }
    case 'church': {
      const w = h * 0.16;
      g.fillRect(x - w / 2, y - h * 0.75, w, h * 0.75);
      g.fillStyle = css(timed(P, 'roofRed', haze)); g.beginPath(); g.moveTo(x - w * 0.6, y - h * 0.75); g.lineTo(x, y - h); g.lineTo(x + w * 0.6, y - h * 0.75); g.closePath(); g.fill();
      return;
    }
    case 'stadium': {
      const rx = h, ry = h * 0.24;
      g.fillStyle = css(darken(wall, 0.25)); g.fillRect(x - rx * 0.96, y - ry * 0.7, rx * 1.92, ry * 0.7);
      g.fillStyle = css(timed(P, 'stadium', haze)); g.beginPath(); g.ellipse(x, y - ry * 0.7, rx, ry, 0, Math.PI, TAU); g.fill();
      return;
    }
    case 'cairn': {
      const c = timed(P, 'cairn', haze);
      for (let i = 0; i < 4; i++) { g.fillStyle = css(i % 2 ? darken(c, 0.12) : c); g.beginPath(); g.ellipse(x, y - h * (0.12 + i * 0.22), h * (0.32 - i * 0.06), h * 0.12, 0, 0, TAU); g.fill(); }
      return;
    }
    case 'chorten': { // small Buddhist stupa
      g.fillRect(x - h * 0.3, y - h * 0.22, h * 0.6, h * 0.22);
      g.beginPath(); g.ellipse(x, y - h * 0.22, h * 0.22, h * 0.2, 0, Math.PI, TAU); g.fill();
      g.fillStyle = css(timed(P, 'bloomYellow', haze)); g.fillRect(x - h * 0.05, y - h * 0.72, h * 0.1, h * 0.32);
      return;
    }
    default:
  }
}

// ---------------------------------------------------------------------------
// static feature painters (cached; redrawn when the light changes)
// ---------------------------------------------------------------------------

function noiseFn(seed) { const n = valueNoise(seed); return (x) => (n(x) + 1) / 2; }

function topLine(env, f) {
  const L = f.layer === 'hero' ? env.heroIdx : f.layer == null || f.layer === 'near' ? env.nearIdx : f.layer;
  const nz = noiseFn((f.seed || 3) * 31 + 7);
  if (typeof f.top === 'number') {
    const amp = f.amp == null ? 14 : f.amp;
    return (x) => Math.max(env.ridge(L, x) + 1, f.top + (nz(x * 0.012) - 0.5) * 2 * amp);
  }
  return (x) => env.ridge(L, x) + (f.offset || 0);
}

function bottomOf(env, f) {
  if (f.bottom === 'water' && env.wy != null) return () => env.wy;
  if (typeof f.bottom === 'number') return () => f.bottom;
  return () => H + 4;
}

function canopy(g, env, f, r) {
  const top = topLine(env, f), bottom = bottomOf(env, f);
  const x0 = f.from == null ? -10 : f.from, x1 = f.to == null ? W + 10 : f.to;
  const kinds = [].concat(f.kind || 'spruce');
  const [s0, s1] = f.size || [12, 22];
  const rows = Math.max(1, Math.round((f.rows || 3) * (env.detail < 0.7 ? 0.7 : 1)));
  const haze = f.haze || 0;
  const under = timed(env.P, f.under || TREE_MAT[kinds[0]] || 'forest', haze);
  // the forest floor under the crowns, tapered at the ends
  const taper = (x) => Math.min(1, (x - x0) / 40, (x1 - x) / 40);
  g.fillStyle = css(darken(under, 0.08)); g.beginPath();
  for (let x = x0; x <= x1; x += 6) { const t = clamp(taper(x), 0, 1); const y = top(x) + s0 * 0.35 + (1 - t) * 60; if (x === x0) g.moveTo(x, y); else g.lineTo(x, y); }
  const nzd = noiseFn((f.seed || 3) * 7 + 2);
  const floor = (x) => (f.depth ? Math.min(bottom(x), top(x) + f.depth * (0.6 + 0.8 * nzd(x * 0.02))) : bottom(x));
  for (let x = x1; x >= x0; x -= 6) g.lineTo(x, floor(x));
  g.closePath(); g.fill();
  const gap = f.gap || 0.5;
  for (let row = 0; row < rows; row++) {
    const k = rows === 1 ? 0 : row / (rows - 1);
    const size = s0 + (s1 - s0) * k;
    const yOff = row * (f.rowGap || size * 0.55);
    const colsByKind = {};
    for (let x = x0 + r() * size * gap; x < x1; x += size * gap * (0.7 + r() * 0.6) / env.detailX) {
      const t = taper(x);
      if (t <= 0 || r() > t + 0.15) continue;
      const kind = kinds[Math.floor(r() * kinds.length)];
      const base = top(x) + yOff + (r() - 0.5) * size * 0.3;
      if (base > floor(x) + (f.depth ? size * 0.3 : -2)) continue;
      const c = colsByKind[kind] || (colsByKind[kind] = treeColors(env, kind, haze));
      tree(g, kind, x, base, size * (0.75 + r() * 0.5), c, env.sunSide);
    }
  }
}

function scatter(g, env, f, r) {
  const [y0, y1] = f.y;
  const x0 = f.from == null ? 0 : f.from, x1 = f.to == null ? W : f.to;
  const [s0, s1] = f.size || [10, 30];
  const kinds = [].concat(f.kind);
  const n = Math.round((f.count || 20) * Math.max(0.5, env.detail));
  const items = [];
  for (let i = 0; i < n; i++) items.push([x0 + r() * (x1 - x0), y0 + r() * (y1 - y0), kinds[Math.floor(r() * kinds.length)], r()]);
  items.sort((a, b) => a[1] - b[1]);
  const cache = {};
  for (const [x, y, kind, q] of items) {
    const k = y1 === y0 ? 1 : (y - y0) / (y1 - y0);
    const c = cache[kind] || (cache[kind] = treeColors(env, kind, f.haze || 0));
    tree(g, kind, x, y, (s0 + (s1 - s0) * k) * (0.8 + q * 0.4), c, env.sunSide);
  }
}

function trees(g, env, f) {
  const cache = {};
  for (const [x, y, h, kind0] of f.at) {
    const kind = kind0 || f.kind;
    const c = cache[kind] || (cache[kind] = treeColors(env, kind, f.haze || 0));
    tree(g, kind, x, y, h, c, f.facing || env.sunSide);
  }
}

function ground(g, env, f, r) {
  const nz = noiseFn((f.seed || 5) * 17 + 1);
  const x0 = f.from == null ? -10 : f.from, x1 = f.to == null ? W + 10 : f.to;
  const amp = f.amp == null ? 10 : f.amp, freq = f.freq || 0.006;
  const yAt = (x) => {
    let y = f.y + (nz(x * freq) - 0.5) * 2 * amp;
    if (f.tilt) y += f.tilt * (x - W / 2) / W;
    if (f.edges) { const e = Math.pow(Math.abs(x - W / 2) / (W / 2), 3); y -= f.edges * e; }
    return y;
  };
  const col = timed(env.P, f.material || 'meadow', f.haze || 0);
  g.fillStyle = css(col); g.beginPath(); g.moveTo(x0, H + 4);
  for (let x = x0; x <= x1; x += 6) g.lineTo(x, yAt(x));
  g.lineTo(x1, H + 4); g.closePath(); g.fill();
  if (f.lit !== false) { // a sunlit lip along the top
    g.fillStyle = css(litOf(env.P, lighten(col, 0.08))); g.beginPath();
    for (let x = x0; x <= x1; x += 6) { const y = yAt(x); if (x === x0) g.moveTo(x, y); else g.lineTo(x, y); }
    for (let x = x1; x >= x0; x -= 6) g.lineTo(x, yAt(x) + (f.lip || 3));
    g.closePath(); g.fill();
  }
  if (f.stripe) { // a second, nearer band
    const c2 = timed(env.P, f.stripe.material, 0);
    g.fillStyle = css(c2); g.beginPath(); g.moveTo(x0, H + 4);
    for (let x = x0; x <= x1; x += 6) g.lineTo(x, yAt(x) + f.stripe.dy + (nz(x * freq * 1.7 + 30) - 0.5) * amp);
    g.lineTo(x1, H + 4); g.closePath(); g.fill();
  }
  env.groundTop = env.groundTop || [];
  env.groundTop.push(yAt);
}

function town(g, env, f, r) {
  const haze = f.haze || 0;
  const rows = f.rows || [{ y: f.y, h: f.h || [5, 9] }];
  const x0 = f.from == null ? 0 : f.from, x1 = f.to == null ? W : f.to;
  const nz = noiseFn((f.seed || 9) * 13);
  rows.forEach((row, ri) => {
    const [h0, h1] = row.h || [5, 9];
    const density = row.density == null ? 0.8 : row.density;
    const treeKinds = row.trees ? [].concat(row.trees) : null;
    const cache = {};
    for (let x = x0 + r() * 6; x < x1;) {
      const h = h0 + r() * (h1 - h0);
      const w = h * (row.wide || 1.3) * (0.8 + r() * 0.7);
      const cluster = nz(x * 0.01 + ri * 7);
      const base = (typeof row.y === 'number' ? row.y : env.wy) + (r() - 0.5) * (row.jitter || 0);
      if (treeKinds && r() < (row.treeChance || 0.25)) {
        const kind = treeKinds[Math.floor(r() * treeKinds.length)];
        const c = cache[kind] || (cache[kind] = treeColors(env, kind, haze));
        tree(g, kind, x + w / 2, base + 0.5, h * (row.treeScale || 2.2) * (0.8 + r() * 0.4), c, env.sunSide);
      } else if (r() < density * (0.45 + cluster)) {
        house(g, env, x, base, w, h, row.style || f.style || 'japan', r, haze);
      }
      x += w + r() * (row.gap == null ? 2 : row.gap);
    }
    for (const lm of f.landmarks || []) if ((lm.row || 0) === ri) landmark(g, env, lm, typeof row.y === 'number' ? row.y : env.wy, haze);
  });
}

function city(g, env, f, r) {
  const haze = f.haze || 0, y = f.y;
  const [c0, c1] = f.cbd;
  // low-rise blocks along the shore
  for (const lm of f.landmarks || []) if (lm.behind) landmark(g, env, lm, y, haze);
  for (let pass = 0; pass < 2; pass++) {
    for (let x = f.from + r() * 4; x < f.to;) {
      const w = 5 + r() * 9, h = (pass ? 3 : 5) + r() * (pass ? 4 : 6);
      house(g, env, x, y + pass * 2.5, w, h, 'cape', r, haze);
      x += w + r() * 1.5;
    }
    if (pass === 0) {
      // the business district: tallest in the middle
      const towers = [];
      for (let x = c0; x < c1;) {
        const w = 6 + r() * 8, k = 1 - Math.pow((x + w / 2 - (c0 + c1) / 2) / ((c1 - c0) / 2), 2);
        towers.push([x, w, 10 + (f.tall - 10) * clamp(k, 0, 1) * (0.55 + r() * 0.45)]);
        x += w + r() * 2.5;
      }
      towers.sort((a, b) => a[2] - b[2]).reverse();
      towers.sort(() => r() - 0.5);
      for (const [x, w, h] of towers) tower(g, env, x, y, w, h, r, haze);
      for (const cx of f.cranes || []) crane(g, env, cx, y, f.craneH || 26, haze);
    }
  }
  for (const lm of f.landmarks || []) if (!lm.behind) landmark(g, env, lm, y, haze);
}

function flowers(g, env, f, r) {
  const P = env.P, [y0, y1] = f.y;
  const x0 = f.from == null ? 0 : f.from, x1 = f.to == null ? W : f.to;
  const n = Math.round((f.count || 200) * Math.max(0.4, env.detail));
  const colours = {
    lavender: ['lavender'], lupine: ['lupine', 'lupine', 'bloomWhite'], paintbrush: ['paintbrush'], cotton: ['cotton'],
    meadow: ['bloomWhite', 'bloomYellow', 'paintbrush', 'lupine'], wild: ['bloomYellow', 'bloomWhite'],
  }[f.kind] || ['bloomWhite'];
  const cols = colours.map((c) => css(timed(P, c, 0)));
  const stem = css(darken(timed(P, 'meadow', 0), 0.1));
  if (f.kind === 'lavender') { // planted rows that follow the slope
    const rows = f.rows || 7;
    for (let i = 0; i < rows; i++) {
      const k = i / Math.max(1, rows - 1), y = y0 + (y1 - y0) * k, sz = 2 + 5 * k;
      g.fillStyle = cols[0];
      for (let x = x0 + (i % 2) * sz; x < x1; x += sz * 1.15) {
        g.beginPath(); g.ellipse(x, y, sz * 0.55, sz * 0.42, 0, Math.PI, TAU); g.fill();
      }
      g.fillStyle = css(darken(timed(P, 'lavender', 0), 0.18)); g.fillRect(x0, y, x1 - x0, Math.max(0.6, sz * 0.12));
    }
    return;
  }
  const items = [];
  for (let i = 0; i < n; i++) items.push([x0 + r() * (x1 - x0), y0 + r() * (y1 - y0), Math.floor(r() * cols.length)]);
  items.sort((a, b) => a[1] - b[1]);
  for (const [x, y, ci] of items) {
    const k = (y - y0) / Math.max(1, y1 - y0), sz = 1.2 + 3.2 * k;
    if (f.kind === 'lupine' || f.kind === 'paintbrush') {
      g.fillStyle = stem; g.fillRect(x - 0.3, y - sz * 0.6, 0.6, sz * 0.6);
      g.fillStyle = cols[ci]; g.beginPath(); g.moveTo(x, y - sz * 2.6); g.lineTo(x + sz * 0.42, y - sz * 0.6); g.lineTo(x - sz * 0.42, y - sz * 0.6); g.closePath(); g.fill();
    } else if (f.kind === 'cotton') {
      g.fillStyle = stem; g.fillRect(x - 0.25, y - sz * 2, 0.5, sz * 2);
      g.fillStyle = cols[ci]; g.beginPath(); g.arc(x, y - sz * 2, sz * 0.55, 0, TAU); g.fill();
    } else {
      g.fillStyle = cols[ci]; g.beginPath(); g.arc(x, y, sz * 0.45, 0, TAU); g.fill();
    }
  }
}

function boulders(g, env, f, r) {
  const P = env.P, s = env.sunSide;
  const base = timed(P, f.material || 'rock', f.haze || 0);
  const lit = litOf(P, lighten(base, 0.12)), shade = darken(base, 0.2);
  for (const [x, y, rad] of f.at) {
    const n = 7, pts = [];
    for (let i = 0; i < n; i++) {
      const a = Math.PI + (i / (n - 1)) * Math.PI;
      const rr = rad * (0.75 + r() * 0.4);
      pts.push([x + Math.cos(a) * rr * 1.25, y + Math.sin(a) * rr * (0.7 + r() * 0.2)]);
    }
    g.fillStyle = css(base); g.beginPath(); g.moveTo(x - rad * 1.3, y); pts.forEach((p) => g.lineTo(p[0], p[1])); g.lineTo(x + rad * 1.3, y); g.closePath(); g.fill();
    // lit and shaded facets
    g.fillStyle = css(lit); g.beginPath(); const mid = Math.floor(n / 2);
    if (s > 0) { g.moveTo(pts[mid][0], pts[mid][1]); for (let i = mid + 1; i < n; i++) g.lineTo(pts[i][0], pts[i][1]); g.lineTo(x + rad * 0.2, y - rad * 0.2); }
    else { g.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i <= mid; i++) g.lineTo(pts[i][0], pts[i][1]); g.lineTo(x - rad * 0.2, y - rad * 0.2); }
    g.closePath(); g.fill();
    g.fillStyle = css(shade); g.beginPath(); g.moveTo(x - rad * 1.3, y); g.lineTo(x + rad * 1.3, y); g.lineTo(x + rad * 1.1, y - rad * 0.22); g.lineTo(x - rad * 1.1, y - rad * 0.22); g.closePath(); g.fill();
  }
}

function fence(g, env, f) {
  const c = css(timed(env.P, 'fence', 0));
  g.fillStyle = c; g.strokeStyle = c; g.lineWidth = f.w || 1.6;
  const h = f.h || 10, step = f.step || 26;
  for (let x = f.from; x <= f.to; x += step) g.fillRect(x - 0.9, f.y - h, 1.8, h);
  g.beginPath(); g.moveTo(f.from, f.y - h * 0.8); g.lineTo(f.to, f.y - h * 0.8); g.moveTo(f.from, f.y - h * 0.4); g.lineTo(f.to, f.y - h * 0.4); g.stroke();
}

function track(g, env, f) {
  if (f.track === false) return;
  g.strokeStyle = css(timed(env.P, 'rail', f.haze || 0)); g.lineWidth = f.trackW || 1.6; g.lineCap = 'butt';
  g.beginPath(); f.path.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.stroke();
}

function band(g, env, f) {
  const L = f.layer === 'hero' ? env.heroIdx : f.layer == null || f.layer === 'near' ? env.nearIdx : f.layer;
  const nz = noiseFn((f.seed || 4) * 23 + 5);
  const amp = f.amp == null ? 20 : f.amp;
  const yAt = (x) => f.below + (nz(x * 0.01) - 0.5) * 2 * amp;
  const col = timed(env.P, f.material || 'rock', f.haze || 0);
  g.save(); env.silhouette(g, L); g.clip();
  g.fillStyle = css(col); g.beginPath(); g.moveTo(-10, -10);
  for (let x = -10; x <= W + 10; x += 8) g.lineTo(x, yAt(x));
  g.lineTo(W + 10, -10); g.closePath(); g.fill();
  g.beginPath(); g.moveTo(-10, -10);
  for (let x = -10; x <= W + 10; x += 8) g.lineTo(x, yAt(x));
  g.lineTo(W + 10, -10); g.closePath(); g.clip();
  g.fillStyle = css(darken(col, 0.17));
  for (const poly of env.facets(L)) { g.beginPath(); poly.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.closePath(); g.fill(); }
  g.restore();
}

const STATIC = { band, canopy, scatter, trees, ground, town, city, flowers, boulders, fence, rail: track, landmark: (g, env, f) => landmark(g, env, f, f.y, f.haze || 0) };

/**
 * Paint every static feature of one phase: 'mid' (behind the lake) or 'fore'
 * (in front of it). `env` carries the palette, geometry and output lists.
 */
export function paintFeatures(g, env, features, phase) {
  features.forEach((f, i) => {
    const front = !!f.front;
    if ((phase === 'fore') !== front) return;
    const fn = STATIC[f.type];
    if (!fn) return;
    g.save();
    fn(g, env, f, rng('feature:' + env.m.id + ':' + i + ':' + (f.seed || 0)));
    g.restore();
  });
}

// ---------------------------------------------------------------------------
// moving features (drawn every frame)
// ---------------------------------------------------------------------------

function along(path, d) {
  for (let i = 1; i < path.length; i++) {
    const [ax, ay] = path[i - 1], [bx, by] = path[i];
    const len = Math.hypot(bx - ax, by - ay);
    if (d <= len || i === path.length - 1) { const t = clamp(d / len, 0, 1); return [ax + (bx - ax) * t, ay + (by - ay) * t, Math.atan2(by - ay, bx - ax)]; }
    d -= len;
  }
  return [path[0][0], path[0][1], 0];
}
function pathLength(path) { let s = 0; for (let i = 1; i < path.length; i++) s += Math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]); return s; }

function train(g, env, f, t) {
  const P = env.P, len = pathLength(f.path);
  const cars = f.cars || 3, carLen = f.carLen || 20, carH = f.carH || 6, gapL = 1.6;
  const total = cars * (carLen + gapL);
  const period = f.period || 40, duty = f.duty || 0.5;
  const ph = ((t / period) % 1 + 1) % 1;
  if (ph > duty) return;
  const dir = f.reverse ? -1 : 1;
  let head = (ph / duty) * (len + total * 2) - total;
  const loco = f.loco ? timed(P, f.loco, f.haze || 0) : null;
  const cols = (f.colors || ['trainRed']).map((c) => timed(P, c, f.haze || 0));
  const band = f.band ? timed(P, f.band, f.haze || 0) : null;
  const lit = P.night > 0.35;
  for (let i = 0; i < cars; i++) {
    const d0 = head - i * (carLen + gapL);
    const dd = dir > 0 ? d0 : len - d0;
    if (dd < -carLen || dd > len + carLen) continue;
    const [x, y, a] = along(f.path, clamp(dd, 0, len));
    g.save(); g.translate(x, y); g.rotate(a);
    const body = i === 0 && loco ? loco : cols[i % cols.length];
    g.fillStyle = css(body); g.fillRect(-carLen / 2, -carH, carLen, carH);
    g.fillStyle = css(darken(body, 0.35)); g.fillRect(-carLen / 2, -carH * 0.18, carLen, carH * 0.18);
    if (band) { g.fillStyle = css(band); g.fillRect(-carLen / 2, -carH * 0.62, carLen, carH * 0.2); }
    if (f.windows !== false && !(i > 0 && f.freight)) {
      g.fillStyle = lit ? css(env.lampColor) : css(darken(body, 0.45));
      for (let k = -carLen / 2 + 2.2; k < carLen / 2 - 2; k += 3.4) g.fillRect(k, -carH * 0.92, 2, carH * 0.26);
    }
    g.restore();
  }
}

function boats(g, env, f, t) {
  const P = env.P;
  const hull = timed(P, f.hull || 'hull', f.haze || 0), sail = timed(P, 'sail', f.haze || 0);
  const n = f.count || 2;
  for (let i = 0; i < n; i++) {
    const period = (f.period || 160) * (1 + i * 0.37);
    const ph = (((t + i * 53) / period) % 1 + 1) % 1;
    const x0 = f.from == null ? -60 : f.from, x1 = f.to == null ? W + 60 : f.to;
    const x = (i % 2 ? x1 - (x1 - x0) * ph : x0 + (x1 - x0) * ph);
    const y = (Array.isArray(f.lane) ? f.lane[i % f.lane.length] : f.lane) + Math.sin(t * 1.3 + i) * 0.5;
    const sz = (f.size || 10) * (1 - 0.15 * (i % 2));
    const kind = Array.isArray(f.kind) ? f.kind[i % f.kind.length] : f.kind;
    if (kind === 'ship') {
      g.fillStyle = css(hull); g.beginPath(); g.moveTo(x - sz * 2.4, y - sz * 0.5); g.lineTo(x + sz * 2.6, y - sz * 0.5); g.lineTo(x + sz * 2.2, y); g.lineTo(x - sz * 2.2, y); g.closePath(); g.fill();
      g.fillStyle = css(timed(P, 'wall', f.haze || 0)); g.fillRect(x + sz * 1.2, y - sz * 1.3, sz * 0.9, sz * 0.8);
      g.fillStyle = css(timed(P, 'roofRust', f.haze || 0)); g.fillRect(x - sz * 2, y - sz * 0.95, sz * 3, sz * 0.45);
    } else {
      g.fillStyle = css(hull); g.beginPath(); g.moveTo(x - sz * 0.7, y - sz * 0.22); g.lineTo(x + sz * 0.7, y - sz * 0.22); g.lineTo(x + sz * 0.5, y); g.lineTo(x - sz * 0.5, y); g.closePath(); g.fill();
      g.fillStyle = css(sail); g.beginPath(); g.moveTo(x, y - sz * 1.5); g.lineTo(x + sz * 0.55, y - sz * 0.3); g.lineTo(x, y - sz * 0.3); g.closePath(); g.fill();
      g.fillStyle = css(darken(sail, 0.12)); g.beginPath(); g.moveTo(x - 0.4, y - sz * 1.25); g.lineTo(x - sz * 0.42, y - sz * 0.3); g.lineTo(x - 0.4, y - sz * 0.3); g.closePath(); g.fill();
    }
  }
}

const FLAG_COLORS = ['flagBlue', 'flagWhite', 'flagRed', 'flagGreen', 'flagYellow'];
function flags(g, env, f, t) {
  const P = env.P, haze = f.haze || 0;
  const cols = FLAG_COLORS.map((c) => css(timed(P, c, haze)));
  const string = css(darken(timed(P, 'wall3', haze), 0.3));
  if (f.pole) { const [px, py, ph] = f.pole; g.fillStyle = css(timed(P, 'trunk', haze)); g.fillRect(px - 1, py - ph, 2, ph); }
  for (const line of f.lines) {
    const [ax, ay] = line.from, [bx, by] = line.to, n = line.n || 14, sag = line.sag == null ? 18 : line.sag;
    const at = (u) => [ax + (bx - ax) * u, ay + (by - ay) * u + sag * 4 * u * (1 - u)];
    g.strokeStyle = string; g.lineWidth = 0.8; g.beginPath();
    for (let i = 0; i <= 20; i++) { const [x, y] = at(i / 20); if (i) g.lineTo(x, y); else g.moveTo(x, y); }
    g.stroke();
    const fw = line.size || 9;
    for (let i = 0; i < n; i++) {
      const u = (i + 0.5) / n, [x, y] = at(u);
      const flap = REDUCED_T(t) ? 0 : Math.sin(t * 5 + i * 0.9) * fw * 0.22;
      g.fillStyle = cols[i % cols.length];
      g.beginPath(); g.moveTo(x - fw * 0.42, y); g.lineTo(x + fw * 0.42, y); g.lineTo(x + fw * 0.42 + flap, y + fw * 1.05); g.lineTo(x - fw * 0.42 + flap, y + fw * 1.05); g.closePath(); g.fill();
    }
  }
}
const REDUCED_T = (t) => t === 0;

function headlamps(g, env, f, t) {
  const P = env.P;
  if (P.night < 0.4) return;
  const pts = env.m.trail.points;
  g.fillStyle = css(env.lampColor, 0.95);
  const s = Math.max(1.4, 2.2 * env.px);
  for (let i = 1; i < pts.length; i += f.every || 3) {
    const p = pts[i];
    if (!p[3]) continue;
    const on = Math.sin(t * 0.7 + i * 1.7) > -0.6;
    if (on) g.fillRect(p[0] - s / 2, p[1] - s / 2, s, s);
  }
}

function grass(g, env, f, t) {
  const P = env.P, r = rng('grass:' + env.m.id);
  g.strokeStyle = css(darken(timed(P, f.material || 'meadow', 0), 0.28)); g.lineWidth = f.w || 1.4; g.lineCap = 'butt';
  const n = f.count || 40;
  for (let i = 0; i < n; i++) {
    const x = (f.from == null ? 0 : f.from) + r() * ((f.to == null ? W : f.to) - (f.from == null ? 0 : f.from));
    const y = H + 2, hh = (f.h || 26) * (0.5 + r() * 0.8);
    const sw = Math.sin(t * 1.3 + i) * hh * 0.16;
    g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + sw * 0.3, y - hh * 0.6, x + sw, y - hh); g.stroke();
  }
}

function kites(g, env, f, t) {
  const P = env.P;
  if (P.night > 0.5) return;
  const cols = ['flagRed', 'flagYellow', 'flagBlue', 'trainCream'].map((c) => css(timed(P, c, f.haze || 0)));
  const line = css(darken(P.water, 0.3), 0.8);
  const rider = css(timed(P, 'hull', f.haze || 0));
  const n = f.count || 3;
  for (let i = 0; i < n; i++) {
    const period = (f.period || 90) * (1 + i * 0.29);
    const ph = (((t + i * 31) / period) % 1 + 1) % 1;
    const [x0, x1] = f.x || [200, 1400];
    const dir = i % 2 ? -1 : 1;
    const rx = dir > 0 ? x0 + (x1 - x0) * ph : x1 - (x1 - x0) * ph;
    const ry = (Array.isArray(f.lane) ? f.lane[i % f.lane.length] : f.lane);
    const kx = rx + dir * (f.reach || 46) + Math.sin(t * 0.9 + i * 2) * 14;
    const ky = ry - (f.height || 120) - Math.cos(t * 0.7 + i) * 10;
    const sz = f.size || 16;
    g.strokeStyle = line; g.lineWidth = 0.6;
    g.beginPath(); g.moveTo(rx, ry - 3); g.lineTo(kx - sz * 0.6, ky + 2); g.moveTo(rx, ry - 3); g.lineTo(kx + sz * 0.6, ky + 2); g.stroke();
    g.strokeStyle = cols[i % cols.length]; g.lineWidth = sz * 0.28; g.lineCap = 'butt';
    g.beginPath(); g.arc(kx, ky + sz * 0.55, sz * 0.75, Math.PI * 1.15, Math.PI * 1.85); g.stroke();
    g.fillStyle = rider; g.fillRect(rx - 1, ry - 4.5, 2, 4.5);
    g.fillStyle = css(lighten(P.water, 0.35)); g.fillRect(rx - 5 * dir - 3, ry - 0.6, 7, 1.2);
  }
}

const DYNAMIC = { rail: train, boats, flags, headlamps, grass, kites };

/** Moving features of one layer: 'mid' (behind the lake and trail) or 'fore'. */
export function paintMoving(g, env, features, phase, t) {
  for (const f of features) {
    const fn = DYNAMIC[f.type];
    if (!fn) continue;
    const front = !!f.front || f.type === 'flags' || f.type === 'grass';
    if (f.type === 'kites' && phase !== 'water') continue;
    if ((phase === 'fore') !== front) continue;
    if (f.type === 'boats' && phase !== 'water') continue;
    g.save(); fn(g, env, f, t); g.restore();
  }
}

export function paintBoats(g, env, features, t) {
  for (const f of features) {
    if (f.type === 'boats') { g.save(); boats(g, env, f, t); g.restore(); }
    if (f.type === 'kites') { g.save(); kites(g, env, f, t); g.restore(); }
  }
}

export function hasMoving(features) {
  return features.some((f) => DYNAMIC[f.type] || f.type === 'boats');
}

// ---------------------------------------------------------------------------
// custom mountains: a landscape from the biome
// ---------------------------------------------------------------------------

const BIOME_NEAR = {
  conifer: 'forest', alpine: 'alpine', glacier: 'moraine', granite: 'granite', savanna: 'savanna', fynbos: 'scrub', desert: 'desert',
  rainforest: 'rainforest', volcanic: 'ash', polar: 'snowfield', temperate: 'leaf', highland: 'moor',
};

/** Landscape for a mountain with no hand-made entry (custom peaks). */
export function defaultLandscape(m) {
  const biome = m.biome || 'alpine';
  const water = m.water ? m.water.y : null;
  const near = m.layers[m.layers.length - 1].ridge;
  const nearMin = Math.min.apply(null, near);
  const snowline = m.snow ? (biome === 'glacier' ? 0.62 : biome === 'alpine' ? 0.42 : 0.3) : 0;
  const f = [];
  const params = m.params || {};
  const groundY = water != null ? 868 : 846;
  const add = (o) => f.push(o);
  switch (biome) {
    case 'conifer':
      add({ type: 'canopy', layer: 'near', kind: ['spruce', 'fir'], size: [12, 24], rows: 3 });
      if (water == null) add({ type: 'scatter', kind: 'spruce', y: [nearMin + 60, 800], count: 14, size: [16, 34] });
      break;
    case 'granite':
      add({ type: 'canopy', layer: 'near', kind: ['pine', 'fir'], size: [12, 22], rows: 2 });
      break;
    case 'savanna':
      add({ type: 'canopy', layer: 'near', kind: 'round', size: [8, 14], rows: 2, under: 'rainforest' });
      add({ type: 'scatter', kind: 'acacia', y: [nearMin + 50, 820], count: 12, size: [16, 40] });
      break;
    case 'fynbos':
      add({ type: 'scatter', kind: ['shrub', 'restio'], y: [nearMin + 30, 840], count: 40, size: [5, 14] });
      break;
    case 'alpine':
      add({ type: 'scatter', kind: 'fir', y: [nearMin + 40, nearMin + 120], count: 10, size: [10, 18] });
      break;
    case 'desert':
      add({ type: 'scatter', kind: 'shrub', y: [nearMin + 40, 840], count: 16, size: [4, 9] });
      break;
    case 'rainforest':
      add({ type: 'canopy', layer: 'near', kind: 'round', size: [10, 18], rows: 3, under: 'rainforest' });
      add({ type: 'scatter', kind: ['palm', 'banana'], y: [nearMin + 60, 820], count: 8, size: [24, 44] });
      break;
    case 'temperate':
      add({ type: 'canopy', layer: 'near', kind: ['round', 'aspen'], size: [10, 18], rows: 2 });
      break;
    case 'highland':
      add({ type: 'scatter', kind: 'shrub', y: [nearMin + 40, 840], count: 10, size: [4, 8] });
      break;
    case 'volcanic':
      add({ type: 'scatter', kind: 'shrub', y: [nearMin + 60, 840], count: 6, size: [4, 8] });
      break;
    default:
  }
  if (params.village) {
    const style = { savanna: 'tin', glacier: 'lodge', desert: 'tin', fynbos: 'cape', rainforest: 'tin', polar: 'lodge', highland: 'lodge' }[biome] || 'alpine';
    const y = water != null ? water - 2 : Math.max(nearMin + 50, 700);
    add({ type: 'town', style, from: 180, to: 1420, rows: [{ y, h: [6, 10], density: 0.75 }], haze: 0.05 });
  }
  const ground = {
    conifer: 'meadow', alpine: 'alpine', glacier: 'moraine', granite: 'granite', savanna: 'dry', fynbos: 'scrub', desert: 'desert',
    rainforest: 'leafDark', volcanic: 'cinder', polar: 'snowfield', temperate: 'meadow', highland: 'moor',
  }[biome] || 'meadow';
  add({ type: 'ground', front: true, y: groundY, amp: 10, edges: 30, material: ground });
  if (biome === 'alpine' || biome === 'glacier' || biome === 'granite' || biome === 'highland' || biome === 'volcanic' || biome === 'polar') {
    add({ type: 'boulders', front: true, material: biome === 'granite' ? 'granite' : 'rock', at: [[150, groundY + 30, 16], [1460, groundY + 24, 22], [1330, groundY + 36, 10]] });
  }
  if (biome === 'conifer') add({ type: 'trees', front: true, kind: 'spruce', at: [[60, H + 6, 150], [140, H + 8, 110], [1530, H + 6, 140]] });
  if (biome === 'savanna') add({ type: 'trees', front: true, kind: 'acacia', at: [[1440, groundY + 12, 120]] });
  if (biome === 'conifer' || biome === 'alpine') add({ type: 'flowers', front: true, kind: 'meadow', y: [groundY + 10, H], count: 120 });
  if (biome === 'savanna' || biome === 'conifer' || biome === 'alpine') add({ type: 'grass', front: true, material: ground, count: 30 });
  return { near: BIOME_NEAR[biome] || 'forest', snowline, features: f };
}
