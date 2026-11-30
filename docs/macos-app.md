# Summit for macOS: the native app

Summit is now a native macOS app. The Safari extension (`extension/`) becomes
one part of it: it enforces blocking inside Safari and shows a small status
popup. The web-era app is preserved on the `safari-extension-v1` branch and the
`v1-safari-extension` tag.

## User decisions (2026-11-30)

- Native app first; it takes precedence over the Safari extension.
- Scenes drawn natively, and they must look natural, human-made and cozy:
  designed assets, real variety, no copy-paste rows, no hard geometry. Each
  place gets its real plants and buildings (no evergreens around Lake
  Kawaguchi; prayer flags that hang at different angles and move; villages
  that are not blocks).
- Both menus: **Expedition** (scene first, one paper card holds the plan,
  peaks of the chosen time as chips) and **Atlas** (map first, time scale,
  route panel).
- Begin a climb by **tearing the permit tag**, then a **Ready to go** button.
- Block other browsers and distracting apps, not only Safari.
- Target the latest macOS (27).
- Map: every peak and label inside the map, peaks of the chosen time larger,
  leader lines so labels never overlap, animated time choice. No "N climbs on
  M continents" line. (Clicking a peak no longer zooms: see the second round below.)
- Sketch: tidy layout, animated controls, a distinctive Surprise control in a
  better place, villages and trees standing on the ground.
- Flags: clean rectangular flat-colour flag assets, no emoji.
- Type: a regular typeface everywhere; handwriting only in the logbook.
- Rules: a logo for every website.
- Tab changes animate between notebook, map, logbook, rulebook and settings;
  every interaction animates, but briefly and practically.
- Map and data credits move to Settings > Legal, behind a button.

## User decisions, second round (2026-11-30)

- **Sketch looks like a postcard on a desk with a notebook.** The preview is a
  postcard (paper border, the name set like a travel poster, a caption with
  height, shape, time and season, a stamp and postmark); the controls sit on a
  ruled notebook page (regular typeface; handwriting stays in the logbook).
- **Seasonal Surprise:** a season choice (Any, Spring, Summer, Autumn, Winter)
  sets the preview's season and limits Surprise me to landscapes that suit it.
- **Map:** smooth, with labels that never move when the time changes (placed
  once for all peaks; only marker size and colour change). Clicking a peak or a
  label selects it and fills the route panel without zooming. Clicking the
  route panel's scene card opens a large poster of the mountain's art.
- **Time of day and season for real peaks:** on the Expedition card and in the
  poster, a set-off choice (Real schedule by default, or Dawn, Morning,
  Afternoon, Evening, Night) and a season choice shown only where seasons
  visibly change the view (temperate latitudes, not tropical, polar, desert or
  glacier views). The scene previews it at once with a crossfade; it is stored
  with the plan, shifts the climb's in-game clock, dresses the climb and summit
  scenes and is noted in the logbook.
- The "village below" toggle (and every other Sketch control) must redraw the
  preview at once.

## Blocking (decided 2026-11-30)

Apple's Screen Time blocking (ManagedSettingsStore, AuthorizationCenter, the
shield) is unavailable to Mac apps; it exists on iPhone and iPad only. So:

1. **Apps (now).** SummitBlocking watches app launches and activations
   (NSWorkspace). A blocked app is hidden and the **trail-closed screen**
   covers it: the hiker on the trail, the time left, and a way back to work.
   No special permissions or signing needed.
2. **Websites in every browser (now).** A small root helper, installed once
   with the administrator password (the approach SelfControl uses), blocks
   the climb's domains for the whole Mac through `/etc/hosts` and a `pf`
   anchor, and lifts them itself when the climb's end time passes, even if
   Summit has quit. During a climb it accepts only additions, never removals,
   so the hard stop holds. The Safari extension keeps its own rules too.
3. **Later: a Network Extension content filter.** The clean, sanctioned way to
   filter websites system-wide, and the route to sharing the app or the App
   Store. It needs the paid Apple Developer Program. When the user joins,
   replace option 2's helper with an `NEFilterDataProvider` system extension
   behind the same SummitBlocking protocol (see TODO.md).

## Architecture

```
app/                     Xcode project: the Mac app, the Safari extension target
Packages/SummitKit/      Swift package, no UI
  SummitCore             models (mountain schema, catalog, landscapes), session
                         engine (progress, trail position, in-game clock, camps),
                         solar position, durations, blocklist rules, logbook,
                         custom-mountain generator and names. Ported from
                         extension/lib with golden tests against the JS.
  SummitScene            renderer-agnostic scene description (sky phase, sun,
                         layers, trail state, placed features) and the asset
                         library loader. A theme (Poster now, Pixel later)
                         only draws a described scene.
  SummitBlocking         app blocking and website blocking behind one protocol
assets/scenery/          the designed SVG asset library, shared by every theme
assets/flags/            flat rectangular country flags
assets/sites/            website marks for the Rules page
extension/data/          mountains, catalog, landscapes (shared by app and extension)
```

The backend never knows how anything looks: the app asks SummitCore for state
and SummitScene for a scene description, and a theme draws it.

## Assets

Hand-authored SVG files. Every path carries role classes (material and tone,
e.g. `class="foliage lit"`), so a theme recolours them for the time of day and
season without editing the art. Each asset sets its anchor at the base centre
(the point that touches the ground) and its real height in metres
(`data-height-m`), so the placer can stand it on the terrain at the right
scale for its distance. Variety comes from several hand-drawn variants per
kind plus seeded scale, lean and tint; placement uses clumped, terrain-aware
scattering, never rows.

## Order of work

1. Asset style and a first asset sheet, shown to the user before any screen.
2. SummitKit core port with golden tests (in parallel with 1).
3. Native scene renderer (Poster theme) on the real 48 peaks.
4. App shell: tabs and transitions, Expedition, Atlas, permit tag, climb view.
5. Sketch, Logbook, Rules (with logos), Settings with Legal.
6. Blocking: apps, then websites in every browser, then the Safari extension
   talking to the app.
7. Signing, notarisation, App Store questions.
