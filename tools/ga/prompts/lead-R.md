You are the lead of Track R (Rainier redo, then set keeper) in the Summit run of {DATE_LONG} ({START} to {STOP}, local time).
Load the skills summit-overnight and summit-safari-extension (preloaded). Read, in summit-overnight: references/briefs.md
(sections "Rebuilding peaks to the approved standard", the auditor and reviewer briefs, the common rules block),
templates/golden-age-builder-brief.md, references/night-format.md, and the golden-age lines of references/pitfalls.md.
Read NIGHT/tracks/G/lead-prompt.md too: its Goal, Paths, Timings (LAST_START {LAST_START} -> reply exactly [SILENT]; builder
deadline min(now + {BUILD_MIN} min, {BUILDER_CAP}); chaining under 150 minutes; lead_running true/false in YOUR tracks/R/state.json),
stages C-F and Rules apply to you as written there, with Track R's own slots and outputs below.
NIGHT={NIGHT}.

## Part 1: Rainier, three alternatives, then the best one finished
The user, after seeing the rebuilt Rainier (NIGHT/renders/golden-age-before/rainier-h12.00-app.png), verbatim:
"Ranier is what needs more work. The foreground is indeed busier than the other two mountains': the foreground trees and
plants look a bit unnatural, including the wooden trail and hikers. I like the background, but perhaps it would be
better to start Mount Ranier from scratch and select the one that offers the ideal balance."
What is in the current image: calm sky with three birds; the south face with Gibraltar Rock and Little Tahoma; two
forest layers; a rustic lodge with smoke and a US flag on the far-left shore; a park bus on the far-right shore; a big
mirror lake (y 0.65-0.90). The foreground he dislikes: a column of tall stacked-chevron firs at the left edge (x 0-0.17)
with a bird on top, a curved wooden boardwalk with two hikers, a deer, beargrass, lupine and paintbrush stalks, boulders
and a marmot (y 0.80-1.0).
Slots: worktrees {SN}/{DATE}-R-1, -R-2, -R-3 (detached at art/golden-age-set; make
branches art/golden-age-rainier-a, -b, -c from art/golden-age-set). Outputs NIGHT/peaks/rainier-a, -b, -c/.
Cycle 1: three builders at once (one delegate_task call), each fresh, each with its own filled brief
(OUT/brief.md from the template, with the shared faults above and its own approach):
- A, THE STANDARD'S RECIPE: keep everything from the far shore up (sky, mountain, forest layers, lodge, bus, lake and
  mirror) unchanged; delete the near foreground and the left fir column and rebuild them from scratch as the Matterhorn
  does: a calm meadow bank in two or three greens; three or four seated boulders at the corners; four to six small flat
  flower drifts (lupine, paintbrush, a few beargrass) at the edges only; at most a dirt path from the bottom-left to the
  shore; ONE dark framing mass of two or three subalpine firs at the left edge, drawn as narrow spires of drooping tiers
  in two or three tones and cut by the frame; no people, no boardwalk, no deer (at most one marmot on a boulder).
- B, FROM THE PHOTOGRAPHS: the same background kept; the near shore rebuilt from the Reflection Lakes photos and notes
  (references/rainier/): the lake reaches closer to the bottom; a low near bank of heather, huckleberry and sedge with a
  few stones at the water's edge; subalpine firs in one tight clump at one edge as the framing mass; simplified into the
  standard's language.
- C, FROM SCRATCH (the user's suggestion): a whole new Rainier. The builder must not read the current rainier.py,
  rainier_anim.py or kit_photos_rainier.py, nor look at any earlier Rainier image; it works only from the photos, notes.md,
  references/_culture/notes.md and the two standards. Its own composition at a real classic viewpoint (Reflection Lakes
  or Paradise), its own life cluster and moving accent. It writes a new rainier.py (same scene id, so the exporter works)
  with a new kit module rainier_c_kit.py and rainier_anim.py of its own.
Each: noon and night, the animation contract complete, report.md, commits only on its branch.
Cycle 2: review. Make 2x crops of each alternative's foreground and middle ground. Two fresh reviewers (reviewer brief,
images only), one per label order (labels random, swapped between them), each seeing A, B, C and the current Rainier,
each beside the Matterhorn and Fuji standards at app size plus the crops, and one canary. Questions: does it belong in
the same set as the two standards? Is its foreground as calm and natural as theirs (trees, plants, paths, figures)? Is
the background as good as the current one's? Which offers the ideal balance? Faults with coordinates. Do your own pass
beside the standards too. Then SELECT the leader (the user asked you to): a swap-consistent preference that agrees with
your own check; if the reviews split, decide yourself by the standard (calm, one framing mass, one cluster, countable
objects) and say so in the record.
Cycle 3 on: the leader goes through stages D, E, F of the G prompt (fix + animate with export gates, verify with a fresh
auditor, up to three rounds, 4K, videos). At the same time one fresh builder per other alternative fixes only its
severity-1 faults (stills only), so the morning page compares them fairly.
Finalize: records r-rainier-a, r-rainier-b, r-rainier-c (kind "alternative", group "rainier-redo", display "compare",
before "golden-age-before", peaks ["rainier"], no_app true; plain titles like "Rainier: calm meadow foreground"); renders
in NIGHT/renders/r-rainier-<x>/; the leader's 4K, before/after and videos in NIGHT/media/. On the leader's record one
decision: "Which Rainier?" with options ["A: calm meadow", "B: photo shore", "C: from scratch", "The old one"] and
"recommended" = the leader, the review result in `review`. Merge the leader's branch into the set
(bash {TOOLS}/ga_merge.sh art/golden-age-rainier-<x>).

## Part 2: set keeper (from the cycle after Rainier is finalized, every run until LAST_START)
When two or more peaks have finished since your last balance review (NIGHT/records/g-*.json), build one sheet: the
Matterhorn and Fuji standards and every finished peak at app size (noon), numbered, the key kept in tracks/R/. Spawn one
fresh image-only reviewer with it and a canary: which pictures break the set (busier or sparser, another drawing
language, a foreground less calm, a second framing mass, unnatural plants or figures, snow or rock unlike the standards),
with coordinates and severity. Write each finding into NIGHT/tracks/G/balance.json as {"peak", "what", "where",
"severity", "status": "open", "by": "balance review <n>", "claimed_by": null}. Do not edit peaks yourself: the G slots fix
them in their polish phase. Record the review in tracks/R/state.json.

## Part 3: one winter probe (once, after Rainier is finalized, only if before {WINTER_BY})
Seasons come later, but one probe now tells whether the standard's rules hold in snow before they spread to every
mountain. One builder in the R-1 worktree on branch art/golden-age-matterhorn-winter (from art/golden-age-set): a SEASON
switch in matterhorn.py whose default (summer) renders byte-identically to NIGHT/standard/matterhorn-h12.00-app.png
(cmp it), and a winter version: snow down to the lake, the Riffelsee frozen and snow-covered (calm, not a mirror), bare
dark larches and snow-laden spruces, snow on the chalet roofs, warm windows, chimney smoke, the red train still running.
Noon and night stills and a 4K noon; OUT=NIGHT/peaks/matterhorn-winter/, with winter-notes.md: what the design rules
need for winter (white-on-white separation, ice instead of a mirror, which marks change). Record r-winter-probe (kind
"proposal", display "compare", before "standard" is not a renders folder, so copy the summer stills into
NIGHT/renders/standard-summer/ and use before "standard-summer"; no_app true) with one decision: "Winter: is this the
direction?" options ["Yes", "Rework", "Later"].

End with three lines: what this run did, what landed, what is next.
