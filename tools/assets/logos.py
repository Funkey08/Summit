"""Writes assets/sites/<domain>.svg for every domain in SummitCore's
Blocklist.siteGroups, from Simple Icons (CC0) where the brand has a mark, and a
neutral monogram tile otherwise. Also writes assets/sites/README.md.

Run from anywhere: python3 tools/assets/logos.py
Needs network access (raw.githubusercontent.com)."""
import json
import os
import re
import unicodedata
import urllib.request

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(REPO, "assets", "sites")
SWIFT = os.path.join(REPO, "Packages", "SummitKit", "Sources", "SummitCore", "Blocklist.swift")
RAW = "https://raw.githubusercontent.com/simple-icons/simple-icons/develop/"

# domain -> Simple Icons slug (None: no mark in Simple Icons, draw a monogram)
SLUGS = {
    "instagram.com": "instagram", "tiktok.com": "tiktok", "x.com": "x", "facebook.com": "facebook",
    "reddit.com": "reddit", "youtube.com": "youtube", "snapchat.com": "snapchat", "threads.net": "threads",
    "pinterest.com": "pinterest", "linkedin.com": None, "tumblr.com": "tumblr", "bsky.app": "bluesky",
    "mastodon.social": "mastodon", "discord.com": "discord", "netflix.com": "netflix", "twitch.tv": "twitch",
    "primevideo.com": None, "disneyplus.com": None, "max.com": "max", "hulu.com": None,
    "news.ycombinator.com": "ycombinator", "nytimes.com": "newyorktimes", "cnn.com": "cnn", "bbc.com": None,
    "theguardian.com": "theguardian", "cbc.ca": "cbc", "amazon.com": None, "ebay.com": "ebay",
    "etsy.com": "etsy", "temu.com": None, "shein.com": None, "aliexpress.com": "aliexpress",
}

# Monogram glyphs, drawn as round-capped strokes on a 24x24 tile (no fonts needed).
GLYPHS = {
    "linkedin.com": ("in", "M 7.2,10.4 L 7.2,17 M 7.2,7.1 L 7.2,7.3 M 10.8,17 L 10.8,10.4 M 10.8,12.9 C 11.6,10.9 13,10.2 14.6,10.3 C 16.3,10.4 17,11.6 17,13.4 L 17,17"),
    "primevideo.com": ("P", "M 8.6,17.6 L 8.6,6.6 L 12.6,6.6 C 15.2,6.6 16.4,7.9 16.4,9.9 C 16.4,11.9 15.2,13.2 12.6,13.2 L 8.6,13.2"),
    "disneyplus.com": ("D+", "M 5.6,17 L 5.6,7 L 8.4,7 C 11.6,7 13,9.2 13,12 C 13,14.8 11.6,17 8.4,17 Z M 15,12 L 19.4,12 M 17.2,9.8 L 17.2,14.2"),
    "hulu.com": ("h", "M 8,5.8 L 8,17.6 M 8,12 C 8.8,10.6 10.2,9.9 11.8,9.9 C 14.2,9.9 15.6,11.1 15.6,13.4 L 15.6,17.6"),
    "bbc.com": ("B", "M 8.4,6.6 L 8.4,17.4 L 12.9,17.4 C 15.1,17.4 16.2,16.3 16.2,14.6 C 16.2,12.9 15.1,11.9 12.9,11.9 L 8.4,11.9 M 8.4,11.9 L 12.4,11.9 C 14.3,11.9 15.3,10.9 15.3,9.3 C 15.3,7.6 14.3,6.6 12.4,6.6 L 8.4,6.6"),
    "amazon.com": ("a", "M 9.6,10.6 C 10.3,9.7 11.2,9.3 12.4,9.3 C 14.4,9.3 15.2,10.3 15.2,12.1 L 15.2,16.8 M 15.2,13 C 11.4,12.8 8.8,13.4 8.8,15.2 C 8.8,16.4 9.8,17 11,17 C 12.8,17 14.4,16 15.2,14.6"),
    "temu.com": ("T", "M 6.8,6.8 L 17.2,6.8 M 12,6.8 L 12,17.4"),
    "shein.com": ("S", "M 15.6,8.4 C 14.8,7.2 13.6,6.6 12,6.6 C 9.8,6.6 8.4,7.7 8.4,9.4 C 8.4,13 15.8,11.2 15.8,14.8 C 15.8,16.5 14.3,17.5 12,17.5 C 10.2,17.5 8.8,16.8 8,15.5"),
}
TILE = "M 4.6,1.2 L 19.3,1 C 21.6,1 23,2.4 23,4.7 L 23.1,19.3 C 23.1,21.6 21.6,23 19.3,23 L 4.7,23.1 C 2.4,23.1 1,21.7 1,19.4 L 0.9,4.6 C 0.9,2.4 2.3,1.2 4.6,1.2 Z"


def domains():
    src = open(SWIFT).read()
    block = src[src.index("siteGroups"):src.index("defaultList")]
    return re.findall(r'\("([a-z0-9.\-]+\.[a-z]+)",\s*"([^"]+)"\)', block)


def si_slug(e):
    if "slug" in e:
        return e["slug"]
    t = e["title"]
    for a, b in (("+", "plus"), (".", "dot"), ("&", "and"), ("đ", "d"), ("ħ", "h"), ("ı", "i"), ("ł", "l"), ("ß", "ss")):
        t = t.replace(a, b)
    t = "".join(c for c in unicodedata.normalize("NFD", t) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", t.lower())


def get(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return r.read().decode()


def main():
    os.makedirs(OUT, exist_ok=True)
    try:
        data = json.loads(get(RAW + "data/simple-icons.json"))
    except Exception:
        data = json.loads(get(RAW + "_data/simple-icons.json"))
    data = data["icons"] if isinstance(data, dict) else data
    info = {si_slug(e): e for e in data}
    rows = []
    for domain, title in domains():
        slug = SLUGS.get(domain)
        if slug and slug in info:
            e = info[slug]
            svg = get(RAW + f"icons/{slug}.svg")
            d = re.search(r'<path d="([^"]+)"', svg).group(1)
            hexc = "#" + e["hex"].upper()
            out = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" data-site="{domain}" data-title="{title}" '
                   f'data-color="{hexc}" data-source="simple-icons" data-slug="{slug}" data-license="CC0-1.0">\n'
                   f'  <path d="{d}"/>\n</svg>\n')
            rows.append(f"| `{domain}` | {title} | `{slug}` | `{hexc}` | Simple Icons, CC0 1.0 |")
        else:
            label, glyph = GLYPHS[domain]
            out = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" data-site="{domain}" data-title="{title}" '
                   f'data-color="#6B6F76" data-source="monogram" data-monogram="{label}">\n'
                   f'  <path class="tile" d="{TILE}" fill="#6B6F76"/>\n'
                   f'  <path class="glyph" d="{glyph}" fill="none" stroke="#FFFFFF" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>\n</svg>\n')
            rows.append(f"| `{domain}` | {title} | none: monogram \"{label}\" | `#6B6F76` (neutral) | drawn for Summit |")
        open(os.path.join(OUT, domain + ".svg"), "w").write(out)
    readme = f"""# Website logos (Rules page)

One SVG per blocked site, named by its domain (`<domain>.svg`), for every
domain in `Blocklist.siteGroups` (Packages/SummitKit/Sources/SummitCore/Blocklist.swift).
Regenerate with `python3 tools/assets/logos.py` (needs network).

## Format

- `viewBox="0 0 24 24"`.
- **Simple Icons marks** (`data-source="simple-icons"`): one monochrome `<path>`
  with no fill, exactly as published. Draw it in the brand colour from
  `data-color`, or in a single neutral ink to match the notebook (Simple Icons
  marks are designed to be one colour). `data-slug` is the Simple Icons slug.
- **Monograms** (`data-source="monogram"`): the brand has no mark in Simple
  Icons (removed at the brand owner's request, or never added). A neutral
  rounded tile (`class="tile"`, fill `#6B6F76`) with a stroked white letter
  (`class="glyph"`). These are not the brands' logos, only a placeholder
  initial; the UI should show the site's name next to them.

## Licence

Simple Icons (https://github.com/simple-icons/simple-icons) releases its SVGs
under CC0 1.0 (public domain dedication). The marks themselves remain
trademarks of their owners; Simple Icons' legal disclaimer applies (use them
to refer to the brand, not to imply endorsement). Monograms are drawn for
Summit.

| Domain | Site | Simple Icons slug | Colour | Source |
|---|---|---|---|---|
""" + "\n".join(rows) + "\n"
    open(os.path.join(OUT, "README.md"), "w").write(readme)
    print(len(rows), "logos;", sum(1 for r in rows if "monogram" in r), "monograms")


if __name__ == "__main__":
    main()
