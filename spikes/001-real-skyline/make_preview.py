"""Builds preview.html from skylines.json (run after skyline.py)."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
data = json.load(open(os.path.join(HERE, "skylines.json")))

FAR_TO_NEAR = ["#c9d8e3", "#9fb6c8", "#6d8aa3", "#34506a"]
HERO = "#7f9bb3"

panels = []
for k, r in data.items():
    W, H = r["W"], r["H"]
    paths = []
    for i, d in enumerate(r["layers"]):
        fill = HERO if i == r["peak_index"] else FAR_TO_NEAR[i]
        paths.append(f'<path d="{d}" fill="{fill}"/>')
        if i == r["peak_index"] and r["snow"]:
            paths.append(f'<path d="{r["snow"]}" fill="#fbfcfd"/>')
    label_x = r["peak_x"]
    panels.append(f"""
  <figure>
    <svg viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">
      <defs><linearGradient id="sky-{k}" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#9ccbec"/><stop offset=".65" stop-color="#dcebf3"/><stop offset="1" stop-color="#f6efe4"/>
      </linearGradient></defs>
      <rect width="{W}" height="{H}" fill="url(#sky-{k})"/>
      {''.join(paths)}
      <line x1="{label_x:.0f}" y1="{r['peak_y'] - 14:.0f}" x2="{label_x:.0f}" y2="{r['peak_y'] - 54:.0f}" stroke="#1f3446" stroke-width="2"/>
      <text x="{label_x + 10:.0f}" y="{r['peak_y'] - 40:.0f}" class="pk">{r['name'].upper()}</text>
      <text x="{label_x + 10:.0f}" y="{r['peak_y'] - 18:.0f}" class="pe">{r['peak_elev']:,.0f} m in the data</text>
    </svg>
    <figcaption><b>{r['name']}</b> {r['subtitle']}. Built from {r['n_tiles']} elevation tiles; vertical scale ×{r['exag']:.2f}.</figcaption>
  </figure>""")

html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Spike 001: real skylines</title>
<style>
  .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(380px,1fr));gap:18px}}
  figure{{margin:0}}
  svg{{display:block;width:100%;aspect-ratio:16/8;border-radius:10px;border:1px solid var(--border)}}
  figcaption{{margin-top:8px;font-size:13px;line-height:1.45;color:var(--muted-foreground)}}
  figcaption b{{color:var(--foreground);font-weight:600}}
  .pk{{font:700 22px "Avenir Next Condensed","DIN Condensed",sans-serif;letter-spacing:.14em;fill:#1f3446}}
  .pe{{font:500 17px "Avenir Next",sans-serif;fill:#3d566b}}
</style></head><body><div class="grid">{''.join(panels)}
</div></body></html>"""
open(os.path.join(HERE, "preview.html"), "w").write(html)
print("wrote preview.html", len(html), "bytes")
