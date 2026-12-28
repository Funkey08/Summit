#!/usr/bin/env python3
"""Build the morning page for a Summit night: what changed and what needs a decision, first; details below.

    python3 tools/overnight/morning.py <night-dir>

<night-dir> holds state.json, records/<slug>.json and renders/<slug>/<peak>-h<hour>-app.png, with the night's
base renders in renders/base/. Writes <night-dir>/morning.html.

The page leads with each record's `summary` (one plain sentence) and its `decisions`
([{id, question, options, recommended}]; an older plain-string `decision` is shown as an open question).
`display`: compare (default: before/after against the night base), gallery (a grid of the record's peaks), solo.
`before`: optional renders/<dir> name to compare against instead of renders/base (e.g. last night's art images).
Other fields (problem, idea, costs, measures, evidence, review, tests, media, app, commits) sit in a details fold.
"""
import html, json, os, re, sys
from datetime import datetime

night = os.path.abspath(sys.argv[1])
sp = os.path.join(night, "state.json")
state = json.load(open(sp)) if os.path.exists(sp) else {}
hours = state.get("hours", ["12.00", "21.00"])
date = state.get("date", os.path.basename(night))
TRACK_NAMES = {"A": "Landscape cleanup", "B": "Pixel art", "C": "App interface", "D": "iOS", "E": "New mountains",
               "F": "New rendering methods"}
TRACK_NAMES.update(state.get("track_names") or {})

rec_dir = os.path.join(night, "records")
records = []
for f in sorted(os.listdir(rec_dir)) if os.path.isdir(rec_dir) else []:
    if f.endswith(".json"):
        try:
            records.append(json.load(open(os.path.join(rec_dir, f))))
        except Exception as e:  # a broken record still shows up, so nothing is lost silently
            records.append({"slug": f[:-5], "title": f"(unreadable record {f})", "summary": str(e), "track": "?"})


def E(s):
    return html.escape("" if s is None else str(s))


def slug_of(r):
    return str(r.get("slug") or "?")


def pretty(peak):
    return " ".join(w.capitalize() for w in str(peak).replace("_", "-").split("-"))


def first_sentence(text):
    text = (text or "").strip()
    m = re.match(r"(.+?[.!?])(\s|$)", text)
    return m.group(1) if m else text


def summary_of(r):
    # only the record's own plain summary: falling back to the idea or problem text brings back the jargon
    return str(r.get("summary") or "")


def img_rel(slug, peak, hour):
    rel = f"renders/{slug}/{peak}-h{hour}-app.png"
    return rel if os.path.exists(os.path.join(night, rel)) else None


def decisions_of(r):
    out = []
    for i, d in enumerate(r.get("decisions") or []):
        if isinstance(d, dict) and d.get("question"):
            opts = [str(o) for o in (d.get("options") or [])]
            rec = d.get("recommended")
            if isinstance(rec, str):  # a recommendation given as option text: match it to its index
                rec = next((k for k, o in enumerate(opts) if o == rec or o.startswith(rec)), None)
            out.append({"id": d.get("id") or f"{slug_of(r)}-{i}", "question": d["question"],
                        "options": opts, "recommended": rec, "first": bool(d.get("first"))})
        elif isinstance(d, str):
            out.append({"id": f"{slug_of(r)}-{i}", "question": d, "options": [], "recommended": None})
    old = r.get("decision")
    if old and not out:
        for i, q in enumerate(old if isinstance(old, list) else [old]):
            out.append({"id": f"{slug_of(r)}-d{i}", "question": str(q), "options": [], "recommended": None})
    return out


def measures_table(ms):
    rows = []
    for m in ms or []:
        if not isinstance(m, dict):
            continue
        b, a, better = m.get("before"), m.get("after"), m.get("better", "lower")
        cls = ""
        if isinstance(b, (int, float)) and isinstance(a, (int, float)) and a != b:
            cls = "good" if (a < b) == (better == "lower") else "bad"
        rows.append(f"<tr><td>{E(m.get('name'))}</td><td>{E(b)}</td><td class='{cls}'>{E(a)}</td></tr>")
    return ("<table class='m'><tr><th>measure</th><th>before</th><th>after</th></tr>" + "".join(rows) + "</table>") if rows else ""


def pick_radios(slug, prefix):
    return "".join(f"<label class='pill'><input type='radio' name='{prefix}-{E(slug)}' value='{v}' data-slug='{E(slug)}'>"
                   f"<span>{t}</span></label>" for v, t in (("keep", "Keep"), ("reject", "Reject"), ("rework", "Rework")))


def compare_figs(r):
    slug, figs = slug_of(r), []
    for p in r.get("peaks") or []:
        new = img_rel(slug, p, hours[0])
        if not new:
            continue
        base = img_rel(r.get("before") or "base", p, hours[0])  # `before`: another renders/<dir> to compare against
        if not base:
            figs.append(f"<figure class='solo'><img class='timed zoom' src='{E(new)}' alt='{E(pretty(p))}' data-title='{E(pretty(p))}'>"
                        f"<figcaption>{E(pretty(p))}</figcaption></figure>")
            continue
        figs.append(f"""<figure class="cmp"><div class="sbslabels"><span>before</span><span>after</span></div>
          <div class="stack"><img class="before timed" src="{E(base)}" alt="{E(pretty(p))} before">
            <div class="afterwrap"><img class="after timed" src="{E(new)}" alt="{E(pretty(p))} after"></div>
            <input type="range" min="0" max="100" value="50" aria-label="before and after"></div>
          <figcaption>{E(pretty(p))} <span class="hint">drag: left before, right after</span></figcaption></figure>""")
    return f"<div class='figs'>{''.join(figs)}</div>" if figs else ""


def gallery_figs(r):
    slug, figs = slug_of(r), []
    for p in r.get("peaks") or []:
        new = img_rel(slug, p, hours[0])
        if not new:
            continue
        base = img_rel(r.get("before") or "base", p, hours[0]) or ""
        figs.append(f"<figure class='g'><img class='timed zoom' src='{E(new)}' alt='{E(pretty(p))}' data-title='{E(pretty(p))}' "
                    f"data-base='{E(base)}' loading='lazy'><figcaption>{E(pretty(p))}</figcaption></figure>")
    return f"<div class='gallery'>{''.join(figs)}</div>" if figs else ""


def media_html(r):
    out = []
    rels = [os.path.relpath(m, night) if os.path.isabs(str(m)) else str(m) for m in (r.get("media") or [])]
    gifs = {os.path.splitext(x)[0] for x in rels if x.lower().endswith(".gif")}
    for rel in rels:
        if not os.path.exists(os.path.join(night, rel)):
            continue
        if rel.lower().endswith((".mp4", ".mov", ".webm")) and os.path.splitext(rel)[0] in gifs:
            continue  # the GIF twin plays by itself; skip the video copy
        if rel.lower().endswith((".mp4", ".mov", ".webm")):
            out.append(f"<video src='{E(rel)}' controls loop muted playsinline></video>")
        else:
            out.append(f"<img class='zoom' src='{E(rel)}' alt='{E(os.path.basename(rel))}' data-title='{E(os.path.basename(rel))}'>")
    return f"<div class='media'>{''.join(out)}</div>" if out else ""


def details_html(r):
    parts = []
    for key, label in (("problem", "Problem"), ("idea", "Idea"), ("costs", "Costs")):
        if r.get(key):
            parts.append(f"<p><b>{label}.</b> {E(r[key])}</p>")
    parts.append(measures_table(r.get("measures")))
    ev = [x for x in (r.get("evidence") or []) if x]
    if ev:
        parts.append("<p><b>Evidence.</b></p><ul>" + "".join(f"<li>{E(x)}</li>" for x in ev) + "</ul>")
    rv = []
    for x in r.get("review") or []:
        rv.append(f"<li><b>{E(x.get('by'))}</b>: {E(x.get('note'))}</li>" if isinstance(x, dict) else f"<li>{E(x)}</li>")
    if rv:
        parts.append("<p><b>Review notes</b> (notes, not a verdict).</p><ul>" + "".join(rv) + "</ul>")
    if r.get("tests"):
        parts.append(f"<p><b>Tests.</b> {E(r['tests'])}</p>")
    if r.get("branch"):
        parts.append(f"<p><b>Branch.</b> <code>{E(r['branch'])}</code></p>")
    body = "".join(p for p in parts if p)
    return f"<details><summary>Details</summary>{body}</details>" if body else ""


def app_html(r):
    app = r.get("app")
    if not app:
        return ""
    path = os.path.normpath(os.path.join(night, app))
    return (f"<button class='copy' data-text=\"open '{E(path)}'\">Copy the command to open this in the app</button>")


def card(r):
    slug = slug_of(r)
    display = r.get("display") or ("gallery" if r.get("kind") == "gallery" else "compare")
    figs = gallery_figs(r) if display == "gallery" else compare_figs(r)
    peaks = [p for p in (r.get("peaks") or []) if img_rel(slug, p, hours[0])]
    n = len(peaks)
    noun = ("mountain" if display == "gallery" else "peak changed") if n == 1 else ("mountains" if display == "gallery" else "peaks changed")
    count = f"<span class='count'>{n} {noun}</span>" if peaks else ""
    return f"""<article class="card" id="{E(slug)}" data-slug="{E(slug)}" data-title="{E(r.get('title') or slug)}">
      <h4>{E(r.get('title') or slug)} {count}</h4>
      <p class="sum">{E(summary_of(r))}</p>
      {media_html(r)}{figs}
      <div class="row">{pick_radios(slug, 'pc')}<input type="text" class="note" data-slug="{E(slug)}" placeholder="note (optional)">
        {app_html(r)}</div>
      {details_html(r)}
    </article>"""


# order: tracks alphabetically, galleries and fixes before audits; alternatives grouped
def track_of(r):
    return str(r.get("track") or "?")


ORDER = [str(t) for t in (state.get("track_order") or [])]  # optional: tracks listed first, in this order
tracks = sorted({track_of(r) for r in records}, key=lambda t: (ORDER.index(t) if t in ORDER else len(ORDER), t))
by_track = {t: [r for r in records if track_of(r) == t] for t in tracks}
for t in tracks:
    by_track[t].sort(key=lambda r: (r.get("kind") == "audit", str(r.get("group") or ""), slug_of(r)))

glance, sections, decisions = [], [], []
for t in tracks:
    rs = by_track[t]
    name = TRACK_NAMES.get(t, f"Track {t}")
    tsum = (state.get("summary") or {}).get(t, "")
    items = "".join(f"<li><a href='#{E(slug_of(r))}'>{E(r.get('title') or slug_of(r))}</a>"
                    f"{('<span class=dash> — </span><span class=s>' + E(summary_of(r)) + '</span>') if summary_of(r) else ''}<span class='picks'>{pick_radios(slug_of(r), 'p')}</span></li>"
                    for r in rs)
    glance.append(f"<div class='trk'><h3>{E(name)}</h3>{f'<p class=tsum>{E(tsum)}</p>' if tsum else ''}<ol>{items}</ol></div>")
    cards, seen = [], set()
    for r in rs:
        g = r.get("group")
        if g and g in seen:
            continue
        mates = [x for x in rs if g and x.get("group") == g]
        if len(mates) > 1:
            seen.add(g)
            cards.append(f"<div class='alts'><p class='altlabel'>Alternatives for one problem: compare them side by side</p>"
                         f"<div class='altgrid'>{''.join(card(x) for x in mates)}</div></div>")
        else:
            cards.append(card(r))
    sections.append(f"<section class='trk-sec' id='track-{E(t)}'><h3>{E(name)}</h3>{''.join(cards)}</section>")
    for r in rs:
        for d in decisions_of(r):
            decisions.append((r, d))

decisions.sort(key=lambda rd: not rd[1].get("first"))  # stable: decisions marked "first" lead
dec_html = []
for r, d in decisions:
    opts = "".join(
        f"<label class='pill'><input type='radio' name='d-{E(d['id'])}' value='{E(o)}'><span>{E(o)}"
        f"{' <em>(suggested)</em>' if d['recommended'] == i else ''}</span></label>" for i, o in enumerate(d["options"]))
    dec_html.append(f"""<div class="dec" data-id="{E(d['id'])}" data-q="{E(d['question'])}">
      <p class="q">{E(d['question'])} <a class="from" href="#{E(slug_of(r))}">({E(r.get('title') or slug_of(r))})</a></p>
      <div class="row">{opts}<input type="text" class="dnote" placeholder="{'or write your answer' if d['options'] else 'your answer'}"></div></div>""")

n_changes = len([r for r in records if r.get("kind") != "audit"])
hour_buttons = "".join(f"<button data-h='{E(h)}' class='{'on' if i == 0 else ''}'>{'Noon' if h.startswith('12') else ('Night' if h.startswith('21') else E(h))}</button>"
                       for i, h in enumerate(hours))

page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Summit · night of {E(date)}</title>
<style>
:root {{ --paper:#fbf8f2; --ink:#24231f; --muted:#6d685e; --line:#ddd5c5; --accent:#e8643a; --good:#2f7d4f; --bad:#b5473a; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:#efe8da; color:var(--ink); font:16px/1.5 -apple-system, "Segoe UI", Helvetica, sans-serif; }}
main {{ max-width:1180px; margin:0 auto; padding:28px 24px 90px; }}
h1 {{ font-size:28px; margin:0; }} .sub {{ color:var(--muted); margin:2px 0 18px; }}
h2 {{ font-size:20px; margin:30px 0 10px; }} h3 {{ font-size:17px; margin:18px 0 6px; }} h4 {{ font-size:17px; margin:0 0 4px; }}
.panel {{ background:var(--paper); border:1px solid var(--line); border-radius:10px; padding:16px 20px; }}
.trk ol {{ margin:4px 0 8px; padding-left:22px; }} .trk li {{ margin:6px 0; }}
.trk li a {{ font-weight:600; color:var(--ink); }} .tsum {{ color:var(--muted); margin:0 0 4px; }}
.s {{ color:#3c3a34; }} .picks {{ margin-left:8px; white-space:nowrap; }}
.pill {{ display:inline-block; margin:2px 4px 2px 0; cursor:pointer; }}
.pill input {{ display:none; }} .pill span {{ display:inline-block; padding:2px 10px; border:1px solid #bfb5a2; border-radius:999px; font-size:13px; background:#fff; }}
.pill input:checked + span {{ background:var(--ink); color:#fff; border-color:var(--ink); }}
.pill em {{ font-style:normal; opacity:.65; }}
.dec {{ padding:10px 0; border-top:1px solid var(--line); }} .dec:first-child {{ border-top:0; }}
.q {{ margin:0 0 4px; font-weight:600; }} .from {{ font-weight:400; color:var(--muted); font-size:13px; }}
.row {{ display:flex; flex-wrap:wrap; gap:6px; align-items:center; margin-top:6px; }}
.note, .dnote {{ flex:1; min-width:200px; font:inherit; font-size:14px; padding:4px 8px; border:1px solid #cfc6b4; border-radius:6px; }}
.bar {{ position:sticky; top:0; z-index:5; background:#efe8daee; backdrop-filter:blur(4px); padding:10px 0; display:flex; gap:6px; align-items:center; flex-wrap:wrap; border-bottom:1px solid var(--line); }}
button {{ font:inherit; font-size:14px; padding:4px 12px; border:1px solid #bfb5a2; background:#fff; border-radius:6px; cursor:pointer; }}
button.on {{ background:var(--ink); color:#fff; border-color:var(--ink); }} button.main {{ background:var(--accent); color:#fff; border-color:var(--accent); margin-left:auto; }}
.card {{ background:var(--paper); border:1px solid var(--line); border-radius:10px; padding:14px 16px; margin:12px 0; }}
.sum {{ margin:0 0 8px; font-size:16px; }} .count {{ font-weight:400; font-size:13px; color:var(--muted); margin-left:6px; }}
.figs {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(340px, 1fr)); gap:10px; }}
.gallery {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(260px, 1fr)); gap:10px; }}
figure {{ margin:0; }} figure img {{ width:100%; display:block; border-radius:4px; }}
.g img, .solo img, .media img {{ cursor:zoom-in; }}
figcaption {{ font-size:13px; color:var(--muted); padding-top:3px; }} .hint {{ margin-left:6px; opacity:.8; }}
.stack {{ position:relative; line-height:0; }} .afterwrap {{ position:absolute; inset:0; overflow:hidden; clip-path:inset(0 0 0 50%); }}
.stack input {{ position:absolute; inset:auto 0 6px 0; width:100%; }}
.sbslabels {{ display:none; font-size:12px; color:var(--muted); grid-template-columns:1fr 1fr; gap:6px; }}
body.sbs .sbslabels {{ display:grid; }} body.sbs .stack {{ display:grid; grid-template-columns:1fr 1fr; gap:6px; }}
body.sbs .afterwrap {{ position:static; clip-path:none !important; }} body.sbs .stack input, body.sbs .hint {{ display:none; }}
body.sbs .figs {{ grid-template-columns:1fr; }}
.media {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(340px, 1fr)); gap:10px; margin-bottom:10px; }}
.media img, .media video {{ width:100%; border-radius:4px; image-rendering:pixelated; }}
.alts {{ margin:14px 0; }} .altlabel {{ font-size:13px; color:var(--muted); margin:0; }}
.altgrid {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(330px, 1fr)); gap:12px; }} .altgrid .card {{ margin:6px 0; }}
details {{ margin-top:8px; font-size:14px; }} summary {{ cursor:pointer; color:var(--muted); }}
table.m {{ border-collapse:collapse; margin:8px 0; font-size:13px; }} table.m td, table.m th {{ border:1px solid var(--line); padding:3px 8px; }}
td.good {{ color:var(--good); font-weight:600; }} td.bad {{ color:var(--bad); font-weight:600; }}
textarea#out {{ width:100%; height:200px; font:13px/1.4 ui-monospace, monospace; display:none; margin-top:8px; }}
dialog {{ border:0; padding:0; background:#111; max-width:96vw; max-height:96vh; border-radius:8px; }}
dialog img {{ display:block; max-width:96vw; max-height:88vh; image-rendering:auto; }}
dialog .dbar {{ display:flex; gap:6px; padding:8px; background:#111; color:#eee; align-items:center; }}
dialog .dbar button {{ background:#333; color:#eee; border-color:#555; }} dialog .dbar button.on {{ background:#eee; color:#111; }}
dialog::backdrop {{ background:rgba(0,0,0,.7); }}
</style></head><body><main>
<h1>Summit · night of {E(date)}</h1>
<p class="sub">{n_changes} changes · {len(decisions)} decisions for you · built {datetime.now().strftime('%d %b %H:%M')}</p>

<h2>What changed</h2>
<div class="panel">{''.join(glance) if glance else '<p>No changes were recorded.</p>'}</div>

{f'<h2>Decisions for you</h2><div class="panel">' + ''.join(dec_html) + '</div>' if dec_html else ''}

<div class="bar">View <button data-v="slider" class="on">Slider</button><button data-v="sbs">Side by side</button>
  &nbsp;Time {hour_buttons}<button class="main" id="copy">Copy my picks</button><span id="copied"></span></div>
<textarea id="out" readonly></textarea>

<h2>The changes, one by one</h2>
{''.join(sections)}
</main>
<dialog id="lb"><img id="lbimg" alt=""><div class="dbar"><span id="lbtitle"></span>
  <button id="lbthis" class="on">This version</button><button id="lbbase">Current app look</button>
  <span style="flex:1"></span><button id="lbprev">‹</button><button id="lbnext">›</button><button id="lbclose">Close</button></div></dialog>
<script>
const $$ = s => Array.from(document.querySelectorAll(s));
$$('.stack').forEach(s => {{ const r = s.querySelector('input'), w = s.querySelector('.afterwrap');
  r.oninput = () => w.style.clipPath = 'inset(0 0 0 ' + r.value + '%)'; }});
let hour = '{E(hours[0])}';
function swapHour(src) {{ return src.replace(/-h[0-9.]+-app\\.png$/, '-h' + hour + '-app.png'); }}
$$('.bar button[data-h]').forEach(b => b.onclick = () => {{
  hour = b.dataset.h; $$('.bar button[data-h]').forEach(x => x.classList.toggle('on', x === b));
  $$('img.timed').forEach(i => {{ i.src = swapHour(i.getAttribute('src')); if (i.dataset.base) i.dataset.base = swapHour(i.dataset.base); }});
}});
function setView(v) {{ document.body.classList.toggle('sbs', v === 'sbs');
  $$('.bar button[data-v]').forEach(x => x.classList.toggle('on', x.dataset.v === v));
  try {{ localStorage.setItem('summit-view', v); }} catch (e) {{}} }}
$$('.bar button[data-v]').forEach(b => b.onclick = () => setView(b.dataset.v));
try {{ setView(localStorage.getItem('summit-view') || 'slider'); }} catch (e) {{}}
// picks: the list at the top and each card stay in step
$$('input[type=radio][data-slug]').forEach(i => i.onchange = () => {{
  $$('input[type=radio][data-slug="' + i.dataset.slug + '"][value="' + i.value + '"]').forEach(x => x.checked = true); }});
$$('button.copy').forEach(b => b.onclick = () => {{ navigator.clipboard.writeText(b.dataset.text);
  b.textContent = 'Copied: paste it into Terminal'; }});
// lightbox
const lb = document.getElementById('lb'), lbimg = document.getElementById('lbimg');
let lbList = [], lbIdx = 0, lbMode = 'this';
function lbShow() {{ const i = lbList[lbIdx]; if (!i) return;
  const base = i.dataset.base; document.getElementById('lbbase').style.display = base ? '' : 'none';
  lbimg.src = (lbMode === 'base' && base) ? base : i.getAttribute('src');
  document.getElementById('lbtitle').textContent = i.dataset.title || '';
  document.getElementById('lbthis').classList.toggle('on', lbMode !== 'base');
  document.getElementById('lbbase').classList.toggle('on', lbMode === 'base'); }}
$$('img.zoom').forEach(i => i.onclick = () => {{
  const box = i.closest('.gallery, .figs, .media'); lbList = box ? Array.from(box.querySelectorAll('img.zoom')) : [i];
  lbIdx = lbList.indexOf(i); lbMode = 'this'; lbShow(); lb.showModal(); }});
document.getElementById('lbthis').onclick = () => {{ lbMode = 'this'; lbShow(); }};
document.getElementById('lbbase').onclick = () => {{ lbMode = 'base'; lbShow(); }};
document.getElementById('lbprev').onclick = () => {{ lbIdx = (lbIdx - 1 + lbList.length) % lbList.length; lbShow(); }};
document.getElementById('lbnext').onclick = () => {{ lbIdx = (lbIdx + 1) % lbList.length; lbShow(); }};
document.getElementById('lbclose').onclick = () => lb.close();
lb.onclick = e => {{ if (e.target === lb) lb.close(); }};
document.addEventListener('keydown', e => {{ if (!lb.open) return;
  if (e.key === 'ArrowRight') document.getElementById('lbnext').click();
  if (e.key === 'ArrowLeft') document.getElementById('lbprev').click(); }});
// copy picks
document.getElementById('copy').onclick = () => {{
  const lines = ['Summit picks for the night of {E(date)}:'];
  $$('article.card').forEach(c => {{ const s = c.dataset.slug;
    const v = document.querySelector('input[name="p-' + s + '"]:checked'), n = c.querySelector('.note').value.trim();
    if (v || n) lines.push('- ' + s + ' (' + c.dataset.title + '): ' + (v ? v.value : 'no pick') + (n ? ' | ' + n : '')); }});
  const ds = $$('.dec').map(d => {{ const v = d.querySelector('input[type=radio]:checked'), n = d.querySelector('.dnote').value.trim();
    return (v || n) ? '- ' + d.dataset.q + ' -> ' + (v ? v.value : '') + (n ? (v ? ' | ' : '') + n : '') : null; }}).filter(Boolean);
  if (ds.length) {{ lines.push('Decisions:'); lines.push(...ds); }}
  const text = lines.join('\\n'), out = document.getElementById('out');
  out.value = text; out.style.display = 'block'; out.select();
  (navigator.clipboard ? navigator.clipboard.writeText(text) : Promise.reject()).then(
    () => document.getElementById('copied').textContent = ' copied: paste it into the chat',
    () => document.getElementById('copied').textContent = ' select the text below and copy it');
}};
</script></body></html>"""
open(os.path.join(night, "morning.html"), "w").write(page)
print(os.path.join(night, "morning.html"))
