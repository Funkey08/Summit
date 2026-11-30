# Country flags

One flat SVG per country code used in `extension/data/catalog.json`:
`<countryCode>.svg`. Regenerate with `python3 tools/assets/flags.py`.

## Format

- `viewBox="0 0 W H"` in the flag's real aspect ratio (`data-ratio`, height:width).
- Only `<path fill="#RRGGBB" d="..."/>` elements, painted in document order,
  with absolute `M L C Z` data: no strokes, transforms, `<use>`, clips or text,
  so any renderer can draw them. Show them as clean rectangles (a hairline
  border in the UI is fine; no gloss, no waving).
- Nepal is the one non-rectangular flag; its viewBox is the pennants' bounding
  box and the rest is transparent.

## Sources

Simple flags are constructed here from their official specifications. Emblem
drawings for AQ, GE, HK, IR, LK, PK and UG are flattened from the
public-domain drawings on Wikimedia Commons (`Flag_of_<Country>.svg`); KE, KR,
NP and CA take their geometry from the same files. Emblems marked below are
simplified to flat shapes.

| Code | Country | Ratio | Notes / simplifications |
|---|---|---|---|
| AQ | Antarctica | 2:3 | No official flag: Graham Bartram's 'Antarctica' design (the most widely used), from the Wikimedia Commons drawing; the map outline is kept as drawn. |
| AR | Argentina | 5:8 | Sun of May simplified: 16 straight and 16 wavy rays around a plain disc, no face or brown outline. |
| AU | Australia | 1:2 |  |
| BO | Bolivia | 15:22 | Civil flag (no coat of arms), which is the official everyday flag. |
| CA | Canada | 1:2 |  |
| CH | Switzerland | 1:1 |  |
| CL | Chile | 2:3 |  |
| CN | China | 2:3 |  |
| EC | Ecuador | 2:3 | Coat of arms simplified to flat shapes: the condor, the draped flags, an oval with sky, Chimborazo and the sun; the ship, zodiac band, fasces and laurel are left out. |
| EG | Egypt | 2:3 | Eagle of Saladin simplified to one flat gold shape (wings, head, shield and the cartouche), without the inscription. |
| ES | Spain | 2:3 | Civil flag: the red-yellow-red bicolour without the coat of arms (an official form for civil use). |
| FR | France | 2:3 |  |
| GB | United Kingdom | 1:2 |  |
| GE | Georgia | 2:3 | Bolnur-katskhuri crosses as in the Wikimedia drawing. |
| HK | Hong Kong | 2:3 |  |
| ID | Indonesia | 2:3 |  |
| IR | Iran | 4:7 | Emblem and the 22 Kufic 'Allahu akbar' motifs as in the Wikimedia drawing (motif strokes turned into flat bars). |
| JP | Japan | 2:3 |  |
| KE | Kenya | 2:3 | Shield and spears flat, from the Wikimedia drawing; the spears' thin black outline is a solid black under-shape. |
| KR | South Korea | 2:3 |  |
| LK | Sri Lanka | 1:2 | Lion and bo leaves as flat gold shapes (the black outlines and the lion's inner detail are dropped). |
| MA | Morocco | 2:3 |  |
| MX | Mexico | 4:7 | Coat of arms simplified: a flat eagle on a prickly pear over the lake, with the snake and a plain wreath. |
| MY | Malaysia | 1:2 |  |
| NP | Nepal | non-rectangular (about 1:1.22) | Built from the constitutional construction (as in the Wikimedia drawing); the blue border is a solid shape behind the crimson pennants. The SVG background outside the pennants is transparent. |
| NZ | New Zealand | 1:2 |  |
| PE | Peru | 2:3 | Civil flag (no coat of arms), the official form for civil use. |
| PK | Pakistan | 2:3 |  |
| RU | Russia | 2:3 |  |
| TR | Turkey | 2:3 |  |
| TZ | Tanzania | 2:3 |  |
| UG | Uganda | 2:3 | Grey crowned crane from the Wikimedia drawing, flattened (fills only, no outline strokes). |
| US | United States | 10:19 |  |
| ZA | South Africa | 2:3 |  |
