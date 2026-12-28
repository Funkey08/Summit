# CLAUDE.md

Guidance for AI coding agents (and humans) working in this repository. Keep it
current: when a decision, command or gotcha changes, update this file in the
same commit.

## What Summit is

A native macOS app (SwiftUI, `app/`) with a Safari Web Extension inside it
(`extension/`). It blocks distracting websites and apps during focus sessions.
Decisions for the native app live in `docs/macos-app.md`. Each session is a climb up a real mountain along its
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
app/                  the Mac app: XcodeGen spec project.yml -> generated Summit.xcodeproj
  Summit/             app sources by feature: App/ (entry, AppModel, ClimbController,
                      persistence, fonts), Root/ (tabs, top bar), Plan/Expedition, Atlas,
                      Permit, Climb (climb, summit, trail-closed), Sketch, Logbook, Rules,
                      Settings, Shared/ (Design system, Scene/SceneHost, Flags, Sites),
                      Debug/ (snapshot mode), Resources/ (asset catalog)
  Extension/          Safari Web Extension target: SafariWebExtensionHandler + Info.plist;
                      its resources are extension/ itself (folder references)
Packages/SummitKit/   Swift package, no UI: SummitCore, SummitBlocking (+ scene renderer)
assets/               scenery/, flags/<CC>.svg, sites/<domain>.svg (bundled by the app)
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

# generate the Xcode project after editing app/project.yml or adding/removing files
# (brew install xcodegen; the .xcodeproj is generated, never edit it by hand)
app/generate.sh      # wraps xcodegen; never run plain `xcodegen generate` (see the script header)

# build the Mac app (ad-hoc signed, runs locally). Default DerivedData only.
xcodebuild -project app/Summit.xcodeproj -scheme Summit -configuration Debug \
  CODE_SIGN_IDENTITY=- CODE_SIGNING_REQUIRED=NO build
APP=$(ls -d ~/Library/Developer/Xcode/DerivedData/Summit-*/Build/Products/Debug/Summit.app | head -1)
open "$APP"                                   # or Xcode: Summit scheme, My Mac, Cmd-R

# render every screen to PNGs at 1280x820 and quit (Debug builds; in-memory sample data,
# no blocking, no window). SUMMIT_SNAPSHOT_ONLY=01,04 limits it to some screens (prefix match);
# SUMMIT_SNAPSHOT_SIZE=1100x720 renders another window size (1100x720 is the window minimum).
# 07b the permit's tag half torn (hinged at the tear), 16-18 Expedition set-off time/season, 19/20 Atlas at 45 and 90 min (writes
# atlas-label-check.txt: label frames must not move), 21 poster, 22/23 Sketch postcard + notebook,
# 24-26 climb/summit/permit in a chosen look, 27-29 live changes in one view (sketch village toggle,
# look crossfade, Atlas time change -> atlas-label-check-live.txt). It also prints and writes
# persistence-check.txt (look keys survive a JSON round trip) and scene build timings.
"$APP/Contents/MacOS/Summit" --snapshot ~/.hermes/cache/scratch/summit-snapshots

# comparison builds (overnight runs): a branch's app in demo mode, side by side with others. Demo mode (bundle id
# com.summit.compare.<label>, or `--demo <label>` on a Debug build) keeps its own state file under
# ~/Library/Application Support/Summit Demo/<label>/, never blocks and never touches the helper.
tools/overnight/build_app.sh <worktree> <label> <out-dir>
tools/overnight/render.sh <worktree> <out-dir> [peaks|all] [hours]   # a branch's scenes, app crops + full frames
python3 tools/overnight/morning.py <night-dir>                        # the morning review page
# pixel look (SummitPixelTheme, docs/pixel-engine.md: indexed 320x205 canvas, keyframe palettes, x4 nearest
# neighbour, frame clock, colour cycling; not wired into the app yet). Stills, then a loop as MP4 + GIF:
summit-scene-snap --pixel --peaks fuji --hours 12,21 --out DIR          # --direction craft: CraftFujiScene (Fuji only)
summit-scene-snap --pixel-frames 96 --fps 12 --peaks fuji --hours 12 --out DIR && tools/overnight/pixel_anim.sh DIR/fuji-h12.00-frames OUT/fuji-loop 12
python3 tools/overnight/audit_assets.py .                             # asset reuse between peaks
```

## Architecture decisions

- **Hard stop blocking (v1).** During a session, every site on the blocklist
  (default: every social-media site in `SITE_GROUPS` in core.js; v1 installs
  that still had the old YouTube-only default migrate once) is blocked outright with `declarativeNetRequest` dynamic
  `block` rules covering all resource types, so even an open tab stops
  working. There is no penalty mechanic yet (TODO.md). The stopping screen is
  the Mac app's trail-closed panel (below); inside Safari's tab it is still
  Safari's plain error until the app's climb is shared with the extension.
- **Background owns state.** Pages and the popup send messages
  (`start`, `turnBack`, `getState`) to `background.js`, which writes
  `browser.storage.local` and the block rules. Pages re-render from
  `storage.onChanged`. Time is stored as absolute timestamps (`startedAt`,
  `endsAt`) so a suspended worker never loses the clock; `browser.alarms`
  ends the session. Invariants (tests/background-robustness.test.mjs): every
  handler, alarm and the load-time call run through one lock (`locked()`);
  `reconcile()` runs on every background load, `getState` and tick (finalises a
  due climb, lifts rules with no session, re-applies missing rules and alarms);
  rules go on before a session is stored and come off before it is cleared;
  `readState` drops an invalid session and clamps clock skew; `setBlocklist`
  takes `{add}`/`{remove}` deltas.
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
- **Towns are grown into the land (user's choice, "Grown into the land").**
  Villages and towns are drawn with the composition's `town` element (flat
  block art: fields and lanes first, houses in clusters along them, shared
  roof colours, orchards and big trees in the gaps), never house icons in a
  row; the other hills are balanced with `wood`, `meadows`, `scrub` and
  `grove` in a few greens. The mountains themselves get no texture.
  Vocabulary: `docs/scene-composition.md`; code: `SummitScene/Town.swift`,
  `Art.swift`, drawn by `PosterRenderer.drawArt`. Drawing order: houses after
  their plain's roads and rivers, instances on a town's ground sorted by y among
  the houses, houses a nearer ground would hide left out (see the doc's
  "Drawing order and visibility"). `SUMMIT_DEPTH_AUDIT=out.txt swift test
  --filter DepthAudit` lists things painted over a nearer ground.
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
  accent, the hiker dot (outlined while behind a ridge). Routes that start behind or
  beside the viewpoint are cut to the frame (SummitScene `TrailModel.onFrame`), and the
  hiker waits where the route comes into view, clear of the foreground (`holdIndex`).
  Dashes and the walked line come from one set of runs (`TrailModel.visibleRuns`): the
  walked line is the visible dashes up to the hiker turned solid, never a link across a
  hidden stretch. On sunlit snow the dashes are inked in a cool slate (fading out by night).

## Native app (app/)

- **One app model, one effects object.** `AppModel` (@Observable) holds the
  library, plan (task, minutes, peak), session, logbook, rules and settings and
  persists them to `~/Library/Application Support/Summit/state.json` in the
  extension's storage shapes (`session`, `logbook`, `blocklist`,
  `blocklistVersion`, `settings`, `customMountains`, `celebrate`; plus app-only
  `appBlocklist` and `plan`). `ClimbController` does the side effects: the
  1 s tick, ending at the summit, `AppBlocker` + `TrailClosedOverlay`,
  `BrowserWatcher` (reads the frontmost browser's front tab over Apple Events
  once a second during a climb and lays the same overlay over a blocked site,
  any subdomain or alias included; "Back to work" closes the tab; Safari and the
  Chromium browsers, not Firefox), and `HostsPFWebBlocker` only when the helper
  is installed. `climbDidEnd(session)` stops all of them at once, also on a turn
  back (`AppBlocker.stop()`, `webBlocker.end(climbId:)`), and a new climb always
  replaces the previous plan, never merges with it (helper and AppBlocker alike;
  only growth of the same climb merges). Receipts are checked off the main
  thread and a rejected or unanswered request sets `helperMessage`. `resume()`
  runs from `applicationDidFinishLaunching` (NSApp is nil in App.init), and only
  one Summit instance runs at a time.
- **Website helper 1.1** (`summit-blockd`): requests carry `action` (`block` or
  `end`); outcomes include `replaced` and `ended`. pf tables only Meta's own
  address space (`HelperConstants.pfSafeDomains`); every other site is
  hosts-only, because Google and Akamai addresses also serve Docs, Drive and
  other sites. Idle ticks heal a failed lift, SIGTERM with no plan lifts
  everything, and a plan is capped at acceptedAt + 12 h and cleared if the clock
  jumps back. Bump `HelperConstants.version` with every daemon change: the
  Rules card offers "Update the helper…" when the installed version differs. One view, `Climb/TrailClosedView.swift`, draws the panel for
  apps and sites (design: design/README.md, "Stopping screen"). Snapshots run the model
  with no effects, so they never block anything.
- **Hard stop in the UI too.** During a climb the model refuses removals
  (`Blocklist.mergeDuringClimb`), rule switches show a lock, and growth is sent
  to the blockers (`blocklistDidGrow`).
- **Permit tag** (`Permit/PermitView.swift`): pulling the tag rips the perforation from the end
  you pull away from (down = from the top, up = from the bottom), monotonic like real paper; the tag
  hinges at the tear front (`TagPose`, an animatable GeometryEffect, so the hinge stays exact in
  animations) and is masked at the seam while attached. Once free it follows the pointer and falls
  with the throw. Space and the accessibility action play the same rip from the top.
  The tear is now an option: Settings > "Start a climb by" (`StartGesture`, optional settings key
  `startGesture`, absent = `carabiner`; `SUMMIT_SNAPSHOT_START=tear|carabiner` overrides a run).
- **Carabiner start (default)** (`Permit/CarabinerPermitView.swift`): the same permit card with a
  webbing sling under its right edge and a flat-block carabiner (`CarabinerMark`: offset-D accent
  body, darker spine face, nose notch, alloy gate hinged at the bottom, drawn in a 64x120 space).
  Dragging it toward the sling opens the gate (fully inside the 40 pt snap radius); let go there and it
  snaps over (0.14 s) and the gate shuts with a spring settle (~0.26 s), then `issue()` runs the tear's
  follow-up (stamp, "Ready to go" -> `startClimb`). Released short it springs back. Space/Return and the
  accessibility action "Clip in" play it; Reduce Motion jumps to clipped. Once clipped the sling's
  lower strand is redrawn in front. Snapshots 07c-07f; 06/07/07b force the tear (byte-identical);
  `SUMMIT_SNAPSHOT_CLIPGIF=1` renders `clip-NN` motion frames instead of the normal set.
- **Durations:** 6 categories (`Durations.all`). Clicking a peak never changes
  the time: in the Atlas a peak of another length is only inspected (route
  panel; the map never zooms) and the panel offers "Choose N min" as an explicit action.
- **Look: set-off time and season** (`Shared/Scene/SceneLook.swift`). `TimeOfDay`
  (Real schedule, Dawn, Morning, Afternoon, Evening, Night; set-off hours from the
  sun at the peak's latitude and date) shifts EVERY trail-clock keyframe by one
  offset (`SceneLook.hourShift`), so the climb keeps its length; the season is drawn
  only where `SeasonRule.applies` (|lat| 23.5-66 and biome not glacier/polar/desert;
  sketches always). The plan stores it (`plan.look`), the permit copies it, the
  running climb and each log entry keep it, and the logbook notes it. In the shared
  JSON shapes it only adds two optional keys, `timeOfDay` and `season`, inside the
  `session` object, each `logbook` entry and each saved sketch (`WithLook` /
  `LookFields` in Persistence; JSONEncoder lets two encoders write one object).
- **SceneHost** takes `hourShift`/`season` (or `look:`). Its memo keys on a hash of the
  whole `Mountain` (so every sketch toggle, the village included, rebuilds at once)
  plus the look; a change of content or look crossfades (old scene under, new one
  fading in, driven by a paused-when-idle TimelineView). Hiker progress never fades.
- **Look: Colour Block | Pixel** (Settings > Look; `settings.sceneStyle` in state.json,
  `"colour-block"` or `"pixel"`, an optional key: older files decode as Colour Block).
  RootView (and the trail-closed panel) put it in the environment (`\.sceneStyle`);
  SceneHost draws `PixelSceneView` when it is Pixel AND the bundle has a layer folder for
  the peak (`pixel/<id>-set/`, the pixel set's export, else `pixel/<id>/`; from
  `assets/pixel` as a folder resource; `PixelLayerScene.directory(forPeak:in:)`), else the
  block view, so every peak without pixel art and
  every sketch stays Colour Block. The art (320x205) is drawn at k whole points per art
  pixel, k = ceil(max(W/320, H/205)), nearest-neighbour, bottom-aligned, centred (or held at
  `focusX`) and cropped (k = 4 at 1280x820). A TimelineView ticks at the layer set's fps
  capped at 12, paused when the view is gone, the app is inactive or Reduce Motion is on.
  The route and hiker come from the folder's `trail` item, drawn from the session's progress
  (docs/pixel-layers.md; Rainier has one; hidden where the block look hides its trail).
  Snapshots: `SUMMIT_SNAPSHOT_LOOK=pixel` renders every shot in Pixel;
  `SUMMIT_SNAPSHOT_PEAK=<id>` changes the plan peak (default Fuji).
- **Look: image looks** (Terrain, Golden Age, + any folder with a manifest; other explorations' folders
  live on their branches; `"hidden": true` manifests stay out of Settings):
  `SceneStyle` is a string-backed struct (`.colourBlock`, `.pixel`, else an image look id);
  `SceneStyle.allCases` = Colour Block, Pixel, then `ImageLooks.manifests` (bundled
  `looks/<look>/look.json`, format `summit-looks/1`, docs/looks-format.md), so Track G adds a
  look by adding a folder. SceneHost draws `ImageLookView` when the peak has >= 2 phase images
  (`looks/<look>/<peak>/hHH.MM.jpg`), else Colour Block. Images are the 1280x820 app crop
  (SceneBuilder.viewport at focus 0.66), drawn cover, bottom-aligned, summit held at `focusX`;
  phases on a 24 h ring, each holds until 1.5 h before the next, then crossfades
  (`ImageLooks.blend`). Looks with `"projection": true` (terrain, silhouette) get the route,
  walked line and hiker drawn over them from the scene builder's `TrailModel` at the images' own
  crop (1280x820, focus 0.66: same visible runs, `routeFrom` cuts and walk pacing as Colour
  Block); golden-age (hand-composed) gets none. Re-import a
  method's renders with `python3 tools/looks/import_renders.py <renders dir> <look>` (JPEG q89
  4:4:4, ~70 KB each). Snapshots: `SUMMIT_SNAPSHOT_LOOK=<id>` (also `colourblock`,
  `goldenage`), `SUMMIT_SNAPSHOT_HOUR=<h>` (with `--snapshot` only) shifts every scene to
  in-game hour h.
- **Look: layered, animated picture looks** (`summit-looks/2`, docs/looks-format.md): a peak folder with
  `layers.json` is played by `LayeredLookView` (Shared/Scene) instead of its stills: still layers + sprites
  (drift, bob, breathe, frames, path, twinkle) drawn in one Canvas per phase from `LookMaths.draws`
  (SummitCore `LayeredLook.swift`, tested equal to tools/looks/layers.py's preview maths), the route and hiker
  at the `route` slot, phases crossfaded on the v1 ring. Only the phases on screen stay decoded (<= 2). Motion
  ticks at <= 30 fps, pauses off screen / inactive / all windows occluded (`AppVisibility`), still with Reduce
  Motion. UI ink and title keep-outs still read the flattened stills the exporter writes. Author with
  `tools/looks/layers.py` (`LookExport`, `validate`, `preview_gif`); `"hidden": true` in look.json keeps a look
  (the `demo-motion` Fuji) out of Settings. `SUMMIT_SNAPSHOT_FRAMES=n,fps` writes n climb-screen frames at
  t = i / fps into `<snapshot dir>/frames/` (+ frame-times.txt).
- **Atlas:** labels are placed once per map size for all peaks (`AtlasLayoutCache`,
  highest peaks first) and never move; a time or selection change only animates
  marker size and colour (`AtlasMarkers`, one animatable value). Land dots are one
  cached path in an `Equatable` layer; labels are plain text views at fixed spots.
  Clicking a peak or label selects/inspects it without zooming. The route panel's
  scene card opens the poster (`Atlas/PosterView.swift`, `model.poster`): a large
  `Postcard` over everything, the art growing out of the card by matched geometry
  on a `ScaledScene` (rendered once at the final size, only scaled), with the
  look controls; click, close button or Esc puts it away.
- **Sketch:** the preview is a `Postcard` (paper mat, travel-poster title, caption,
  stamp and postmark) on the kraft desk; Surprise me sits with the season choice
  (Any/Spring/Summer/Autumn/Winter; with a season chosen only suitable landscapes
  are drawn, with Any a fitting season is drawn) on a paper strip under it. The
  form is a ruled `NotebookPage`: `RuledColumn` puts every row on whole rules
  (30 pt), so labels and pills sit on the lines.
- **Placeholders behind one file each:** scenes go through
  `Shared/Scene/SceneHost.swift` (swap in SummitScene's `ClimbSceneView` there),
  flags through `Shared/Flags/FlagView.swift` (assets/flags/<CC>.svg via
  NSImage, which renders SVG natively), site logos through
  `Shared/Sites/SiteLogoView.swift` (assets/sites/<domain>.svg, else a monogram).
- **Not sandboxed (app target only):** AppBlocker watches other apps and the
  helper inbox is in /Library/Application Support/SummitBlock. Hardened runtime
  needs `com.apple.security.automation.apple-events` (`Summit/Summit.entitlements`)
  plus `NSAppleEventsUsageDescription` for BrowserWatcher; macOS asks once per
  browser, and a refusal sets `helperMessage` and skips that browser for the climb. The Safari
  extension target stays sandboxed. A script phase builds `summit-blockd` from
  the package into `Summit.app/Contents/Helpers` (ad-hoc signed) for
  Rules/Settings > "Install the helper…" (one admin prompt; never run it from
  an agent).
- **Type:** Avenir Next everywhere (`Typo.body`), Avenir Next Condensed for
  names and readouts (`Typo.display`); Caveat (`Typo.hand`, registered from the
  bundled WOFF2 at launch) only in Logbook views.

## Gotchas

- The extension target references `extension/` directly (app/project.yml):
  `popup/`, `lib/`, `data/`, `pages/` and `icons/` are folder references, so
  new files inside them ship automatically. A new top-level file or folder must
  be added to the extension target in project.yml. `dev/` is deliberately not
  shipped. The app target bundles `extension/data` as `data`, and
  `assets/scenery`, `assets/flags`, `assets/sites` as folder references.
- New Swift files need `app/generate.sh` before they compile. It wraps
  XcodeGen for two reasons. (1) OneDrive "bounces" a project folder that is
  deleted and recreated under the same name ("Summit 2.xcodeproj"); the script
  generates a twin and copies files into the existing project in place. If a
  bounce still happens, rename "Summit 2.xcodeproj" back (never delete and
  regenerate). (2) XcodeGen adds a plain folder reference to local packages;
  the Xcode app (not xcodebuild) then refuses to open Packages/SummitKit as a
  package ("already open as a Folder") and shows "Missing package product
  'SummitCore'". The script deletes that folder reference. A successful
  xcodebuild does not prove the Xcode app can open the project: check
  `log show --last 5m --predicate 'process == "Xcode"' | grep "Failed to load container"`.
  Transient `*.fetch` files from editors are excluded in project.yml; if a build
  copies one, regenerate.
- SwiftUI `Shape`/`Layout` types need `nonisolated` in the app target
  (default MainActor isolation, Swift 6); so do `Equatable` views used with
  `.equatable()` and static constants read inside `onGeometryChange` closures.
- SummitPosterTheme's `RendererHolder` caches its renderer by peak id, hour,
  progress, season and size only, not by scene content: a new SceneModel for the
  same sketch id (village toggled) would draw stale. SceneHost gives the
  `MountainSceneView` a new `.id` per content hash to force a fresh renderer.
- Snapshot captures (`cacheDisplay`) show the end state of SwiftUI opacity
  animations, not a mid-fade frame; check crossfades with the memo test the
  snapshot runner prints ("crossfade: ...").
- Snapshot mode uses `NSHostingView.cacheDisplay` in an off-screen window;
  `Slider(step:)` draws its tick marks, so round in the binding instead.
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
