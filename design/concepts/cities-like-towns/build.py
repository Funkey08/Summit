"""Build the cities-like-towns concept board.

Usage: python3 build.py VARIANTS_DIR  (the dir made by variants.py, with out/<v> app crops and hi/<v> 3200x1800 renders)
Writes img/*.jpg next to this script and board.html.
"""
import os, subprocess, sys

V = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "img")
os.makedirs(IMG, exist_ok=True)

VARIANTS = [
    ("current", "Now", "The skyline as it is: flat facades, a shaded strip, a lit edge, no windows by day."),
    ("a-blocks", "A · Town blocks",
     "Every city building is drawn the way the towns draw their blocks: a front face, the side face toward the "
     "vanishing point, a cornice, sparse punched windows (office towers get a dark band per floor). The far hazed "
     "mass stays a silhouette. Renderer option <code>look: \"blocks\"</code>."),
    ("b-daywindows", "B · Day windows",
     "The lightest touch: the skyline keeps its flat facades and gains the towns' day detail, punched windows on "
     "some buildings and a parapet lip on flat tops. Option <code>dayWindows</code>."),
    ("c-middle", "C · Meet in the middle",
     "B on the cities, and the towns move toward the skylines: fewer, wider houses, flat facades, two-tone trees, "
     "no trims or hedges. Option <code>artDetail: \"simple\"</code>. Only Grouse has a town, so C differs from B "
     "only there."),
]
PEAKS = [
    ("grouse-mountain", "Grouse Mountain", "North Vancouver's houses and Lonsdale's towers stand in one strip at the same "
     "distance, so the two styles meet head to head: this is where the mismatch shows most.", (1300, 1200, 1300, 220)),
    ("victoria-peak", "Victoria Peak", "A whole skyline, no town: the question is whether the towers should carry the "
     "towns' drawing style.", (150, 1000, 1500, 350)),
    ("diamond-head", "Diamond Head", "Kaimana and the Gold Coast towers under the crater, between palms.", (2250, 1090, 800, 180)),
]
HOURS = [("12.00", "noon"), ("21.00", "night")]


def run(*a):
    subprocess.run(a, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


for v, _, _ in VARIANTS:
    for p, _, _, (x, y, w, h) in PEAKS:
        for hr, hn in HOURS:
            app = os.path.join(V, "out", v, f"{p}-h{hr}-app.png")
            run("sips", "-s", "format", "jpeg", "-s", "formatOptions", "86", app, "--out", os.path.join(IMG, f"{p}-{v}-{hn}.jpg"))
            big = os.path.join(V, "hi", v, f"{p}-h{hr}-p0.4.png")
            tmp = os.path.join(IMG, "_crop.png")
            run("sips", "-c", str(h), str(w), "--cropOffset", str(y), str(x), big, "--out", tmp)
            run("sips", "-s", "format", "jpeg", "-s", "formatOptions", "90", tmp, "--out", os.path.join(IMG, f"{p}-{v}-{hn}-zoom.jpg"))
            os.remove(tmp)

cards = []
for p, title, why, _ in PEAKS:
    row = []
    for v, name, desc in VARIANTS:
        row.append(f"""
      <figure class="card">
        <div class="frame"><img data-base="img/{p}-{v}" src="img/{p}-{v}-noon.jpg" alt="{title}, {name}"></div>
        <div class="zoom"><img data-base="img/{p}-{v}" data-zoom="1" src="img/{p}-{v}-noon-zoom.jpg" alt="{title}, {name}, close"></div>
        <figcaption><b>{name}</b></figcaption>
      </figure>""")
    cards.append(f"""
  <section>
    <h2>{title}</h2>
    <p class="why">{why}</p>
    <div class="row">{''.join(row)}
    </div>
  </section>""")

opts = "".join(f"<li><b>{n}</b>: {d}</li>" for _, n, d in VARIANTS[1:])
html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Summit · cities drawn like the towns</title>
<style>
  :root {{ --paper:#f6f1e7; --ink:#2b2a27; --muted:#6f6a60; --accent:#ff6b3d; --line:#d9d0bf; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:#e9dfcc; color:var(--ink); font:15px/1.5 -apple-system, "SF Pro Text", Helvetica, sans-serif; }}
  header, section, .notes {{ max-width:1500px; margin:0 auto; padding:18px 28px; }}
  header {{ padding-top:30px; }}
  h1 {{ font-size:26px; margin:0 0 6px; }}
  h2 {{ font-size:19px; margin:18px 0 2px; }}
  .why {{ color:var(--muted); margin:0 0 12px; max-width:900px; }}
  .bar {{ display:flex; gap:8px; align-items:center; margin-top:14px; }}
  .bar button {{ font:inherit; padding:6px 14px; border:2px solid var(--ink); background:var(--paper); border-radius:6px; cursor:pointer; box-shadow:3px 3px 0 var(--ink); }}
  .bar button.on {{ background:var(--accent); color:#fff; }}
  .row {{ display:grid; grid-template-columns:repeat(2, 1fr); gap:14px; }}
  .card {{ margin:0; background:var(--paper); border:2px solid var(--ink); border-radius:8px; box-shadow:4px 4px 0 var(--ink); overflow:hidden; }}
  .frame img, .zoom img {{ display:block; width:100%; height:auto; cursor:zoom-in; }}
  .zoom {{ border-top:2px solid var(--ink); }}
  figcaption {{ padding:8px 12px; }}
  ul {{ max-width:1000px; }}
  li {{ margin:6px 0; }}
  code {{ background:#fff8; padding:0 4px; border-radius:3px; }}
  #big {{ position:fixed; inset:0; background:#000c; display:none; align-items:center; justify-content:center; cursor:zoom-out; }}
  #big img {{ max-width:96vw; max-height:94vh; image-rendering:auto; }}
</style></head><body>
<header>
  <h1>Cities drawn like the towns</h1>
  <p class="why">The skylines (Victoria Peak, Diamond Head, Lonsdale under Grouse) were drawn before the towns grown
  into the land, so they speak a different language: flat silhouettes with a shaded strip, where the towns draw each
  house as a block with a front, a side face toward the vanishing point, a roof and a few windows. Three directions,
  rendered by the real renderer at the app's crop; the lower picture in each card is a close-up of the city.
  Click any picture to see it large.</p>
  <ul>{opts}</ul>
  <div class="bar">Time: <button class="on" data-h="noon">Noon</button><button data-h="night">Night</button></div>
</header>
{''.join(cards)}
<div class="notes">
  <h2>More ideas, not rendered yet</h2>
  <ul>
    <li><b>D · One palette.</b> Give each city the inks its towns use (Vancouver's concrete, brick and brown roofs;
    Hong Kong's cream, mint and peach) and the towns' roof tones, so colour ties them even where the shapes differ.</li>
    <li><b>E · Grow the near city as a town.</b> Draw North Vancouver's low-rise belt with the <code>town</code>
    grid (taller floors, no fields) and keep a skyline only for the few towers behind it.</li>
    <li><b>F · Trees in the city.</b> Street trees and park crowns between the blocks, as the towns have gardens:
    Hong Kong's waterfront figs, Waikiki's monkeypods and palms in among the towers rather than in front.</li>
    <li><b>G · One haze ladder.</b> Towns and cities at the same distance get the same haze, so a near city never
    looks paler than a farther village (Lonsdale is hazier than its neighbours now).</li>
  </ul>
  <p class="why">Options combine: A with D and G is the fullest match; B with G is the lightest.</p>
</div>
<div id="big"><img alt=""></div>
<script>
  let hour = "noon";
  document.querySelectorAll(".bar button").forEach(b => b.onclick = () => {{
    hour = b.dataset.h;
    document.querySelectorAll(".bar button").forEach(x => x.classList.toggle("on", x === b));
    document.querySelectorAll("img[data-base]").forEach(i => i.src = i.dataset.base + "-" + hour + (i.dataset.zoom ? "-zoom" : "") + ".jpg");
  }});
  const big = document.getElementById("big");
  document.querySelectorAll("img[data-base]").forEach(i => i.onclick = () => {{ big.querySelector("img").src = i.src; big.style.display = "flex"; }});
  big.onclick = () => big.style.display = "none";
</script>
</body></html>
"""
open(os.path.join(HERE, "board.html"), "w").write(html)
print("ok", len(os.listdir(IMG)), "images")
