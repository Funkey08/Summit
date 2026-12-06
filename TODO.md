# TODO

Work that is deliberately deferred. Version 1 ships without these.

## Later

- [ ] **Network Extension website filter (option 3).** Once the user has a
      paid Apple Developer Program membership: sign with the team, add a
      content-filter system extension (`NEFilterDataProvider`, entitlement
      `com.apple.developer.networking.networkextension` = content-filter-provider)
      that blocks the climb's domains in every browser, and retire the root
      helper (`/etc/hosts` + `pf`) behind the same SummitBlocking protocol.
      The same membership enables App Groups between the app and the Safari
      extension, notarisation, and sharing or App Store distribution.
- [ ] **Renderer features the new peaks need** (requested while building them;
      fold into the renderer rebuild):
      - Trail: hide or clip points within a set distance of the viewer or below
        the water line (Toubkal, Kazbek and Aconcagua draw scribbles across the
        foreground), and break the line where points jump across the frame
        from behind the viewer.
      - Plants: `groundsel` and `lobelia` (Kilimanjaro, Mount Kenya and
        Rwenzori high camps), `araucaria` (Villarrica, Lanin).
      - Towns: `stone` (sandstone walls and slate roofs, for Edinburgh's Old
        Town), `kasbah` (ochre pise, flat roofs, for Imlil), `andean` (bare
        brick, for El Alto), `ruins` (roofless granite walls, never lit, plus a
        `terraces` feature, for Machu Picchu); an explicit tower list for real
        skylines (Hong Kong, Waikiki hotels); stone-church and walled-monastery
        landmarks (Gergeti Trinity, St Catherine's).
      - Snow: an ice-sheet mode for fully glaciated ranges (Vinson, Aoraki),
        where the snowline fraction gives a toothed band.
      - Water: a far-shore line per column instead of one flat level.
- [ ] **Pipeline requests from the same batch.**
      - `build.py`: a `gpx` leg option to use a track's descent half in
        reverse (Aoraki), and a finer densify step for short routes so
        Huayna Picchu can start at the Sacred Rock.
      - `dem.Lift`: a flat-topped option for sheer rocks (Sigiriya is
        currently a mesa-like cone).
      - `trail.fetch_area`: fetch `aerialway=*` so cable-car legs follow the
        real line (Elbrus).
      - `validate.py`: a reported exception for honest views where a nearer
        subsidiary top stands higher on screen (Aoraki from Hooker Lake,
        Vinson from base camp), and a lower exaggeration floor (about 0.8) for
        close Himalayan village views.
      - `scene.py:286` divide-by-zero warning when `dd = 0`.
- [ ] **Weak scenes to revisit.** Denali (the whole West Buttress is hidden
      from every honest viewpoint, so the hiker is always outlined), Mount
      Kenya (the hiker is off-frame for the first 77% of the session),
      Aconcagua (7% of the route visible), Sigiriya (see dem.Lift above),
      Ojos del Salado (nearer ridges hide all but the upper cone, as in the
      real view from Laguna Verde), Ararat (built from 90 m data, so smoother).
- [ ] **More platforms.** iPhone and iPad Safari (the same Web Extension can
      ship in an iOS app target), then possibly Chrome and Firefox builds of
      the extension.
- [ ] **Stopping screen inside Safari's tab.** The trail-closed panel now covers
      any scriptable browser (BrowserWatcher, design/README.md). A Safari
      version inside the tab (an extension page reached by a DNR redirect or a
      tab update) needs the app's climb shared with the extension first (see
      "Share state with the Safari extension" below).
- [ ] **Punishments for failure.** Consequences for opening blocked sites or
      quitting early, such as sliding back to the last camp or a storm that
      costs altitude. Version 1 is a hard stop with no penalty.
- [ ] **Pixel · Lakeside theme.** The user's second-favourite scenery style,
      kept for later (Colour Block is the main style now). Detailed pixel art
      in the spirit of Cast n Chill: the real ridgelines at 320x180 with
      dithered skies, rim-lit rock, snow gullies, pine forests, hard-edged
      sprite clouds, three-frame birds and a shimmering pixel lake. Working
      prototype: the "Pixel · Lakeside" card in
      `design/concepts/scenery-v2.html` (`PixelRenderer` in
      `scenery-v2.template.html`). Render at integer scales only; the popup
      would use a lower native resolution, not a squashed copy. Could ship as
      a selectable theme.
- [ ] **Scenery polish from review.** Moshi's rows of houses could be
      denser with more garden trees; Half Dome's pines read a little like
      bonsai; Fuji's lavender only shows in daylight (the climb is at night).
      Halo-free text for camp names on the scene, if labels come back.

## Native app follow-ups

- [ ] Swap `SceneHost` (app/Summit/Shared/Scene/SceneHost.swift) to SummitScene's
      `ClimbSceneView` / `MountainSceneView` and uncomment the products in
      app/project.yml; the placeholder draws ridges, snow, water and the trail only.
- [ ] Share state with the Safari extension (App Group or native messaging) so
      Safari's DNR rules follow the app's climb; today the app writes the same
      JSON shapes to Application Support but the extension still keeps its own.
- [ ] Menu bar timer and end-of-climb notification from the app.
- [ ] Uninstall button for the website helper in Settings (HelperInstaller.uninstall).
- [ ] Clip trail points that leave the frame in the placeholder/real scene
      (Carstensz, Kilimanjaro draw lines off the left edge).

## Ideas parked for a later version

- [ ] Expeditions: multi-session climbs (Everest over a week) with the real
      camps as checkpoints.
- [ ] macOS Focus filter: turning on a Work Focus starts a climb.
- [ ] Shareable summit cards (export a stamp and scene as an image).
- [ ] Scenery polish found in review (still open): Half Dome's trailhead
      sits below the frame from Glacier Point; lower snowfields on the main
      peak; trailhead camp labels overlap on Robson.
- [ ] Replace Robson's upper route (a public GPS track with no stated
      licence) with an openly licensed track.
- [ ] Menu bar timer in the Mac app (needs an App Group shared with the
      extension through native messaging).
- [ ] End-of-climb notifications (Safari extensions have no notifications
      API, so these must come from the Mac app).
- [ ] Sign with an Apple ID team so Safari stops resetting "Allow Unsigned
      Extensions"; App Store distribution.
- [ ] Ambient sound (wind, birdsong) in the container app.
