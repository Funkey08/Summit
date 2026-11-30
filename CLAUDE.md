# CLAUDE.md

Guidance for AI coding agents (and humans) working in this repository. Keep it
current: when a decision, command or gotcha changes, update this file in the
same commit.

## What Summit is

A Safari Web Extension wrapped in a macOS app. It blocks distracting websites
during focus sessions. Each session is a climb up a real mountain along its
real trail: the hiker moves, the altitude rises and the in-game sky moves
through the hours of the real climb (Fuji's overnight push to a sunrise
summit, for example). Finished climbs are stamped into a summit logbook.

Audience: the general public (the feel of Forest, Opal, FocusFlight). Visual
quality is a first-class requirement, not polish for later.

## Repository layout

```
extension/            Safari Web Extension (Manifest V3), plain JS, no bundler
  manifest.json
  background.js       service worker: session state, block rules, alarms, badge
  lib/                shared code for extension pages
    core.js           pure logic usable from the worker (importScripts), pages and Node tests
    *.js              ES modules for pages: scene renderer, sky, procedural generator, etc.
    tokens.css        design tokens
  popup/              toolbar popover
  pages/summit.html   full-tab app: climb view, mountain picker, custom builder, logbook, settings
  data/               catalog.json, mountains/<id>.json, world-dots.json
  dev/                demo/harness pages for visual checks (not linked from the UI)
app/                  Xcode project made by safari-web-extension-converter (references extension/)
tools/mountains/      offline Python pipeline that builds data/mountains from elevation data + OSM
tests/                Node unit tests (node:test) for pure logic
docs/                 mountain-schema.md is the contract between the pipeline, the procedural
                      generator and the renderer
spikes/               feasibility experiments with verdicts
TODO.md               deferred work
```

## Commands

```bash
# unit tests (Node 22+; Hermes ships Node in ~/.hermes/tools)
node --test tests/

# rebuild mountain data (first run needs network; caches ~1 GB in ~/Library/Caches/Summit,
# outside the OneDrive-synced repo). Debug helpers: debug_route.py, probe_view.py, view_search.py
cd tools/mountains && uv run --with numpy --with pillow --with tifffile --with imagecodecs --with pyproj python build.py [ids...]
python3 validate.py     # stdlib only; exits 1 on any schema or summit-height violation

# rebuild the design concept boards in design/concepts/
python3 design/concepts/build_board.py

# visual check of any page in the Safari engine with macOS fonts.
# Pages use ES modules and fetch(), which WebKit blocks on file://, so serve extension/ first.
python3 tools/devserver.py 8766 extension &        # no-cache static server
~/.hermes/cache/webkit_snapshot "http://127.0.0.1:8766/pages/summit.html?mock=climbing&p=0.4&static" out.png 1280 820 5
#   (build it once: swiftc -O <claude-design skill>/scripts/webkit_snapshot.swift -o ~/.hermes/cache/webkit_snapshot)
# Mock states outside Safari (lib/app-state.js): ?mock=climbing&p=0.6, ?mock=summit, ?logbook=1;
# add &static to disable transitions. Routes: #climb, #custom, #logbook, #settings, #summit.

# build the Mac app (ad-hoc signed, runs locally)
xcodebuild -project app/Summit/Summit.xcodeproj -scheme Summit -configuration Debug \
  CODE_SIGN_IDENTITY=- CODE_SIGNING_REQUIRED=NO build
```

## Architecture decisions

- **Hard stop blocking (v1).** During a session, every site on the blocklist
  (default: YouTube) is blocked outright with `declarativeNetRequest` dynamic
  `block` rules covering all resource types, so even an open tab stops
  working. There is no penalty mechanic and no themed stopping screen yet;
  both are in TODO.md.
- **Background owns state.** Pages and the popup send messages
  (`start`, `turnBack`, `getState`) to `background.js`, which writes
  `browser.storage.local` and the block rules. Pages re-render from
  `storage.onChanged`. Time is stored as absolute timestamps (`startedAt`,
  `endsAt`) so a suspended worker never loses the clock; `browser.alarms`
  ends the session, and every wake-up reconciles (`finalizeIfDue`).
- **Background page in Safari, worker elsewhere.** The manifest lists both
  `background.scripts` (`lib/core.js`, then `background.js`) and
  `background.service_worker`. Safari uses the scripts form, a non-persistent
  background page, because MV3 service workers have been reported not to
  start in recent Safari builds; other browsers use the worker, which pulls
  `lib/core.js` in with `importScripts`. `background.js` is a classic script
  either way, and pages use `<script type="module">`.
- **One renderer.** `lib/scene.js` draws every landscape (popup, climb view,
  picker preview, custom builder) from the schema in `docs/mountain-schema.md`.
  Real peaks and custom mountains differ only in where the JSON comes from.
- **In-game time, not wall-clock time.** The sky follows the trail's `clock`
  keyframes and a solar-position model for the peak's latitude and typical
  climbing date. Sky colours derive from the sun's elevation.
- **Real shapes.** Skylines are ray-cast offline from real viewpoints. Global
  30-90 m elevation data flattens needle peaks, so the pipeline uses national
  lidar (swissALTI3D, USGS 3DEP) where available and otherwise lifts the
  summit to its surveyed height. Elevation data never ships in the app.
- **Signing.** No Apple ID is configured in Xcode yet, so builds are ad-hoc
  signed. Safari then requires Develop > Allow Unsigned Extensions, which
  resets every time Safari launches. Signing with a free Apple ID team fixes
  that; App Store distribution needs the paid programme.

## Conventions

- Conventional commits (`feat(scope):`, `fix:`, `docs:`, `test:`, `chore:`,
  `refactor:`), one logical change per commit. Scopes in use: `extension`,
  `scene`, `custom`, `picker`, `popup`, `logbook`, `settings`, `data`, `app`.
- Commit identity is set per repo (name + GitHub no-reply email). Do not
  change it.
- Plain modern JS with JSDoc where types help. No frameworks, no bundler, no
  remote code or fonts (MV3 forbids remote code; system fonts are used on
  purpose).
- Respect `prefers-reduced-motion` for every animation.
- Visual changes are verified with `webkit_snapshot` at a wide and a narrow
  size before they are called done.

## Design system

Tokens live in `extension/lib/tokens.css`. Design decisions and the concept
boards they came from are recorded in `design/README.md`; read it before any
visual work.

- **Scenery style: Colour Block** (user's choice). Crisp edges only: no blur
  filters, soft glows or smooth terrain gradients. Few flat colours per time
  of day (warm mid-century poster palettes), RDP-simplified real silhouettes
  (tighter on the main peak), one shadow face and a flat snow cap on the main
  peak, flat water with a simplified mirrored peak, crisp moving details
  (flat drifting clouds, angular birds, snow plume, stars, grass, headlamp).
  Reference implementation: `ColorBlock` in
  `design/concepts/scenery-v3-blocks.part.js`. Pixel · Lakeside is the
  runner-up, parked in TODO.md.
- **Selection screen: paper map or field notebook.** The task to get done,
  the session time, the mountain, its altitude and trail, and the in-game
  set-off and summit times all sit inside one notebook or map entry, in the
  same flat palette.
- Type: Avenir Next Condensed for labels, altitude numerals (tabular figures)
  and tickets; Avenir Next for body; a handwriting face (Bradley Hand, then
  Noteworthy) for the logbook and for user-written notebook entries.
- Ink `#1f3446`, muted `#4c6a82`, paper `#fffaf2`, accent `#ff6b3d` (walked
  trail, hiker, flags, primary buttons).
- Signature components: the large condensed altitude readout with a small
  "m"; the dashed trail whose walked part turns solid accent; the hiker dot.

## Gotchas

- `xcrun safari-web-extension-converter` was run without `--copy-resources`,
  so the Xcode project (Xcode 27's JSON `project.xcproj`) references
  `extension/` directly: `popup/`, `lib/`, `data/`, `pages/` and `icons/` are
  folder references, so new files inside them ship automatically. A new
  top-level file or folder must be added to the extension target's resources
  by hand. `dev/` is deliberately not shipped.
- WebKit caches aggressively. Use `tools/devserver.py` (it sends no-store)
  for snapshots; a plain `python3 -m http.server` can serve stale CSS.
- Safari toolbar icons are drawn as template images (alpha only).
- `uv run --with ...` provides numpy/pillow; the system Python 3.9 has neither.
