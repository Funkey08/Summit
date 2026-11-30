# TODO

Work that is deliberately deferred. Version 1 ships without these.

## Later

- [ ] **More mountains.** Grow the catalogue beyond the first eight, aiming
      for every continent and a spread of session lengths (Ben Nevis,
      Aconcagua, Denali, Mont Blanc, Kosciuszko, Toubkal, Kinabalu, Olympus,
      Vinson...). Each needs a viewpoint, a real trail, an in-game clock and a
      summit-height check (`tools/mountains`).
- [ ] **More platforms.** iPhone and iPad Safari (the same Web Extension can
      ship in an iOS app target), then possibly Chrome and Firefox builds of
      the extension.
- [ ] **Stopping screens.** A designed page shown when a blocked site is
      opened mid-climb (the hiker on the trail, time left, a nudge back to
      work), replacing Safari's plain "can't open the page" error.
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
