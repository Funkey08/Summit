// Colour Block palettes. Four poster keyframes (night, dawn, day, dusk) are
// blended by the sun's elevation at the in-game hour, so every shape stays one
// flat colour while the whole scene moves through the hours of the climb.
// Landscape materials (forest, granite, roofs...) are tinted towards the
// time's ground colour, which keeps towns, trees and peaks in one palette.
import { dayOfYear, solarPosition } from './sky.js';

export const W = 1600;
export const H = 900;

export function hex(c) {
  const n = parseInt(c.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}
export function mix(a, b, t) {
  return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
}
export function css(c, a) {
  return a == null ? 'rgb(' + (c[0] | 0) + ',' + (c[1] | 0) + ',' + (c[2] | 0) + ')' : 'rgba(' + (c[0] | 0) + ',' + (c[1] | 0) + ',' + (c[2] | 0) + ',' + a + ')';
}
export const darken = (c, f) => mix(c, [0, 0, 0], f);
export const lighten = (c, f) => mix(c, [255, 255, 255], f);
export const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const smooth = (t) => t * t * (3 - 2 * t);

// OKLab blending keeps mixes between warm and cool keyframes clean (plain RGB
// mixing of peach and sky blue turns muddy grey).
const toLin = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
const toSrgb = (v) => 255 * (v <= 0.0031308 ? 12.92 * v : 1.055 * Math.pow(Math.max(0, v), 1 / 2.4) - 0.055);
function toLab(c) {
  const r = toLin(c[0]); const g = toLin(c[1]); const b = toLin(c[2]);
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s];
}
function fromLab(L) {
  const l = Math.pow(L[0] + 0.3963377774 * L[1] + 0.2158037573 * L[2], 3);
  const m = Math.pow(L[0] - 0.1055613458 * L[1] - 0.0638541728 * L[2], 3);
  const s = Math.pow(L[0] - 0.0894841775 * L[1] - 1.291485548 * L[2], 3);
  return [toSrgb(4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s), toSrgb(-1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s), toSrgb(-0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s)].map((v) => clamp(v, 0, 255));
}
export function mixLab(a, b, t) {
  if (t <= 0) return a.slice();
  if (t >= 1) return b.slice();
  const A = toLab(a); const B = toLab(b);
  return fromLab([A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t, A[2] + (B[2] - A[2]) * t]);
}

// Poster keyframes (from the chosen Colour Block concept, design/concepts).
const KEYS = {
  blue: {
    sky: '#34437a', sky2: '#4f5a8e', sun: '#f3ecd2', far: '#56608f', mid: '#47517f', hero: '#384270', heroShade: '#2c3560',
    snow: '#bcc3e2', snowShade: '#868fbc', near: '#1d2645', water: '#3d4979', cloud: '#636e9f', cloudShade: '#545f8f',
    bird: '#151a33', label: '#e6e7f5', light: '#cbc6ee', glow: '#9a8fbc',
    tintAmt: 0.66, litAmt: 0.08, stars: 0.5,
  },
  goldenAM: {
    sky: '#a7cde2', sky2: '#e3dfd8', sun: '#fff5e2', far: '#bbb9c8', mid: '#9196ae', hero: '#5c6886', heroShade: '#474f70',
    snow: '#fff7ef', snowShade: '#d5d1e5', near: '#355747', water: '#7298b1', cloud: '#fff7f1', cloudShade: '#ecdcd8',
    bird: '#2c3442', label: '#fffaf2', light: '#ffe5cb', glow: '#f9dcc2',
    tintAmt: 0.2, litAmt: 0.24, stars: 0,
  },
  goldenPM: {
    sky: '#a1cbe0', sky2: '#e0dccb', sun: '#fff0c8', far: '#bcb7b8', mid: '#9196a3', hero: '#5d6a80', heroShade: '#48536a',
    snow: '#fff4e2', snowShade: '#d9cfdc', near: '#3a5a49', water: '#6f97aa', cloud: '#fff6e6', cloudShade: '#f0dac2',
    bird: '#2c3442', label: '#fff8ea', light: '#ffe0ac', glow: '#f7d3a0',
    tintAmt: 0.22, litAmt: 0.27, stars: 0,
  },
  night: {
    sky: '#1e2849', sky2: '#283661', sun: '#f3ecd2', far: '#303f68', mid: '#27345c', hero: '#202b4e', heroShade: '#19223f',
    snow: '#cad3ea', snowShade: '#8e9ac0', near: '#121a33', water: '#233159', cloud: '#3c4b79', cloudShade: '#313f69',
    bird: '#0c1226', label: '#cad3ea', light: '#c4d2ff', glow: '#3c4c80',
    tintAmt: 0.8, litAmt: 0.05, stars: 1,
  },
  dawn: {
    sky: '#f6cdb0', sky2: '#f2b596', sun: '#fff3dc', far: '#cfa1aa', mid: '#a6849c', hero: '#6f5c80', heroShade: '#564872',
    snow: '#fbeae1', snowShade: '#d5c0da', near: '#3e4a5e', water: '#8a8fb0', cloud: '#fde6d8', cloudShade: '#efc5bf',
    bird: '#3e3550', label: '#fff3dc', light: '#ffd4b2', glow: '#fff3dc',
    tintAmt: 0.42, litAmt: 0.2, stars: 0.12,
  },
  day: {
    sky: '#b4dbe6', sky2: '#d4ebee', sun: '#fff7da', far: '#a4c6cc', mid: '#77a0aa', hero: '#53727f', heroShade: '#405d6a',
    snow: '#ffffff', snowShade: '#d4e4ea', near: '#2f5b4d', water: '#5f99aa', cloud: '#ffffff', cloudShade: '#e2edf1',
    bird: '#2a3b44', label: '#ffffff', light: '#fff5e2', glow: '#fff7da',
    tintAmt: 0.1, litAmt: 0.22, stars: 0,
  },
  dusk: {
    sky: '#f5a96e', sky2: '#ea8670', sun: '#ffe3ab', far: '#d48672', mid: '#a6677b', hero: '#714d70', heroShade: '#593d5f',
    snow: '#ffdac4', snowShade: '#d2a4b6', near: '#3b304b', water: '#9c6b7a', cloud: '#ffcfaa', cloudShade: '#eaa492',
    bird: '#3b2a42', label: '#ffe3ab', light: '#ffc28c', glow: '#ffe3ab',
    tintAmt: 0.48, litAmt: 0.18, stars: 0.18,
  },
};
const RGB = {};
for (const k in KEYS) {
  RGB[k] = {};
  for (const f in KEYS[k]) RGB[k][f] = typeof KEYS[k][f] === 'string' ? hex(KEYS[k][f]) : KEYS[k][f];
}

function blend(a, b, t) {
  const o = {};
  for (const f in a) o[f] = Array.isArray(a[f]) ? mixLab(a[f], b[f], t) : a[f] + (b[f] - a[f]) * t;
  return o;
}

// Warm and cool keyframes do not mix well: any blend of peach and sky blue is
// beige. Between them each ink switches on its own, sky first and ground last,
// so the light sweeps down the scene and every shape stays a pure poster colour.
const SWEEP = ['sky', 'sun', 'glow', 'cloud', 'cloudShade', 'sky2', 'far', 'mid', 'snow', 'snowShade', 'hero', 'heroShade', 'label', 'bird', 'light', 'water', 'near'];
const SMOOTH_PAIRS = new Set(['night:blue', 'blue:night', 'goldenAM:day', 'day:goldenAM', 'goldenPM:day', 'day:goldenPM']);
function sweep(a, b, t) {
  const o = {};
  for (const f in a) {
    if (!Array.isArray(a[f])) { o[f] = a[f] + (b[f] - a[f]) * t; continue; }
    const i = SWEEP.indexOf(f);
    const at = i < 0 ? 0.5 : (i + 0.5) / SWEEP.length;
    o[f] = (t >= at ? b[f] : a[f]).slice();
  }
  return o;
}

// Sun-elevation stops. Between stops the colours hold still; inside the short
// windows they cross-fade, so most of the climb is drawn in pure poster inks.
function stops(evening) {
  return evening
    ? [[-99, 'night'], [-11, 'night'], [-9, 'blue'], [-5, 'blue'], [-3, 'dusk'], [2, 'dusk'], [5, 'goldenPM'], [12, 'goldenPM'], [17, 'day'], [99, 'day']]
    : [[-99, 'night'], [-11, 'night'], [-9, 'blue'], [-5, 'blue'], [-3, 'dawn'], [2, 'dawn'], [5, 'goldenAM'], [12, 'goldenAM'], [17, 'day'], [99, 'day']];
}

// Day colours of landscape materials. Kept warm and slightly muted, like
// screen-printed poster inks.
export const MATERIALS = {
  forest: '#2f5b4d', fir: '#2a4e44', spruce: '#2d5147', pine: '#3b5d45', cedar: '#33553f',
  leaf: '#4f7a46', leafDark: '#3f6a3d', rainforest: '#355f3e', aspen: '#9cb862', palm: '#4f7140', banana: '#7aa14a',
  flame: '#d9573b', jacaranda: '#9d7fcb', blossom: '#e9a6a6', acacia: '#6c7f45', shrub: '#6f7d55', restio: '#a2955c',
  trunk: '#5a4636', trunkPale: '#d9d2c2',
  meadow: '#7f9a5a', grass: '#8fa565', alpine: '#7e8a6a', dry: '#b9a064', savanna: '#a99a5c', farm: '#9aa05a',
  scrub: '#6f7d55', rock: '#8f887e', granite: '#b3ab9d', moraine: '#8a8279', sand: '#e6d3a8', wetsand: '#cdb88f',
  soil: '#9b7b5a', desert: '#c9a27a', snowfield: '#f3f6f7',
  ash: '#6f6862', cinder: '#5a4a44', moor: '#8b8a5c', heather: '#8d6f8a', tussock: '#b4a46a', ice: '#dfe9ee',
  wall: '#efe6d6', wall2: '#dccbb0', wall3: '#c9b79a', concrete: '#cfccc3', glass: '#8fb0c0', tower: '#b9c0c4',
  roofDark: '#3f4654', roofRust: '#a65a3e', roofTeal: '#4d8580', roofTin: '#aeb3b5', roofRed: '#b5473a', roofBlue: '#3d6d9b',
  roofBrown: '#6e4f3c', roofGreen: '#5e7d5a',
  lavender: '#8e7cc3', lupine: '#7b6fc6', paintbrush: '#d4553e', cotton: '#f6f3ea', bloomWhite: '#f4efe4', bloomYellow: '#e8c04a',
  kochia: '#6f9a4a',
  rail: '#4b4440', trainRed: '#c0392b', trainCream: '#efe3c8', trainBlue: '#2f4f7a', freight: '#7a4b3a',
  flagBlue: '#2f6fb3', flagWhite: '#f3f1ea', flagRed: '#c8443a', flagGreen: '#3d8b5c', flagYellow: '#e7b73b',
  hull: '#2d3b4f', hullRed: '#b0413e', sail: '#f7f3ea', stadium: '#f1efe9', crane: '#d0533c', cairn: '#8a8279',
  fence: '#7a5c44', window: '#ffd98a', lamp: '#ffe6a8',
};
const MAT = {};
for (const k in MATERIALS) MAT[k] = hex(MATERIALS[k]);

/**
 * Palette for in-game `hour` on mountain `m`. Returns flat colours (rgb
 * arrays), the sun's position, and weights the renderer and HUD use.
 */
export function paletteAt(m, hour) {
  const doy = dayOfYear(m.trail && m.trail.date);
  const solar = ((hour % 24) + 24) % 24;
  const sun = solarPosition(m.lat == null ? 40 : m.lat, doy, solar);
  const e = sun.elevation;
  const st = stops(solar >= 12);
  let p = null;
  for (let i = 1; i < st.length; i++) {
    if (e <= st[i][0]) {
      const [e0, k0] = st[i - 1];
      const [e1, k1] = st[i];
      const t = k0 === k1 ? 0 : smooth((e - e0) / (e1 - e0));
      p = SMOOTH_PAIRS.has(k0 + ':' + k1) || k0 === k1 ? blend(RGB[k0], RGB[k1], t) : sweep(RGB[k0], RGB[k1], t);
      break;
    }
  }
  if (!p) p = blend(RGB.day, RGB.day, 0);
  p.sky3 = mixLab(p.sky2, p.glow, 0.34);
  p.tint = p.near;
  p.sunPos = sun;
  p.solar = solar;
  p.night = clamp((-e - 3) / 9, 0, 1);
  p.level = clamp((e + 8) / 16, 0, 1);
  p.evening = solar >= 12;
  return p;
}

/** A landscape material at this time of day, optionally hazed by distance. */
export function timed(P, name, haze) {
  const base = Array.isArray(name) ? name : (MAT[name] || MAT.rock);
  let c = mix(base, P.tint, P.tintAmt);
  if (haze) c = mix(c, P.far, haze * (1 - 0.5 * P.night));
  return c;
}

/** The sunlit tone of a colour. */
export function litOf(P, c) {
  return mix(c, P.light, P.litAmt);
}
