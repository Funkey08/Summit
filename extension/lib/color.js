// Small colour helpers for the scene renderer. Colours are "#rrggbb" strings.

export function parse(hex) {
  const h = hex.charAt(0) === '#' ? hex.slice(1) : hex;
  const n = parseInt(h.length === 3 ? h.split('').map((c) => c + c).join('') : h, 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

export function format(rgb) {
  return '#' + rgb.map((v) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('');
}

/** Linear blend from a (t = 0) to b (t = 1). */
export function mix(a, b, t) {
  const x = parse(a);
  const y = parse(b);
  const k = Math.max(0, Math.min(1, t));
  return format([x[0] + (y[0] - x[0]) * k, x[1] + (y[1] - x[1]) * k, x[2] + (y[2] - x[2]) * k]);
}

/** Blend across three stops: t = 0 -> a, 0.5 -> b, 1 -> c. */
export function mix3(a, b, c, t) {
  return t <= 0.5 ? mix(a, b, t * 2) : mix(b, c, (t - 0.5) * 2);
}

/** Multiply brightness (f < 1 darkens). */
export function shade(a, f) {
  const x = parse(a);
  return format([x[0] * f, x[1] * f, x[2] * f]);
}

export function rgba(hex, alpha) {
  const [r, g, b] = parse(hex);
  return 'rgba(' + r + ',' + g + ',' + b + ',' + Math.max(0, Math.min(1, alpha)).toFixed(3) + ')';
}

/** Relative luminance 0..1, for picking legible overlay text. */
export function luminance(hex) {
  const [r, g, b] = parse(hex).map((v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
