"""Shared library for the terrain poster set (night 2026-12-28, Track T style keeper). See ../STYLE.md.

Modules (all additive: terrain.py and motifs.py keep working unchanged for last evening's 13 scripts):
  palettes  named hue-shifted ink ramps per material x time of day, building inks per culture
  grain     the fixed grain of detail (smallest shape/gap per output size, depth-band scale)
  motion    mark(name, layer, spec): moving things in their own RGBA layer + motion manifest (Track M)
  sky       one smooth sky, stars, moon, scalloped cloud belts
  water     broken waterline, glints, night light streaks
  forests   stands by species (lit/shade sides, ragged tops, clearings, gullies)
  rock      scree aprons, ledges (drawn after the label clean-up)
  kit       building kit: one house function, a preset per culture, landmarks
  settle    settlements grown on tiers (lanes, fields, trees behind each tier, clusters, lone roofs)
  life      people, animals, boats, birds, flags, smoke
  night     lamps, lit-window glows, headlamps
"""
