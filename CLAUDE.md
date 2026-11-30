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
    scene.js          Colour Block canvas renderer (palette.js = time-of-day inks,
                      landscape.js = trees, towns, trains, flags...)
    *.js              other ES modules for pages: sky, procedural generator, logbook, stamps...
    tokens.css        design tokens + the bundled handwriting face (fonts/caveat.woff2, OFL)
  popup/              toolbar popover (a pocket notebook entry)
  pages/summit.html   full-tab app, a field notebook: today's entry, trail map, sketchbook,
                      logbook, rules; the climb and summit are the live scene
  data/               catalog.json, mountains/<id>.json, landscapes.json, world-dots.json
  dev/                harness pages for visual checks (not linked from the UI);
                      dev/landscapes.html is the scenery contact sheet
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
# Mock states outside Safari (lib/app-state.js): ?mock=climbing&p=0.6&mountain=<id>&task=..., ?mock=summit,
# ?logbook=1; add &static to disable transitions. Routes: #climb (today's entry, or the climb
# while one runs), #map, #custom, #logbook, #settings, #summit.
# Scenery contact sheet: dev/landscapes.html?peaks=fuji,custom:alpine:1:0&hours=2,6,12,19&p=0.4&cols=4

# build the Mac app (ad-hoc signed, runs locally)
xcodebuild -project app/Summit/Summit.xcodeproj -scheme Summit -configuration Debug \
  CODE_SIGN_IDENTITY=- CODE_SIGNING_REQUIRED=NO build
```

## Architecture decisions

- **Hard stop blocking (v1).** During a session, every site on the blocklist
  (default: every social-media site in `SITE_GROUPS` in core.js; v1 installs
  that still had the old YouTube-only default migrate once) is blocked outright with `declarativeNetRequest` dynamic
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
  notebook postcard, route card, sketchbook) on a canvas from the schema in
  `docs/mountain-schema.md`. Real peaks and custom mountains differ only in
  where the JSON comes from. Static layers (sky, far ranges, peak and near
  ground, foreground) are cached in offscreen canvases and redrawn only when
  the in-game light changes (every 3 game minutes) or the size changes; one
  shared rAF loop (15 fps, 12 in compact scenes, paused when hidden) draws the
  moving things on top.
- **Landscapes are hand-placed, per real view.** `data/landscapes.json` lists
  what is really in front of each peak (towns, forests by species, trains,
  boats, prayer flags) in frame units; `lib/app-state.js` merges it into the
  mountain as `m.landscape`. Custom mountains get one from their biome
  (`defaultLandscape` in landscape.js). Check a new peak's entry on the
  contact sheet at four times of day.
- **The task lives on the climb.** Today's entry asks what the climb is for;
  the session and its logbook entry carry `task` (cleaned by `cleanTask`).
- **In-game time, not wall-clock time.** The sky follows the trail's `clock`
  keyframes and a solar-position model for the peak's latitude and typical
  climbing date. `lib/palette.js` picks poster keyframes (night, blue hour,
  dawn/dusk, golden hour, day) by the sun's elevation: dark-to-dark and
  blue-to-blue changes blend in OKLab, warm-to-cool changes switch ink by ink
  (sky first, ground last) so nothing turns beige.
- **Real shapes.** Skylines are ray-cast offline from real viewpoints. Global
  30-90 m elevation data flattens needle peaks, so the pipeline uses national
  lidar (swissALTI3D, USGS 3DEP) where available and otherwise lifts the
  summit to its surveyed height. Elevation data never ships in the app.
- **Signing.** No Apple ID is configured in Xcode yet, so builds are ad-hoc
  signed. Safari then requires "Allow unsigned extensions" (Safari >
  Settings > Developer), which
  resets every time Safari launches. Signing with a free Apple ID team fixes
  that; App Store distribution needs the paid programme.

## Conventions

- Conventional commits (`feat(scope):`, `fix:`, `docs:`, `test:`, `chore:`,
  `refactor:`), one logical change per commit. Scopes in use: `extension`,
  `scene`, `custom`, `picker`, `popup`, `logbook`, `settings`, `data`, `app`.
- Commit identity is set per repo (name + GitHub no-reply email). Do not
  change it.
- Plain modern JS with JSDoc where types help. No frameworks, no bundler, no
  remote code or fonts (MV3 forbids remote code). The one bundled font is
  Caveat (SIL OFL), subset to Latin in `lib/fonts/`; everything else uses
  system fonts.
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
- **The app is a field notebook (user's choice).** Today's entry holds the
  whole climb: task, circled time, peak, altitude, climb, in-game times, the
  real camps along the way and the trail profile. "Back to the map" turns back
  one page to the trail map, whose scale bar is the timer and marks the peaks
  that fit. Index tabs down the notebook's edge: Today, Map, Sketch, Logbook,
  Rules. During a climb the scene is full screen with a paper trail card.
- Type: Avenir Next Condensed for printed labels and the altitude readout;
  Avenir Next for body; Caveat (`--font-hand`, "Summit Hand") for everything
  written in the notebook, in pen blue `#27457a`.
- Paper `#f8f1e4` on a kraft desk `#c9b28e`, print `#2b2f3a`, pencil
  `#6a645c`, accent `#ff6b3d` (walked trail, hiker, circles, stamps). Paper
  shadows are offset with no blur.
- Signature components: circled choices, hand-drawn ticks, taped postcards,
  the ink stamp on Begin, the dashed trail whose walked part turns solid
  accent, the hiker dot (outlined while behind a ridge).

## Gotchas

- `xcrun safari-web-extension-converter` was run without `--copy-resources`,
  so the Xcode project (Xcode 27's JSON `project.xcproj`) references
  `extension/` directly: `popup/`, `lib/`, `data/`, `pages/` and `icons/` are
  folder references, so new files inside them ship automatically. A new
  top-level file or folder must be added to the extension target's resources
  by hand. `dev/` is deliberately not shipped.
- After a rebuild, Safari keeps running the extension it loaded at launch,
  even if the extension is toggled off and on. Quit Safari fully (Cmd-Q),
  reopen it, tick Safari > Settings > Developer > "Allow unsigned
  extensions" again, and close any old Summit tabs.
- Every build registers its copy of the app with macOS, and all builds share
  one bundle ID and version, so Safari may load any of them. Build only into
  Xcode's default DerivedData; never `xcodebuild -derivedDataPath` into a
  scratch folder. If Safari shows stale code, list the copies with
  `lsregister -dump | grep -E "^path:.*Summit"` (lsregister lives in
  CoreServices.framework/.../LaunchServices.framework/Support), then remove
  the extras with `pluginkit -r <appex>`, `lsregister -u <app>` and delete
  them.
- WebKit caches aggressively. Use `tools/devserver.py` (it sends no-store)
  for snapshots; a plain `python3 -m http.server` can serve stale CSS.
- Safari toolbar icons are drawn as template images (alpha only).
- `uv run --with ...` provides numpy/pillow; the system Python 3.9 has neither.
