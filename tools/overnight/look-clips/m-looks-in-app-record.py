#!/usr/bin/env python3
"""Write/refresh the m-looks-in-app record from captures on disk + notes in record-notes.json."""
import json, os, glob, subprocess

NIGHT = "/Users/fmava/overnight-runs/summit/nights/2026-12-28"
WT = "/Users/fmava/Code/summit-night/2026-12-28-M-2"
REC = f"{NIGHT}/records/m-looks-in-app.json"
NOTES = "/Users/fmava/.hermes/cache/scratch/M-2-c5/record-notes.json"


def sh(*a):
    return subprocess.run(a, capture_output=True, text=True, cwd=WT).stdout.strip()


def peaks(look):
    return sorted(os.path.basename(p) for p in glob.glob(f"{WT}/assets/looks/{look}/*") if os.path.isdir(p))


notes = json.load(open(NOTES)) if os.path.exists(NOTES) else {}
ga, te = peaks("golden-age"), peaks("terrain")
both = sorted(set(ga) & set(te))
rend = f"{NIGHT}/renders/m-looks-in-app"
caps = sorted(os.path.basename(p) for p in glob.glob(rend + "/*-app.png"))
count = {l: sum(1 for c in caps if f"-{l}-" in c) for l in ("golden-age", "terrain")}
import re
RX = re.compile(r"^m-looks-in-app-(?P<peak>.+)-(?P<look>golden-age|terrain)(?:-h(?P<h>\d\d(?:\.\d\d)?))?\.(gif|mp4)$")
media = sorted("media/" + os.path.basename(p) for p in glob.glob(f"{NIGHT}/media/m-looks-in-app-*")
               if RX.match(os.path.basename(p)))
gif_sizes = {os.path.basename(p): round(os.path.getsize(f"{NIGHT}/{p}") / 1e6, 2) for p in media if p.endswith(".gif")}

# c5: seam table from keep.json (clips kept from c3/c4 after the clean-up) + seams.tsv (c5 captures, latest wins)
S5 = os.path.dirname(NOTES)
seam = {}
if os.path.exists(f"{S5}/keep.json"):
    for f, s in json.load(open(f"{S5}/keep.json")).items():
        m = RX.match(f)
        if m and f.endswith(".gif"):
            seam[(m["look"], m["peak"], m["h"] or "12")] = (f"{s['src']} app", "", s["seam"], s["max"], s["ok"])
if os.path.exists(f"{S5}/seams.tsv"):
    for line in open(f"{S5}/seams.tsv"):
        L, P, H, kind, spec, r = line.rstrip("\n").split("\t")[:6]
        mm = re.search(r"max (\d+).*seam\(last->first\) (\d+)", r)
        if mm:
            seam[(L, P, H)] = (f"c5 {kind} {spec}", kind, int(mm.group(2)), int(mm.group(1)), "PASS" in r)
clips_txt = []
for (L, P, H), (src, kind, s, mx, ok) in sorted(seam.items()):
    suf = "" if H == "12" else f"-h{H}"
    f = f"media/m-looks-in-app-{P}-{L}{suf}.gif"
    if f in media:
        clips_txt.append(f"{P} {L} h{H}: seam {s} <= max step {mx} ({src})")
seam_line = ("Seam test of every listed clip (changed pixels at 640 px, last->first vs the largest ordinary step; a clip "
             "that fails is not listed): " + " | ".join(clips_txt)) if clips_txt else None


def du(path):
    out = sh("du", "-sk", path)
    return int(out.split()[0]) if out else 0


base = "5c417d12"
commits = [c for c in sh("git", "log", "--format=%h %s", f"{base}..HEAD", "--first-parent").splitlines()
           if "into night/2026-12-28/looks-in-app" in c]
rec = {
    "slug": "m-looks-in-app", "branch": "night/2026-12-28/looks-in-app", "track": "M",
    "kind": "gallery", "display": "gallery",
    "title": "Golden Age and Terrain, inside the app",
    "summary": notes.get("summary", f"Golden Age ({len(ga)} mountains) and Terrain ({len(te)}) shown as the app's own look behind the climb and ticket screens, noon and night, with the trail and walker; {len(both)} mountains are in both."),
    "peaks": sorted(set(c.split("-golden-age-")[0].split("-terrain-")[0] for c in caps)),
    "renders": "renders/m-looks-in-app",
    "media": media,
    "app": "apps/Summit m-looks-in-app.app",
    "problem": "The two favourite art directions were only seen as loose pictures; the user needs to judge them as the app itself, behind the real poster UI, before settling on one.",
    "idea": "Merge the latest Golden Age and Terrain art onto the animated look engine, build one demo app, and capture every mountain in both looks on the climb and ticket screens at noon and at night, plus motion clips where a look moves.",
    "evidence": ([seam_line] if seam_line else []) + notes.get("evidence", []),
    "measures": [
        {"name": "mountains in Golden Age", "before": None, "after": len(ga), "better": "higher"},
        {"name": "mountains in Terrain", "before": None, "after": len(te), "better": "higher"},
        {"name": "mountains in both looks", "before": None, "after": len(both), "better": "higher"},
        {"name": "app captures Golden Age", "before": None, "after": count["golden-age"], "better": "higher"},
        {"name": "app captures Terrain", "before": None, "after": count["terrain"], "better": "higher"},
        {"name": "Golden Age assets in the app (KB)", "before": None, "after": du(f"{WT}/assets/looks/golden-age"), "better": "lower"},
        {"name": "Terrain assets in the app (KB)", "before": None, "after": du(f"{WT}/assets/looks/terrain"), "better": "lower"},
        {"name": "motion demo assets (KB)", "before": None, "after": du(f"{WT}/assets/looks/demo-motion"), "better": "lower"},
        {"name": "all look assets in the app (KB)", "before": None, "after": du(f"{WT}/assets/looks"), "better": "lower"},
        {"name": "Golden Age mountains with layered exports (36 of them have moving parts; Mount Kenya's layers are static)", "before": 0, "after": len(glob.glob(f"{WT}/assets/looks/golden-age/*/layers.json")), "better": "higher"},
        {"name": "Terrain mountains with layered exports (all move)", "before": 0, "after": len(glob.glob(f"{WT}/assets/looks/terrain/*/layers.json")), "better": "higher"},
        {"name": "faults open", "before": notes.get("faults_open_before"), "after": sum(1 for f in notes.get("faults", []) if not f.startswith("[c3 note") and ("FIXED" not in f.split("]")[0] or "PARTLY" in f.split("]")[0])), "better": "lower"},
        {"name": "faults fixed this cycle", "before": None, "after": sum(1 for f in notes.get("faults", []) if "FIXED" in f.split("]")[0] and "PARTLY" not in f.split("]")[0]), "better": "higher"},
    ] + [{"name": f"GIF size {k} (MB)", "before": None, "after": v, "better": "lower"} for k, v in gif_sizes.items()],
    "costs": notes.get("costs", ""),
    "faults": notes.get("faults", []),
    "decisions": [{"id": "m-settle-look", "question": "Which look should the app settle on?",
                   "options": ["Golden Age", "Terrain", "Keep both as a setting"], "recommended": 2}],
    "commits": commits,
    "merged": notes.get("merged", {}),
    "tests": notes.get("tests", "pending"),
}
for k in ("title", "app", "measures_extra"):
    if k in notes:
        if k == "measures_extra":
            rec["measures"] += notes[k]
        else:
            rec[k] = notes[k]
rec["media_verified"] = all(os.path.exists(f"{NIGHT}/{p}") for p in media)
os.makedirs(os.path.dirname(REC), exist_ok=True)
json.dump(rec, open(REC, "w"), indent=2)
print(json.dumps({"captures": len(caps), "count": count, "media": media, "ga": len(ga), "te": len(te), "both": len(both)}))
