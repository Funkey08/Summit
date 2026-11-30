// ================= selection-screen concepts (spliced into selection-v1.html) =================
Object.assign(SNOWFRAC, { robson: 0.42, everest: 0.5, 'half-dome': 0, 'table-mountain': 0 });
motion.grass = false;
const CAT = CATALOG.slice().sort((a, b) => a.minutes - b.minutes);
const byId = Object.fromEntries(CAT.map(m => [m.id, m]));
const DURS = CAT.map(m => m.minutes);
const S = { task: 'Finish the STAT139 problem set', minutes: 45, peak: 'fuji' };
{ const u = new URLSearchParams(location.search), pk = u.get('peak'); if (pk && CATALOG.some(m => m.id === pk)) { S.peak = pk; S.minutes = CATALOG.find(m => m.id === pk).minutes; } if (u.get('task') !== null) S.task = u.get('task'); }
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const fmtH = h => { const m = Math.round((((h % 24) + 24) % 24) * 60); return String(Math.floor(m / 60) % 24).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0'); };
const fmtM = n => Math.round(n).toLocaleString('en-US');
const todFor = id => { const h = ((byId[id].clockEnd % 24) + 24) % 24; return h >= 4 && h < 7.5 ? 'dawn' : h >= 7.5 && h < 17 ? 'day' : h >= 17 && h < 20.5 ? 'dusk' : 'night'; };
const ranked = min => CAT.slice().sort((a, b) => Math.abs(a.minutes - min) - Math.abs(b.minutes - min) || a.minutes - b.minutes);
const info = id => { const m = byId[id]; return { ...m, alt: fmtM(m.elevation) + ' m', gain: '+' + fmtM(m.elevation - m.startElevation) + ' m', start: fmtH(m.clockStart), end: fmtH(m.clockEnd) }; };
const today = new Date(), DAY = today.toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long' }), SHORT = today.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' }).toUpperCase();
const PERMIT_NO = 'No. ' + String(47 + today.getDate()).padStart(4, '0');

const listeners = [];
function setState(patch) { Object.assign(S, patch); cards.forEach(c => c.el.classList.remove('on')); listeners.forEach(f => f()); }
const chooseMinutes = m => setState({ minutes: m, peak: ranked(m)[0].id });
const choosePeak = id => setState({ peak: id, minutes: byId[id].minutes });
function bindTask(input) {
  input.value = S.task;
  input.addEventListener('input', e => setState({ task: e.target.value }));
  listeners.push(() => { if (document.activeElement !== input) input.value = S.task; });
}

// elevation profile of the real trail, with the climb's first stretch inked in
function profileSVG(id) {
  const tr = DATA[id].trail, els = tr.map(p => p[4]), lo = Math.min(...els), hi = Math.max(...els), W = 200, H = 40;
  const pts = tr.map(p => [p[3] * W, H - 3 - (p[4] - lo) / Math.max(1, hi - lo) * (H - 6)]);
  const d = pts.map(([x, y], i) => (i ? 'L' : 'M') + x.toFixed(1) + ',' + y.toFixed(1)).join('');
  return `<svg class="prof" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none"><path class="fill" d="${d}L${W},${H}L0,${H}Z"/><path class="line" d="${d}"/></svg>`;
}
// the peak's own skyline, cut out around its summit, for small glyphs
function silhouette(id, cx, base, wv, hv) {
  const d = DATA[id], r = d.ridges[d.peak], sx = d.summit[0], half = 360;
  const i0 = Math.max(0, Math.floor((sx - half) / 4)), i1 = Math.min(400, Math.ceil((sx + half) / 4));
  const seg = r.slice(i0, i1 + 1), lowest = Math.max(...seg), top = Math.min(...seg);
  const pts = seg.map((y, k) => [cx + ((i0 + k) * 4 - sx) / half * (wv / 2), base - (lowest - y) / Math.max(1, lowest - top) * hv]);
  const s = rdp(pts, 0.6);
  return 'M' + s[0][0].toFixed(1) + ',' + base + s.map(([x, y]) => 'L' + x.toFixed(1) + ',' + y.toFixed(1)).join('') + 'L' + s[s.length - 1][0].toFixed(1) + ',' + base + 'Z';
}

// Colour Block scenes, redrawn whenever the peak changes
const scenes = [];
function makeScene(host, label) {
  const cv = document.createElement('canvas'); host.appendChild(cv);
  const r = new ColorBlock(cv, { style: 'poster', fps: 15 });
  if (!label) r.overlay = () => {};
  const sc = { r, host, key: '', last: 0 }; scenes.push(sc); return sc;
}
const t0 = performance.now(), tNow = () => (REDUCED ? 30 : (performance.now() - t0) / 1000);
function refreshScene(sc, force) {
  const key = S.peak + ':' + sc.host.clientWidth;
  if (!force && key === sc.key) return;
  sc.key = key; timeKey = todFor(S.peak);
  const prep = prepare(S.peak); sc.r.setScene(prep, palette(prep, timeKey, 'poster')); sc.r.frame(tNow());
}
listeners.push(() => scenes.forEach(sc => refreshScene(sc)));

// ---------- A. field notebook ----------
function buildNotebook(root) {
  root.innerHTML = `<div class="a-desk"></div><div class="a-spread">
    <div class="a-page a-left">
      <div class="a-postcard"><i class="tape t1"></i><i class="tape t2"></i><div class="scene"></div></div>
      <div class="a-caption hand"></div>
      <div class="a-fits"><div class="lab"></div><ul></ul></div>
    </div>
    <div class="a-page a-right">
      <div class="lab a-date">${esc(DAY)}</div>
      <div class="lab">Today I'm working on</div><input class="hand a-task" aria-label="Task">
      <div class="a-row"><span class="lab">For</span><div class="a-durs"></div></div>
      <div class="a-row"><span class="lab">So I'll climb</span><div class="a-peak hand"></div><div class="a-sub"></div></div>
      <div class="a-stats"></div>
      <div class="a-foot"><div class="a-prof"></div><button class="a-begin">Begin the climb</button></div>
      <div class="stamp a-stamp">On the trail · ${SHORT}</div>
    </div></div>`;
  const q = s => root.querySelector(s);
  bindTask(q('.a-task'));
  const sc = makeScene(q('.a-postcard .scene'), true);
  q('.a-durs').innerHTML = DURS.map(m => `<span class="pick" data-m="${m}">${m}</span>`).join('') + '<span class="lab" style="align-self:center">min</span>';
  q('.a-durs').addEventListener('click', e => { const m = e.target.dataset && e.target.dataset.m; if (m) chooseMinutes(+m); });
  q('.a-fits ul').addEventListener('click', e => { const li = e.target.closest('li'); if (li) choosePeak(li.dataset.id); });
  q('.a-begin').addEventListener('click', () => root.closest('.card').classList.toggle('on'));
  return () => {
    const p = info(S.peak);
    q('.a-caption').textContent = `${p.name}, from ${p.view}`;
    q('.a-fits .lab').textContent = `Climbs of about ${S.minutes} min`;
    q('.a-fits ul').innerHTML = ranked(S.minutes).slice(0, 3).map(m => `<li data-id="${m.id}" class="${m.id === S.peak ? 'on' : ''}"><i>${m.id === S.peak ? 'x' : ''}</i>${esc(m.name)} · ${m.minutes} min</li>`).join('');
    root.querySelectorAll('.a-durs .pick').forEach(el => el.classList.toggle('on', +el.dataset.m === S.minutes));
    q('.a-peak').textContent = p.name;
    q('.a-sub').textContent = `${p.country} · ${p.trail} · ${p.minutes} minutes of focus`;
    q('.a-stats').innerHTML = [[p.alt, 'Summit'], [p.gain, 'Climb'], [p.start, 'Set off'], [p.end, 'Summit at']].map(([v, l]) => `<div><b>${v}</b><span class="lab">${l}</span></div>`).join('');
    q('.a-prof').innerHTML = profileSVG(S.peak);
    refreshScene(sc);
  };
}

// ---------- B. trail map ----------
function buildMap(root) {
  const step = WORLD.step, land = [];
  WORLD.rows.forEach((row, i) => { const lat = WORLD.latMax - i * step; if (lat < -58) return; for (let j = 0; j < row.length; j++) if (row[j] === '1') { const lon = WORLD.lonMin + j * step; land.push(`<rect x="${(lon + 180 - step * 0.34).toFixed(1)}" y="${(90 - lat - step * 0.34).toFixed(1)}" width="${(step * 0.68).toFixed(2)}" height="${(step * 0.68).toFixed(2)}"/>`); } });
  const grat = [];
  for (let lon = -150; lon <= 150; lon += 30) grat.push(`<path d="M${lon + 180},14 V150"/>`);
  for (let lat = 60; lat >= -45; lat -= 30) grat.push(`<path d="M0,${90 - lat} H360"/>`);
  root.innerHTML = `<div class="b-map"></div>
    <div class="b-cart"><b>Summit · Trail map of the world</b><span class="lab">Sheet 1 of 1</span></div>
    <div class="b-world"><svg viewBox="24 16 306 128"><g class="grat">${grat.join('')}</g><g class="land">${land.join('')}</g><g class="pks"></g></svg></div>
    <div class="b-scale"><div class="lab">Time scale · click a stretch of time</div><div class="b-bar"></div><div class="b-ticks"></div><div class="b-note hand"></div></div>
    <svg class="b-compass" viewBox="0 0 40 40"><circle cx="20" cy="22" r="13" fill="none" stroke="#2b2f3a" stroke-width="1"/><path d="M20 6 L24 22 L20 19 L16 22 Z" fill="#2b2f3a"/><path d="M20 38 L24 22 L20 25 L16 22 Z" fill="none" stroke="#2b2f3a" stroke-width="1"/><text x="20" y="5" text-anchor="middle" style="font:700 6px var(--lab);fill:#2b2f3a">N</text></svg>
    <div class="b-legend"><h4>Route card</h4><div class="scene"></div>
      <dl class="b-dl"><dt>Task</dt><dd><input class="hand b-task" aria-label="Task"></dd><dt>Peak</dt><dd class="v-peak"></dd><dt>Summit</dt><dd class="v-alt"></dd><dt>Climb</dt><dd class="v-gain"></dd><dt>Trail</dt><dd class="v-trail"></dd><dt>Time</dt><dd class="v-time"></dd><dt>Local</dt><dd class="v-local"></dd></dl>
      <button class="b-go">Set off</button></div>
    <div class="stamp b-stamp">Departed · ${SHORT}</div>`;
  const q = s => root.querySelector(s);
  bindTask(q('.b-task'));
  const sc = makeScene(q('.b-legend .scene'));
  q('.b-bar').innerHTML = DURS.map(m => `<span data-m="${m}" title="${m} min"></span>`).join('');
  q('.b-ticks').innerHTML = DURS.map(m => `<span data-m="${m}">${m}</span>`).join('');
  root.querySelectorAll('.b-bar, .b-ticks').forEach(el => el.addEventListener('click', e => { const m = e.target.dataset && e.target.dataset.m; if (m) chooseMinutes(+m); }));
  q('.pks').addEventListener('click', e => { const g = e.target.closest('.pk'); if (g) choosePeak(g.dataset.id); });
  q('.b-go').addEventListener('click', () => root.closest('.card').classList.toggle('on'));
  return () => {
    const p = info(S.peak);
    q('.pks').innerHTML = CAT.slice().sort((a, b) => (a.id === S.peak) - (b.id === S.peak)).map(m => {
      const x = m.lon + 180, y = 90 - m.lat, sel = m.id === S.peak, fit = Math.abs(m.minutes - S.minutes) <= 10, s = sel ? 3.6 : 2.3;
      const fill = sel ? '#e2623b' : fit ? '#2b2f3a' : '#f7f0e3';
      const left = x > 250 || (m.lon < -100 && !sel), tx = left ? x - s - 1.6 : x + s + 1.6, label = `<text class="${sel ? 'sel' : ''}" x="${tx}" y="${y + 1.4}" text-anchor="${left ? 'end' : 'start'}">${esc(m.name.replace(/^Mt\. /, ''))}${sel ? ' · ' + fmtM(m.elevation) + ' m' : ''} <tspan>${m.minutes}′</tspan></text>`;
      return `<g class="pk" data-id="${m.id}"><path d="M${x - s},${y + s * 0.7} L${x},${y - s} L${x + s},${y + s * 0.7} Z" fill="${fill}"/>${label}</g>`;
    }).join('');
    root.querySelectorAll('.b-bar span, .b-ticks span').forEach(el => el.classList.toggle('on', +el.dataset.m === S.minutes));
    const near = ranked(S.minutes).filter(m => Math.abs(m.minutes - S.minutes) <= 10).map(m => m.name);
    q('.b-note').textContent = `${S.minutes} minutes reaches ${near.join(' or ')}.`;
    q('.v-peak').textContent = `${p.name}, ${p.country}`; q('.v-alt').textContent = p.alt; q('.v-gain').textContent = p.gain;
    q('.v-trail').textContent = p.trail; q('.v-time').textContent = `${p.minutes} min of focus`; q('.v-local').textContent = `${p.start} → ${p.end}`;
    refreshScene(sc);
  };
}

// ---------- C. climbing permit ----------
function buildPermit(root) {
  root.innerHTML = `<div class="c-desk"></div><div class="c-permit">
    <div class="c-main">
      <div class="c-head"><div class="scene"></div><div class="c-title"><b>Climbing permit</b><span class="lab">${PERMIT_NO}</span></div></div>
      <div class="c-grid">
        <div class="c-f wide"><span class="lab">Objective for this climb</span><input class="hand c-task" aria-label="Task"></div>
        <div class="c-f wide"><span class="lab">Duration (minutes)</span><div class="c-boxes"></div></div>
        <div class="c-f"><span class="lab">Peak</span><span class="v v-peak"></span></div>
        <div class="c-f"><span class="lab">Summit altitude</span><span class="v v-alt"></span></div>
        <div class="c-f"><span class="lab">Elevation gain</span><span class="v v-gain"></span></div>
        <div class="c-f"><span class="lab">Trail</span><span class="v v-trail"></span></div>
        <div class="c-f"><span class="lab">Set off, local</span><span class="v v-start"></span></div>
        <div class="c-f"><span class="lab">Summit, local</span><span class="v v-end"></span></div>
      </div>
      <div class="c-foot"><span class="c-sign">signed, the climber</span><button class="c-issue">Issue permit</button></div>
    </div>
    <div class="c-stub"><span class="lab">Admit one climber</span><div class="c-min"></div><span class="lab v-stubpeak"></span><svg class="c-glyph" viewBox="0 0 100 40" preserveAspectRatio="xMidYMax meet"><path/></svg><span class="lab">${PERMIT_NO}</span></div>
    <div class="stamp c-stamp">Issued · ${SHORT}</div></div>`;
  const q = s => root.querySelector(s);
  bindTask(q('.c-task'));
  const sc = makeScene(q('.c-head .scene'));
  q('.c-boxes').innerHTML = DURS.map(m => `<span data-m="${m}"><i></i>${m}</span>`).join('');
  q('.c-boxes').addEventListener('click', e => { const s = e.target.closest('span'); if (s) chooseMinutes(+s.dataset.m); });
  q('.c-issue').addEventListener('click', () => root.closest('.card').classList.toggle('on'));
  return () => {
    const p = info(S.peak);
    q('.v-peak').textContent = p.name; q('.v-alt').textContent = p.alt; q('.v-trail').textContent = p.trail; q('.v-gain').textContent = p.gain;
    q('.v-start').textContent = p.start; q('.v-end').textContent = p.end;
    root.querySelectorAll('.c-boxes span').forEach(el => el.classList.toggle('on', +el.dataset.m === S.minutes));
    q('.c-min').innerHTML = `${p.minutes}<small>Minutes</small>`; q('.v-stubpeak').textContent = p.name;
    q('.c-glyph path').setAttribute('d', silhouette(S.peak, 50, 40, 100, 34));
    refreshScene(sc);
  };
}

// ---------- D. planner page ----------
function buildPlanner(root) {
  root.innerHTML = `<div class="d-desk"></div><div class="d-page">
      <div class="d-top"><div class="d-title">Plan for today</div><span class="lab">${esc(DAY)}</span></div>
      <div class="d-task"><i></i><input class="hand d-taskin" aria-label="Task"></div>
      <div class="d-ruler"><svg viewBox="0 0 1000 170" preserveAspectRatio="none"></svg></div>
      <div class="d-card"><div class="scene"></div><div><div class="d-name"></div><div class="d-sub"></div><div class="d-stats"></div></div></div>
      <button class="d-tab">Start climb</button>
      <div class="stamp d-stamp">Underway · ${SHORT}</div>
    </div>`;
  const q = s => root.querySelector(s);
  bindTask(q('.d-taskin'));
  const sc = makeScene(q('.d-card .scene'));
  const X = m => 30 + (m / 120) * 940, BASE = 120;
  const TONES = ['#8fb3ad', '#c9a27e', '#a6849c', '#77a0aa', '#d48672', '#6f9aa6', '#b6a17a', '#8c7aa6'];
  q('.d-ruler svg').addEventListener('click', e => {
    const g = e.target.closest('.pk'); if (g) return choosePeak(g.dataset.id);
    const box = e.currentTarget.getBoundingClientRect(), m = ((e.clientX - box.left) / box.width * 1000 - 30) / 940 * 120;
    chooseMinutes(ranked(m)[0].minutes);
  });
  q('.d-tab').addEventListener('click', () => root.closest('.card').classList.toggle('on'));
  return () => {
    const p = info(S.peak);
    const order = CAT.slice().sort((a, b) => (a.id === S.peak) - (b.id === S.peak) || b.elevation - a.elevation);
    let svg = `<line class="base" x1="20" y1="${BASE}" x2="980" y2="${BASE}"/>`;
    for (let m = 0; m <= 120; m += 15) svg += `<line class="tick" x1="${X(m)}" y1="${BASE}" x2="${X(m)}" y2="${BASE + (m % 30 ? 7 : 12)}"/><text x="${X(m)}" y="${BASE + 30}" text-anchor="middle">${m}${m === 120 ? ' min' : ''}</text>`;
    order.forEach(m => {
      const sel = m.id === S.peak, hv = 22 + 78 * (m.elevation / 8849);
      svg += `<g class="pk" data-id="${m.id}"><path d="${silhouette(m.id, X(m.minutes), BASE, 120, hv)}" fill="${sel ? '#e2623b' : TONES[CAT.indexOf(m) % TONES.length]}"/></g>`;
    });
    const sx = X(S.minutes);
    svg += `<path d="M${sx - 9},${BASE + 50} L${sx},${BASE + 38} L${sx + 9},${BASE + 50} Z" fill="#e2623b"/>`;
    q('.d-ruler svg').innerHTML = svg;
    q('.d-name').textContent = p.name;
    q('.d-sub').textContent = `${p.country} · ${p.trail} · from ${p.view}`;
    q('.d-stats').innerHTML = [[p.minutes + ' min', 'Focus'], [p.alt, 'Summit'], [p.gain, 'Climb'], [p.start + ' → ' + p.end, 'Local time']].map(([v, l]) => `<div><b>${v}</b><span class="lab">${l}</span></div>`).join('');
    refreshScene(sc);
  };
}

// ---------- board ----------
const SEL = [
  { id: 'notebook', name: 'Field notebook', nod: "Closest to a hiker's journal", build: buildNotebook,
    text: "A two-page spread. A postcard of the peak is taped in on the left, and today's entry is on the right: you write the task on the first line and circle a time, and the climb fills itself in underneath, with the real trail's elevation sketched at the bottom. Begin stamps the page." },
  { id: 'map', name: 'Trail map', nod: 'Closest to a folded paper trail map', build: buildMap,
    text: "The world as a dotted paper map with every peak marked. The map's scale bar is the timer: click a stretch of time and the peaks that fit are inked in. The route card in the corner holds the task, peak, altitude, trail and in-game times." },
  { id: 'permit', name: 'Climbing permit', nod: 'Closest to a national-park permit', build: buildPermit,
    text: "A paper permit on a desk, with the peak as its header. The task goes on the Objective line, time is a row of tick boxes, and the rest is filled in by hand. Issuing it stamps the permit, and the stub keeps the time and the peak's real silhouette." },
  { id: 'planner', name: 'Planner page', nod: 'Closest to a bullet-journal planner', build: buildPlanner,
    text: "One dotted notebook page where all eight real silhouettes stand on a time ruler, so the climbs read as a little mountain range of options. Pick a peak or a point on the ruler, write the task on the checkbox line, and the climb's card fills in below." },
];
const board = document.getElementById('board'), cards = [];
for (const c of SEL) {
  const el = document.createElement('div'); el.className = 'card';
  el.innerHTML = `<div class="shot"><button class="zoom">Enlarge</button><div class="root"></div></div><div class="meta"><h3>${c.name}</h3><span class="nod">${c.nod}</span><p>${c.text}</p>` +
    `<button data-hermes-send="Let's go with the ${c.name} selection screen for Summit.">Use this design</button></div>`;
  board.appendChild(el);
  const root = el.querySelector('.root');
  const render = c.build(root);
  listeners.push(render);
  el.querySelector('.zoom').addEventListener('click', () => { el.classList.toggle('big'); el.querySelector('.zoom').textContent = el.classList.contains('big') ? 'Shrink' : 'Enlarge'; requestAnimationFrame(() => scenes.forEach(sc => refreshScene(sc, true))); });
  cards.push({ el, c });
}
listeners.forEach(f => f());
let rz = null;
new ResizeObserver(() => { clearTimeout(rz); rz = setTimeout(() => scenes.forEach(sc => refreshScene(sc, true)), 120); }).observe(board);
window.__sel = { cards: cards.length, scenes: scenes.length, ok: true };
if (!REDUCED) {
  const loop = () => { const now = performance.now(); scenes.forEach(sc => { if (now - sc.last > 66) { sc.last = now; sc.r.frame(tNow()); } }); requestAnimationFrame(loop); };
  requestAnimationFrame(loop);
}
