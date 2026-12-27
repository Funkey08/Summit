#!/usr/bin/env python3
"""Build the morning page for a Summit night: one card per change, before/after sliders, picks to paste back.

    python3 tools/overnight/morning.py <night-dir>

<night-dir> holds state.json, records/<slug>.json and renders/<slug>/<peak>-h<hour>-app.png, with the night's
base renders in renders/base/. Writes <night-dir>/morning.html (open it from Finder or with `open`).
Record fields: slug, branch, track, title, kind (fix | alternative | adjustments), group (alternatives share one),
problem, idea, evidence [..], peaks [..], measures [{name, before, after, better: lower|higher}], review [{by, note}],
costs, decision, app (path relative to the night dir), commits [..], media [..] (GIF/PNG/MP4 paths relative to the
night dir: animations, screen recordings, contact sheets).
"""
import html, json, os, sys
from datetime import datetime

night = os.path.abspath(sys.argv[1])
state = json.load(open(os.path.join(night, "state.json"))) if os.path.exists(os.path.join(night, "state.json")) else {}
hours = state.get("hours", ["12.00", "21.00"])
rec_dir = os.path.join(night, "records")
records = []
for f in sorted(os.listdir(rec_dir)) if os.path.isdir(rec_dir) else []:
    if f.endswith(".json"):
        try:
            records.append(json.load(open(os.path.join(rec_dir, f))))
        except Exception as e:  # a broken record still shows up, so nothing is lost silently
            records.append({"slug": f[:-5], "title": f"(unreadable record {f}: {e})", "track": "?"})

def E(s):  # records may hold null fields (an audit record has "branch": null)
    return html.escape("" if s is None else str(s))


def img(slug, peak, hour):
    rel = f"renders/{slug}/{peak}-h{hour}-app.png"
    return rel if os.path.exists(os.path.join(night, rel)) else None


def measures_table(ms):
    if not ms:
        return ""
    rows = []
    for m in ms:
        b, a, better = m.get("before"), m.get("after"), m.get("better", "lower")
        cls = ""
        if isinstance(b, (int, float)) and isinstance(a, (int, float)) and a != b:
            cls = "good" if (a < b) == (better == "lower") else "bad"
        rows.append(f"<tr><td>{E(str(m.get('name', '')))}</td><td>{E(str(b))}</td><td class='{cls}'>{E(str(a))}</td></tr>")
    return "<table class='m'><tr><th>measure</th><th>before</th><th>after</th></tr>" + "".join(rows) + "</table>"


def card(r):
    slug = r.get("slug", "?")
    peaks = r.get("peaks") or []
    sliders = []
    for p in peaks:
        base, new = img("base", p, hours[0]), img(slug, p, hours[0])
        if not new:
            if base:  # a real peak this branch should have rendered; anything else ("all 48") is not a peak id
                sliders.append(f"<div class='missing'>{E(p)}: no render</div>")
            continue
        if not base:  # a new scene (Track E) or a new screen: nothing to compare against
            sliders.append(f"""
        <figure class="cmp solo" data-slug="{E(slug)}" data-peak="{E(p)}">
          <img class="after" src="{E(new)}" alt="{E(p)}">
          <figcaption>{E(p)} <span class="hint">new: no earlier version</span></figcaption>
        </figure>""")
            continue
        sliders.append(f"""
        <figure class="cmp" data-slug="{E(slug)}" data-peak="{E(p)}">
          <div class="sbslabels"><span>before (night base)</span><span>this branch</span></div>
          <div class="stack">
            <img class="before" src="{E(base)}" alt="{E(p)} before">
            <div class="afterwrap"><img class="after" src="{E(new)}" alt="{E(p)} after"></div>
            <input type="range" min="0" max="100" value="50" aria-label="before/after">
          </div>
          <figcaption>{E(p)} <span class="hint">left: before (night base) · right: this branch</span></figcaption>
        </figure>""")
    media = []
    for m in r.get("media", []):
        rel = m if not os.path.isabs(m) else os.path.relpath(m, night)
        if not os.path.exists(os.path.join(night, rel)):
            continue
        if rel.lower().endswith((".mp4", ".mov", ".webm")):
            media.append(f"<video src='{E(rel)}' controls loop muted playsinline></video>")
        else:
            media.append(f"<img src='{E(rel)}' alt='{E(os.path.basename(rel))}'>")
    def note(x):  # review notes come as {by, note} or as plain strings
        return f"<li><b>{E(x.get('by', ''))}</b>: {E(x.get('note', ''))}</li>" if isinstance(x, dict) else f"<li>{E(x)}</li>"
    review = "".join(note(x) for x in r.get("review") or [])
    evidence = "".join(f"<li>{E(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False))}</li>" for x in r.get("evidence") or [])
    app = r.get("app")
    app_html = (f"<p class='app'>App: <code>{E(app)}</code> <button class='copy' data-text=\"open '{E(os.path.normpath(os.path.join(night, app)))}'\">copy open command</button></p>"
                if app else "")
    return f"""
    <article class="card" id="{E(slug)}" data-slug="{E(slug)}" data-title="{E(r.get('title', slug))}">
      <header><h3>{E(r.get('title', slug))}</h3>
        <span class="badge">track {E(str(r.get('track', '?')))}</span><span class="badge kind">{E(r.get('kind', 'fix'))}</span>
        <code class="branch">{E(r.get('branch', ''))}</code></header>
      <p><b>Problem.</b> {E(r.get('problem', ''))}</p>
      <p><b>Idea.</b> {E(r.get('idea', ''))}</p>
      {f"<p><b>Costs.</b> {E(r['costs'])}</p>" if r.get('costs') else ''}
      {f"<p><b>Tests.</b> {E(r['tests'])}</p>" if r.get('tests') else ''}
      {measures_table(r.get('measures'))}
      {f"<details><summary>Evidence</summary><ul>{evidence}</ul></details>" if evidence else ''}
      {f"<details><summary>Review notes (not a verdict)</summary><ul>{review}</ul></details>" if review else ''}
      {app_html}
      {f"<div class='media'>{''.join(media)}</div>" if media else ''}
      <div class="sliders">{''.join(sliders)}</div>
      <div class="pick">
        <label><input type="radio" name="p-{E(slug)}" value="keep"> Keep</label>
        <label><input type="radio" name="p-{E(slug)}" value="reject"> Reject</label>
        <label><input type="radio" name="p-{E(slug)}" value="rework"> Rework</label>
        <input type="text" class="note" placeholder="why, or what to change">
      </div>
    </article>"""


groups, order = {}, []
for r in records:
    g = r.get("group") or r.get("slug")
    if g not in groups:
        groups[g] = []
        order.append(g)
    groups[g].append(r)

sections = []
for g in order:
    rs = groups[g]
    if len(rs) > 1:
        sections.append(f"<section class='group'><h2>Alternatives: {E(g)}</h2><div class='alts'>{''.join(card(r) for r in rs)}</div></section>")
    else:
        sections.append(f"<section>{card(rs[0])}</section>")

decisions = [r for r in records if r.get("decision")]
dec_html = "".join(f"<li><a href='#{E(r.get('slug', ''))}'>{E(r.get('title', ''))}</a>: {E(r['decision'])}</li>" for r in decisions)
tracks = "".join(f"<li><b>{E(k)}</b>: {E(v)}</li>" for k, v in (state.get("summary") or {}).items())
log_path = os.path.join(night, "log.md")
log = open(log_path).read() if os.path.exists(log_path) else ""
hour_buttons = "".join(f"<button data-h='{E(h)}' class='{'on' if i == 0 else ''}'>{E(h)}</button>" for i, h in enumerate(hours))

page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>Summit · night of {E(state.get('date', os.path.basename(night)))}</title>
<style>
:root {{ --paper:#f6f1e7; --ink:#2b2a27; --muted:#6f6a60; --accent:#ff6b3d; --good:#2f7d4f; --bad:#b5473a; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:#e9dfcc; color:var(--ink); font:15px/1.5 -apple-system, Helvetica, sans-serif; }}
main {{ max-width:1500px; margin:0 auto; padding:24px 28px 80px; }}
h1 {{ margin:0 0 4px; }} h2 {{ margin:28px 0 8px; font-size:18px; }} h3 {{ margin:0; font-size:17px; display:inline; }}
.bar {{ position:sticky; top:0; z-index:5; background:#e9dfccee; padding:10px 0; display:flex; gap:8px; align-items:center; }}
button {{ font:inherit; padding:5px 12px; border:2px solid var(--ink); background:var(--paper); border-radius:6px; cursor:pointer; box-shadow:2px 2px 0 var(--ink); }}
button.on {{ background:var(--accent); color:#fff; }}
.card {{ background:var(--paper); border:2px solid var(--ink); border-radius:8px; box-shadow:4px 4px 0 var(--ink); padding:14px 16px; margin:14px 0; }}
.alts {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(560px, 1fr)); gap:14px; }}
.badge {{ font-size:12px; background:#ddd2bd; border-radius:10px; padding:1px 8px; margin-left:8px; }}
.branch {{ font-size:12px; color:var(--muted); margin-left:8px; }}
table.m {{ border-collapse:collapse; margin:8px 0; font-size:14px; }} table.m td, table.m th {{ border:1px solid #cfc4ae; padding:3px 10px; }}
td.good {{ color:var(--good); font-weight:600; }} td.bad {{ color:var(--bad); font-weight:600; }}
.sliders {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(520px, 1fr)); gap:12px; margin-top:10px; }}
.media {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(420px, 1fr)); gap:12px; margin-top:10px; }}
.media img, .media video {{ width:100%; border-radius:4px; image-rendering:pixelated; }}
.cmp {{ margin:0; }} .cmp.solo img {{ width:100%; display:block; }}
.sbslabels {{ display:none; font-size:12px; color:var(--muted); grid-template-columns:1fr 1fr; gap:6px; }}
body.sbs .sbslabels {{ display:grid; }}
body.sbs .stack {{ display:grid; grid-template-columns:1fr 1fr; gap:6px; }}
body.sbs .afterwrap {{ position:static; clip-path:none !important; }}
body.sbs .stack input, body.sbs .hint {{ display:none; }}
body.sbs .sliders {{ grid-template-columns:1fr; }} .stack {{ position:relative; line-height:0; }}
.stack img {{ width:100%; display:block; }}
.afterwrap {{ position:absolute; inset:0; overflow:hidden; clip-path:inset(0 0 0 50%); }}
.stack input {{ position:absolute; inset:auto 0 6px 0; width:100%; }}
figcaption {{ font-size:13px; color:var(--muted); line-height:1.4; padding-top:4px; }} .hint {{ margin-left:8px; }}
.pick {{ margin-top:10px; display:flex; gap:14px; align-items:center; flex-wrap:wrap; }}
.pick .note {{ flex:1; min-width:260px; font:inherit; padding:4px 8px; border:1.5px solid #bfb39b; border-radius:5px; }}
textarea#out {{ width:100%; height:180px; font:13px/1.4 ui-monospace, monospace; display:none; margin-top:8px; }}
pre.log {{ white-space:pre-wrap; background:var(--paper); padding:12px; border-radius:6px; font-size:13px; }}
</style></head><body><main>
<h1>Summit · night of {E(state.get('date', os.path.basename(night)))}</h1>
<p>Built {datetime.now().strftime('%Y-%m-%d %H:%M')} · {len(records)} change(s) · base <code>{E(state.get('base', ''))}</code></p>
{f"<h2>What each track did</h2><ul>{tracks}</ul>" if tracks else ''}
{f"<h2>Decisions needed</h2><ul>{dec_html}</ul>" if dec_html else ''}
<div class="bar">View: <button data-v="slider" class="on">Slider</button><button data-v="sbs">Side by side</button>
  &nbsp; Time of day: {hour_buttons}
  <button id="copy">Copy my picks</button><span id="copied"></span></div>
<textarea id="out" readonly></textarea>
{''.join(sections) if sections else '<p>No changes were recorded this night.</p>'}
{f"<details><summary>Night log</summary><pre class='log'>{E(log)}</pre></details>" if log else ''}
</main>
<script>
document.querySelectorAll('.stack').forEach(s => {{
  const r = s.querySelector('input'), w = s.querySelector('.afterwrap');
  r.oninput = () => w.style.clipPath = 'inset(0 0 0 ' + r.value + '%)';
}});
document.querySelectorAll('.bar button[data-h]').forEach(b => b.onclick = () => {{
  document.querySelectorAll('.bar button[data-h]').forEach(x => x.classList.toggle('on', x === b));
  document.querySelectorAll('img.before, img.after').forEach(i => i.src = i.src.replace(/-h[0-9.]+-app\\.png$/, '-h' + b.dataset.h + '-app.png'));
}});
function setView(v) {{
  document.body.classList.toggle('sbs', v === 'sbs');
  document.querySelectorAll('.bar button[data-v]').forEach(x => x.classList.toggle('on', x.dataset.v === v));
  try {{ localStorage.setItem('summit-view', v); }} catch (e) {{}}
}}
document.querySelectorAll('.bar button[data-v]').forEach(b => b.onclick = () => setView(b.dataset.v));
try {{ setView(localStorage.getItem('summit-view') || 'slider'); }} catch (e) {{}}
document.querySelectorAll('button.copy').forEach(b => b.onclick = () => navigator.clipboard.writeText(b.dataset.text));
document.getElementById('copy').onclick = () => {{
  const lines = ['Summit picks for the night of {E(state.get('date', os.path.basename(night)))}:'];
  document.querySelectorAll('article.card').forEach(c => {{
    const v = c.querySelector('input[type=radio]:checked'), n = c.querySelector('.note').value.trim();
    if (v || n) lines.push('- ' + c.dataset.slug + ' (' + c.dataset.title + '): ' + (v ? v.value : 'no pick') + (n ? ' | ' + n : ''));
  }});
  const text = lines.join('\\n'), out = document.getElementById('out');
  out.value = text; out.style.display = 'block'; out.select();
  (navigator.clipboard ? navigator.clipboard.writeText(text) : Promise.reject()).then(
    () => document.getElementById('copied').textContent = ' copied, paste it into the chat',
    () => document.getElementById('copied').textContent = ' select the text below and copy it');
}};
</script></body></html>"""
open(os.path.join(night, "morning.html"), "w").write(page)
print(os.path.join(night, "morning.html"))
