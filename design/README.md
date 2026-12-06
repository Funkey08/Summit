# Design decisions

Concept boards live in `design/concepts/` and are rebuilt with
`python3 design/concepts/build_board.py` (they inline real mountain data, so
open the built `.html` files directly). This file records what the user chose
and why, so later work starts from the decision, not the boards.

## Scenery style: Colour Block (chosen)

Picked from `scenery-v3-blocks.html` ("Colour block" card, `ColorBlock` in
`scenery-v3-blocks.part.js`). Every scene in the app moves to this style.

- **Crisp edges only.** No blur filters, no soft glows, no smooth gradients on
  terrain. Edges are hard; depth comes from flat colour steps, not haze
  filters.
- **Minimalist yet cozy.** A handful of flat colours per time of day (warm,
  slightly muted, mid-century travel-poster palettes), simplified
  silhouettes (Ramer-Douglas-Peucker on the real ridges, tighter on the main
  peak so its true shape survives), one shadow face on the main peak, and a
  flat snow cap with its own shadow face.
- **Water** is a flat colour with a simplified mirrored silhouette of the
  main peak, cut by a few horizontal lines, plus short light bars under the
  sun or moon.
- **Motion** stays, drawn crisply: flat cloud shapes that drift, angular
  V-shaped birds, a snow plume off snowy summits, stars and an occasional
  shooting star at night, swaying grass, and the hiker's headlamp at night.
- **Typography touch:** the peak name in condensed capitals in a corner, like
  a travel poster.
- **Runner-up:** Pixel · Lakeside (`scenery-v2.html`), recorded in TODO.md as
  a possible later theme.

## Selection screen: field notebook (chosen, built)

The screen where a climb is planned should feel like a paper map or a field
notebook. Everything about the climb lives inside one notebook or map entry:

- the **task** the user wants to get done during the climb (new field),
- the **time** (session length),
- the **mountain**, its **altitude** and trail,
- the in-game set-off and summit times.

It must match the Colour Block scenery (same flat palettes, crisp edges).
Concepts: `selection-v1.html` (field notebook, trail map, climbing permit,
planner page), built from `selection-v1.template.html` and `selection-v1.part.js`,
which reuse the Colour Block renderer. URL params: `?peak=<id>&task=<text>`.

The user picked the **Field notebook**, with the **Trail map** one page back
("Back to the map"): a time scale bar as the timer that marks the peaks that
fit. Built in `extension/pages/` and the popup. The handwriting is Caveat,
chosen from a specimen of twelve open-licence hands for reading like a real
fineliner with clear numerals (Kalam was the runner-up).

## Landscapes (asked for with the notebook)

Each real view gets the details that are really there: towns and cities,
the right tree species, hills, trains, boats and flags (see
`docs/mountain-schema.md`, "Landscapes"). Every scene is checked on
`extension/dev/landscapes.html` at night, dawn, midday and dusk.

## Stopping screen: Trail closed, refined (chosen, built)

Picked from `stopping-v1.html` ("Trail closed, refined"), with one change from
the user: the headline "This trail is closed." is set large (Avenir Next
Condensed, 72 pt), above "<Site or app> waits at the trailhead." The panel is
dark ink with the live climb scene in a rounded card, the site's mark (or the
app's icon) with an accent lock, the current altitude, the trail bar, time left
and the summit height, and one "Back to work" button.

One screen for every block: `app/Summit/Climb/TrailClosedView.swift` covers a
blocked app (AppBlocker hides it) and a browser whose front tab is a blocked
site (`BrowserWatcher` reads the front tab of Safari and the Chromium browsers
over Apple Events; "Back to work" closes that tab). Firefox has no scriptable
tabs, so it only gets the helper's block. Runners-up on the board: Off-route
stamp, Trail sign, The view ahead (a candidate for the summit screen).
