/**
 * Summit: passport-style rubber stamps for the summit logbook.
 *
 * Pure string builders (no DOM access), so the same stamp can be inlined in
 * the logbook, exported to a share card, or tested in Node.
 *
 *   stampSVG(entry, { size }) -> '<svg ...>' for one inked stamp
 *   stampStyle(entry)         -> { shape, ink, inkName, rotation, opacity }
 *
 * Shape and ink follow the mountain (Fuji is always a red double ring), while
 * rotation, ink pressure and texture follow the individual climb, so two
 * stamps of the same peak never look identical. Every call gets fresh
 * filter/path ids, so any number of stamps can share a page.
 */

/** Stamp inks. */
export const STAMP_INKS = Object.freeze({
  blue: '#2c4a7a',
  red: '#a8322d',
  green: '#2f6b4f',
  violet: '#5b3f8c',
  brown: '#7a4b2a',
});

const INK_NAMES = Object.keys(STAMP_INKS);
const SHAPES = ['circle', 'rect', 'hex', 'badge'];

/** Hand-picked looks for the real peaks so the starter set never repeats a pairing. */
const KNOWN_PEAKS = [
  [/fuji/, 'circle', 'red'],
  [/everest|sagarmatha|chomolungma/, 'circle', 'blue'],
  [/matterhorn|cervin/, 'badge', 'red'],
  [/half.?dome/, 'badge', 'green'],
  [/rainier|tahoma/, 'hex', 'blue'],
  [/kilimanjaro|kibo|uhuru/, 'hex', 'brown'],
  [/table/, 'rect', 'green'],
  [/robson/, 'rect', 'violet'],
];

const LABEL_FONT = "'Avenir Next Condensed', 'DIN Condensed', 'Helvetica Neue', sans-serif";
const HAND_FONT = "'Bradley Hand', 'Noteworthy', 'Marker Felt', cursive";
const MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
const MONTHS_LONG = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
  'September', 'October', 'November', 'December'];

let idCounter = 0;

/** FNV-1a 32-bit hash. */
function hash(str) {
  let h = 0x811c9dc5;
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 0x01000193);
  }
  return h >>> 0;
}

/** Small seeded PRNG (mulberry32) returning floats in [0, 1). */
function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function esc(s) {
  return String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

const r1 = (n) => Math.round(n * 10) / 10;
const fmtNum = (n) => Math.round(n).toLocaleString('en-US');

/**
 * Deterministic look of a stamp.
 * @param {object} entry logbook entry
 * @returns {{shape: string, ink: string, inkName: string, rotation: number, opacity: number, seed: number}}
 */
export function stampStyle(entry) {
  const mid = String(entry.mountainId || entry.name || 'peak').toLowerCase();
  const mHash = hash(mid);
  const climbKey = String(entry.id ?? `${mid}:${entry.endedAt ?? ''}`);
  const rand = rng(hash(climbKey) ^ 0x5bd1e995);

  let shape;
  let inkName;
  if (entry.custom) {
    shape = 'custom';
    inkName = INK_NAMES[mHash % INK_NAMES.length];
  } else {
    const known = KNOWN_PEAKS.find(([re]) => re.test(mid));
    shape = known ? known[1] : SHAPES[mHash % SHAPES.length];
    inkName = known ? known[2] : INK_NAMES[(mHash >>> 8) % INK_NAMES.length];
  }
  // Rotation in -14..14 deg, nudged away from a too-perfect 0.
  let rotation = rand() * 28 - 14;
  if (Math.abs(rotation) < 2.5) rotation += rotation < 0 ? -3 : 3;
  const opacity = 0.8 + rand() * 0.15;
  return {
    shape,
    inkName,
    ink: STAMP_INKS[inkName],
    rotation: r1(rotation),
    opacity: Math.round(opacity * 100) / 100,
    seed: hash(climbKey),
  };
}

/** Date band text, e.g. "28 NOV 2026". */
function stampDate(ms) {
  const d = new Date(ms ?? Date.now());
  return `${String(d.getDate()).padStart(2, '0')} ${MONTHS[d.getMonth()]} ${d.getFullYear()}`;
}

/**
 * Font size that fits `text` into `len` user units, with a textLength fallback
 * for very long custom names.
 */
function fit(text, len, max, min, advance = 0.66) {
  const n = Math.max(1, [...text].length);
  const size = Math.min(max, len / (n * advance));
  if (size >= min) return { size: r1(size), squeeze: '' };
  return { size: min, squeeze: ` textLength="${r1(len)}" lengthAdjust="spacingAndGlyphs"` };
}

const arcTop = (r, cx = 100, cy = 100) => `M ${r1(cx - r)} ${cy} A ${r} ${r} 0 0 1 ${r1(cx + r)} ${cy}`;
const arcBottom = (r, cx = 100, cy = 100) => `M ${r1(cx - r)} ${cy} A ${r} ${r} 0 0 0 ${r1(cx + r)} ${cy}`;

/** Text set along a path, centred on it. */
function pathText(pathId, text, { size, squeeze = '', spacing = 0.12, weight = 700, family = LABEL_FONT }) {
  return `<text font-family="${family}" font-weight="${weight}" font-size="${size}" letter-spacing="${r1(size * spacing)}" text-anchor="middle" fill="currentColor" stroke="none"${squeeze}>` +
    `<textPath href="#${pathId}" xlink:href="#${pathId}" startOffset="50%">${esc(text)}</textPath></text>`;
}

function plainText(x, y, text, { size, spacing = 0.08, weight = 700, family = LABEL_FONT, extra = '' }) {
  return `<text x="${x}" y="${y}" font-family="${family}" font-weight="${weight}" font-size="${size}" letter-spacing="${r1(size * spacing)}" text-anchor="middle" fill="currentColor" stroke="none"${extra}>${text}</text>`;
}

/** Elevation numerals with a small "M". */
function elevationText(x, y, elev, size) {
  return `<text x="${x}" y="${y}" font-family="${LABEL_FONT}" font-weight="700" font-size="${size}" letter-spacing="${r1(size * 0.02)}" text-anchor="middle" fill="currentColor" stroke="none" style="font-variant-numeric: tabular-nums">` +
    `${esc(fmtNum(elev))}<tspan font-size="${r1(size * 0.46)}" dx="${r1(size * 0.08)}" letter-spacing="${r1(size * 0.04)}">M</tspan></text>`;
}

/**
 * Small two-peak mountain with a snow line and a summit flag.
 * (cx, baseY) is the centre of its base; w its width.
 */
function mountainGlyph(cx, baseY, w, sw = 2.2) {
  const h = w * 0.58;
  const x = (v) => r1(cx + v * w);
  const y = (v) => r1(baseY - v * h);
  return `<g stroke-width="${sw}">` +
    `<path d="M ${x(-0.5)} ${y(0)} L ${x(-0.2)} ${y(0.62)} L ${x(-0.07)} ${y(0.44)} L ${x(0.1)} ${y(1)} L ${x(0.5)} ${y(0)} Z"/>` +
    `<path d="M ${x(0.02)} ${y(0.75)} L ${x(0.06)} ${y(0.67)} L ${x(0.1)} ${y(0.77)} L ${x(0.15)} ${y(0.68)} L ${x(0.2)} ${y(0.75)}" stroke-width="${r1(sw * 0.7)}"/>` +
    `<path d="M ${x(0.1)} ${y(1)} L ${x(0.1)} ${y(1.36)}" stroke-width="${r1(sw * 0.6)}"/>` +
    `<path d="M ${x(0.1)} ${y(1.36)} L ${x(0.25)} ${y(1.27)} L ${x(0.1)} ${y(1.18)} Z" fill="currentColor" stroke-width="${r1(sw * 0.4)}"/>` +
    `</g>`;
}

/** A small filled five-point star. */
function star(cx, cy, r) {
  const pts = [];
  for (let i = 0; i < 10; i++) {
    const a = -Math.PI / 2 + (i * Math.PI) / 5;
    const rr = i % 2 ? r * 0.45 : r;
    pts.push(`${r1(cx + rr * Math.cos(a))},${r1(cy + rr * Math.sin(a))}`);
  }
  return `<polygon points="${pts.join(' ')}" fill="currentColor" stroke="none"/>`;
}

/** A wobbly hand-drawn loop, optionally overshooting its start like a pen stroke. */
function wobblyRing(r, amp, rand, { overshoot = 0, start = 0 } = {}) {
  const steps = 36;
  const total = Math.PI * 2 + overshoot;
  const phase = rand() * Math.PI * 2;
  const pts = [];
  for (let i = 0; i <= steps; i++) {
    const t = i / steps;
    const a = start + t * total;
    const wob = Math.sin(a * 3 + phase) * amp * 0.6 + (rand() - 0.5) * amp;
    const rr = r + wob + (overshoot ? t * 2.5 : 0);
    pts.push([100 + rr * Math.cos(a), 100 + rr * Math.sin(a)]);
  }
  if (!overshoot) pts[pts.length - 1] = pts[0];
  let d = `M ${r1(pts[0][0])} ${r1(pts[0][1])}`;
  for (let i = 1; i < pts.length - 1; i++) {
    const mx = (pts[i][0] + pts[i + 1][0]) / 2;
    const my = (pts[i][1] + pts[i + 1][1]) / 2;
    d += ` Q ${r1(pts[i][0])} ${r1(pts[i][1])} ${r1(mx)} ${r1(my)}`;
  }
  const last = pts[pts.length - 1];
  d += ` L ${r1(last[0])} ${r1(last[1])}`;
  return d;
}

/**
 * Rubber-stamp ink: displaced edges, uneven pressure, ink gaps and speckle.
 * Region is the full (rotated) stamp box in user space.
 */
function inkFilter(id, seed) {
  const s = (k) => ((seed >>> (k * 4)) % 97) + 1;
  return `<filter id="${id}" filterUnits="userSpaceOnUse" x="-20" y="-20" width="240" height="240" color-interpolation-filters="sRGB">` +
    // Soft edge wobble and fine rubber grain.
    `<feTurbulence type="fractalNoise" baseFrequency="0.06" numOctaves="2" seed="${s(0)}" result="warp"/>` +
    `<feDisplacementMap in="SourceGraphic" in2="warp" scale="2.6" xChannelSelector="R" yChannelSelector="G" result="wob"/>` +
    `<feTurbulence type="fractalNoise" baseFrequency="0.7" numOctaves="2" seed="${s(1)}" result="grain"/>` +
    `<feDisplacementMap in="wob" in2="grain" scale="1.1" xChannelSelector="R" yChannelSelector="G" result="rough"/>` +
    `<feGaussianBlur in="rough" stdDeviation="0.25" result="bleed"/>` +
    // Uneven pressure: big soft patches where the ink thins or misses.
    `<feTurbulence type="fractalNoise" baseFrequency="0.032" numOctaves="3" seed="${s(2)}" result="press"/>` +
    `<feColorMatrix in="press" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  -2.7 0 0 0 2.3" result="pressMask"/>` +
    `<feComposite in="bleed" in2="pressMask" operator="in" result="pressed"/>` +
    // Fine speckle where the paper tooth did not take ink.
    `<feTurbulence type="fractalNoise" baseFrequency="0.95" numOctaves="1" seed="${s(3)}" result="speck"/>` +
    `<feColorMatrix in="speck" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  -14 0 0 0 10.1" result="speckMask"/>` +
    `<feComposite in="pressed" in2="speckMask" operator="in"/>` +
    `</filter>`;
}

/* ---------- shapes (all drawn in a 200 x 200 box centred on 100,100) ---------- */

function circleStamp(d) {
  const name = fit(d.name, 70 * 2.55, 17, 10);
  const country = fit(d.country, 78 * 1.9, 12.5, 8.5, 0.68);
  return {
    defs: `<path id="${d.uid}-t" d="${arcTop(70)}"/><path id="${d.uid}-b" d="${arcBottom(78.5)}"/>`,
    body:
      `<circle cx="100" cy="100" r="94" stroke-width="5"/>` +
      `<circle cx="100" cy="100" r="86.5" stroke-width="1.6"/>` +
      `<circle cx="100" cy="100" r="58" stroke-width="1.6"/>` +
      pathText(`${d.uid}-t`, d.name, name) +
      pathText(`${d.uid}-b`, d.country, { ...country, spacing: 0.2, weight: 600 }) +
      star(28, 100, 4.2) + star(172, 100, 4.2) +
      mountainGlyph(100, 82, 34) +
      elevationText(100, 114, d.elev, 27) +
      `<line x1="44" y1="121" x2="156" y2="121" stroke-width="1.5"/>` +
      `<line x1="44" y1="138" x2="156" y2="138" stroke-width="1.5"/>` +
      plainText(100, 133.6, d.date, { size: 11.5, spacing: 0.14 }) +
      (d.local ? plainText(100, 153.5, esc(d.local), { size: 10.5, spacing: 0.1, weight: 600, family: 'system-ui, sans-serif' }) : ''),
  };
}

function rectStamp(d) {
  const name = fit(d.name, 150, 17, 10);
  const country = fit(d.country, 150, 10.5, 8, 0.7);
  return {
    defs: `<path id="${d.uid}-t" d="M 26 84 Q 100 40 174 84"/>`,
    body:
      `<rect x="6" y="24" width="188" height="152" rx="17" stroke-width="5"/>` +
      `<rect x="14" y="32" width="172" height="136" rx="10" stroke-width="1.5"/>` +
      pathText(`${d.uid}-t`, d.name, name) +
      mountainGlyph(100, 95, 30, 2) +
      elevationText(100, 124, d.elev, 29) +
      `<line x1="14" y1="131" x2="186" y2="131" stroke-width="1.5"/>` +
      `<line x1="14" y1="148" x2="186" y2="148" stroke-width="1.5"/>` +
      plainText(100, 143.8, d.date, { size: 11.5, spacing: 0.16 }) +
      star(30, 139.5, 3.6) + star(170, 139.5, 3.6) +
      plainText(100, 161.5, esc(d.country), { size: country.size, spacing: 0.22, weight: 600 }),
  };
}

function hexStamp(d) {
  const hex = (R) => {
    const pts = [];
    for (let k = 0; k < 6; k++) {
      const a = (-90 + 60 * k) * (Math.PI / 180);
      pts.push(`${r1(100 + R * Math.cos(a))},${r1(100 + R * Math.sin(a))}`);
    }
    return pts.join(' ');
  };
  const name = fit(d.name, 60 * 2.35, 15, 9.5);
  const country = fit(d.country, 70 * 1.7, 11, 8, 0.7);
  return {
    defs: `<path id="${d.uid}-t" d="${arcTop(60)}"/><path id="${d.uid}-b" d="${arcBottom(70)}"/>`,
    body:
      `<polygon points="${hex(97)}" stroke-width="5"/>` +
      `<polygon points="${hex(88)}" stroke-width="1.5"/>` +
      pathText(`${d.uid}-t`, d.name, name) +
      pathText(`${d.uid}-b`, d.country, { ...country, spacing: 0.22, weight: 600 }) +
      mountainGlyph(100, 74, 28, 2) +
      elevationText(100, 102, d.elev, 25) +
      `<line x1="24.5" y1="109" x2="175.5" y2="109" stroke-width="1.5"/>` +
      `<line x1="24.5" y1="126" x2="175.5" y2="126" stroke-width="1.5"/>` +
      plainText(100, 121.6, d.date, { size: 11.5, spacing: 0.14 }) +
      (d.local
        ? plainText(100, 145, esc(d.local), { size: 10, spacing: 0.1, weight: 600, family: 'system-ui, sans-serif' })
        : star(100, 140, 3.6)),
  };
}

function badgeStamp(d) {
  const name = fit(d.name, 128, 17, 9.5);
  const country = fit(d.country, 128, 11, 8, 0.72);
  return {
    defs: `<path id="${d.uid}-t" d="M 38 94 Q 100 58 162 94"/>`,
    body:
      `<path d="M 20 20 H 180 V 106 C 180 146 146 172 100 191 C 54 172 20 146 20 106 Z" stroke-width="5"/>` +
      `<path d="M 28 28 H 172 V 105 C 172 140 141 163 100 181 C 59 163 28 140 28 105 Z" stroke-width="1.5"/>` +
      `<line x1="28" y1="52" x2="172" y2="52" stroke-width="1.5"/>` +
      plainText(100, 45, esc(d.country), { size: country.size, spacing: 0.24, weight: 600 }) +
      pathText(`${d.uid}-t`, d.name, name) +
      mountainGlyph(100, 113, 34, 2.1) +
      elevationText(100, 139, d.elev, 24) +
      `<line x1="52" y1="146" x2="148" y2="146" stroke-width="1.3"/>` +
      plainText(100, 159, d.date, { size: 9.5, spacing: 0.1 }),
  };
}

function customStamp(d, rand) {
  const nameText = d.rawName;
  const words = nameText.split(/\s+/);
  let lines = [nameText];
  if ([...nameText].length > 11 && words.length > 1) {
    // Break near the middle.
    let best = 1;
    let bestDiff = Infinity;
    for (let i = 1; i < words.length; i++) {
      const a = words.slice(0, i).join(' ').length;
      const b = words.slice(i).join(' ').length;
      if (Math.abs(a - b) < bestDiff) { bestDiff = Math.abs(a - b); best = i; }
    }
    lines = [words.slice(0, best).join(' '), words.slice(best).join(' ')];
  }
  const longest = Math.max(...lines.map((l) => [...l].length));
  const nameSize = r1(Math.min(23, 104 / (longest * 0.5)));
  const nameY = lines.length === 1 ? 108 : 99;
  const nameSvg = lines.map((l, i) =>
    plainText(100, r1(nameY + i * nameSize * 0.98), esc(l), { size: nameSize, spacing: 0, weight: 700, family: HAND_FONT }),
  ).join('');
  const elevY = lines.length === 1 ? 129 : r1(nameY + nameSize * 0.98 + 21);
  return {
    defs: `<path id="${d.uid}-t" d="${arcTop(66)}"/><path id="${d.uid}-b" d="${arcBottom(75)}"/>`,
    body:
      `<path d="${wobblyRing(91, 2.4, rand)}" stroke-width="3.4" stroke-dasharray="10 5.5"/>` +
      `<path d="${wobblyRing(81, 1.6, rand, { overshoot: 0.5, start: rand() * 6 })}" stroke-width="1.5"/>` +
      pathText(`${d.uid}-t`, 'FIRST ASCENT', { size: 13, spacing: 0.3 }) +
      pathText(`${d.uid}-b`, 'CUSTOM PEAK', { size: 11, spacing: 0.3, weight: 600 }) +
      star(25, 100, 4) + star(175, 100, 4) +
      // Hand-drawn open mountain.
      `<path d="M 80 ${74} L 92 58 L 97 64 L 106 51 L 121 74" stroke-width="2.2"/>` +
      `<path d="M 102 56.5 L 105 60 L 108 57" stroke-width="1.5"/>` +
      nameSvg +
      plainText(100, elevY, `${esc(fmtNum(d.elev))} m`, { size: 15, spacing: 0.02, weight: 700, family: HAND_FONT }) +
      plainText(100, r1(elevY + 17), d.date, { size: 9.5, spacing: 0.14 }),
  };
}

/**
 * One passport-style ink stamp as SVG markup.
 *
 * @param {object} entry logbook entry ({ id, mountainId, name, localName?, country, elevation, endedAt, custom })
 * @param {object} [opts]
 * @param {number} [opts.size=132] rendered width/height in px (the stamp itself is ~88% of this box)
 * @param {boolean} [opts.rotate=true] bake the deterministic tilt into the SVG
 * @param {string} [opts.className] extra class on the <svg>
 * @returns {string}
 */
export function stampSVG(entry, { size = 132, rotate = true, className = '' } = {}) {
  const style = stampStyle(entry);
  const uid = `summit-stamp-${(style.seed % 46656).toString(36)}-${(++idCounter).toString(36)}`;
  const rand = rng(style.seed ^ 0x9e3779b9);
  const rawName = String(entry.name || 'Unnamed peak');
  const country = entry.custom ? 'Custom peak' : String(entry.country || '');
  const elev = Number(entry.elevation ?? entry.reachedElevation ?? 0);
  const d = {
    uid,
    rawName,
    name: rawName.toUpperCase(),
    country: country.toUpperCase(),
    local: entry.localName || '',
    elev,
    date: stampDate(entry.endedAt),
  };
  const build = { circle: circleStamp, rect: rectStamp, hex: hexStamp, badge: badgeStamp, custom: customStamp }[style.shape];
  const { defs, body } = build(d, rand);

  const when = new Date(entry.endedAt ?? Date.now());
  const label = `${entry.custom ? 'First ascent stamp' : 'Summit stamp'}: ${rawName}` +
    `${entry.custom ? '' : country ? `, ${country}` : ''}, ${fmtNum(elev)} metres, ` +
    `${when.getDate()} ${MONTHS_LONG[when.getMonth()]} ${when.getFullYear()}`;
  const rot = rotate ? style.rotation : 0;

  return `<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" ` +
    `class="summit-stamp summit-stamp--${style.shape}${className ? ` ${esc(className)}` : ''}" ` +
    `viewBox="-14 -14 228 228" width="${size}" height="${size}" role="img" aria-label="${esc(label)}" ` +
    `focusable="false" data-shape="${style.shape}" data-ink="${style.inkName}" style="color:${style.ink}">` +
    `<defs>${inkFilter(`${uid}-ink`, style.seed)}${defs}</defs>` +
    `<g transform="rotate(${rot} 100 100)" opacity="${style.opacity}">` +
    `<g filter="url(#${uid}-ink)" fill="none" stroke="currentColor" stroke-linejoin="round" stroke-linecap="round">` +
    body +
    `</g></g></svg>`;
}
