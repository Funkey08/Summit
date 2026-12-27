"""Per-peak config for the low-poly posters (frame coords are the app's 1600x900 frame)."""

NIGHT_BASE = dict(sky_top="#0a1430", sky_bot="#34476f", haze="#2c3c62", glow="#8ea3c8", moon="#f1ead2",
                  water="#15223e", ripple="#6f82aa", bank=["#1c2639", "#0c121e"], window="#ffc46b",
                  window2="#ffe2a0", star="#f3f1e6")
# designed moonlit night (cycle 10): deep indigo sky to a violet horizon glow, a large haloed moon, moon-side faces
# clearly lighter than the shade, a near-black foreground and warm lamps
NIGHT_DESIGN = dict(NIGHT_BASE, sky_top="#090a24", sky_bot="#3d3f7c", haze="#2f3368", glow="#a9acd8",
                    moon="#f8f0d4", glow_a=0.5, glow_r=13.0, water="#10132e", ripple="#5c62a0",
                    bank=["#141631", "#07081a"], star="#f6f2e4")
NOON_BASE = dict(sky_top="#3a6aa6", sky_bot="#d9e6ee", haze="#cddbe7", water="#3f6e9b", ripple="#d4e3ee",
                 bank=["#6d7a55", "#2f3a2c"])

PEAKS = {
    "fuji": dict(
        light={"noon": (250.0, 38.0), "night": (225.0, 30.0)},
        moon=(1270.0, 150.0, 20.0), sky_y=640.0, skip_near=1, snow_ramp=(0.3, 0.6), nstars=260,
        # far -> near: 80-110, 62-80, 48-62, 38-48, 30-38, 10-30 (summit), 7-10, 4.5-7, 2.5-4.5, 1.2-2.5 km
        bands=[dict(cell=60, tol=3.0, haze=0.55, mat="range"), dict(cell=55, tol=3.0, haze=0.5, mat="range"),
               dict(cell=50, tol=3.0, haze=0.45, mat="range"), dict(cell=46, tol=2.5, haze=0.4, mat="range"),
               dict(cell=42, tol=2.5, haze=0.35, mat="range"),
               dict(cell=26, tol=0.8, haze=0.14, mat="volcanic", forest_y=488.0, forest_jit=9.0, steps=7, aspect=0.9,
                    snow_pairs=True),
               dict(cell=34, tol=1.5, haze=0.16, mat="shore", snow=False),
               dict(cell=30, tol=1.5, haze=0.12, mat="shore", snow=False),
               dict(cell=28, tol=1.2, haze=0.08, mat="shore", snow=False),
               dict(cell=26, tol=1.0, haze=0.05, mat="shore", snow=False)],
        lake=dict(shore=664.0, squeeze=0.55, tint=0.32, tint_grow=0.3, ripples=14),
        bank=dict(y=874.0, amp=3.0, n=11, tilt=5.0, seed=3, varied=True, swell=7.0, phase=0.4),
        windows=dict(x0=330.0, x1=760.0, y=657.0, dy=2.0, n=26, r=1.2, seed=5, refl=664.0, refl_len=9.0),
        pal={
            "noon": dict(NOON_BASE, mats=dict(snow=["#a7b6cf", "#f8f9fb", 0.8], volcanic=["#454563", "#8a7d93"],
                                              forest=["#22343f", "#3e5a55"], range=["#7489a8", "#a7b9cd"],
                                              shore=["#2a3b3c", "#55695a"])),
            "night": dict(NIGHT_DESIGN, sky_gam=1.25, star_h=0.55, star_fade=0.7, star_big=0.2, star_gain=1.35,
                          mats=dict(snow=["#4e5590", "#eef1fa", 0.6], volcanic=["#13152e", "#4a4f80"],
                                    forest=["#0c0f24", "#272d58"], range=["#262a58", "#3f4579"],
                                    shore=["#0a0c1f", "#1a1e3c"])),
        },
        app_frac=0.55, app_zoom=1.0, app_y0=0.0,
        wall_tod="night", wall_frac=0.5, wall_zoom=1.0, wall_y0=0.0,
    ),
    "matterhorn": dict(
        light={"noon": (115.0, 34.0), "night": (195.0, 34.0)},
        moon=(330.0, 150.0, 20.0), sky_y=660.0, skip_near=1, snow_frac=0.5, nstars=260,
        # far -> near: 42-60, 30-42, 22-30, 17-22, 13-17, 5-13 (summit), 3.2-5, 1.4-3.2 km
        bands=[dict(cell=50, tol=2.5, haze=0.5, mat="range"), dict(cell=46, tol=2.5, haze=0.45, mat="range"),
               dict(cell=42, tol=2.0, haze=0.4, mat="range"), dict(cell=38, tol=2.0, haze=0.34, mat="range"),
               dict(cell=34, tol=1.6, haze=0.28, mat="range"),
               dict(cell=22, tol=0.7, haze=0.1, mat="rock", steps=7, aspect=0.9, snow_blur=10, normal_blur=3,
                    cap=dict(xs=[0, 520, 600, 718, 850, 1000, 1300], ys=[380, 410, 440, 480, 515, 560, 600],
                             jit=4.0, wave=(16.0, 70.0), steep=0.45, mxs=[0, 500, 650, 800, 1000, 1250, 1600],
                             mdepth=[32, 30, 20, 30, 45, 35, 10]),
                    calm=dict(blur=40, steps=2, jit=0.04, span=0.7, base=0.15,
                              xs=[0, 520, 600, 718, 850, 1000, 1300], ys=[400, 430, 460, 500, 535, 580, 620])),
               dict(cell=26, tol=1.2, haze=0.07, mat="ground", snow=False,
                    calm=dict(blur=40, steps=2, jit=0.04, span=0.6, base=0.2)),
               dict(cell=26, tol=1.2, haze=0.04, mat="ground", snow=False)],
        lake=dict(shore=700.0, squeeze=0.5, tint=0.3, tint_grow=0.3, ripples=10),
        bank=dict(y=878.0, amp=3.0, n=10, tilt=-5.0, seed=4, varied=True, swell=7.0, phase=1.6),
        windows=dict(x0=868.0, x1=884.0, y=516.0, dy=1.0, n=4, r=1.5, seed=6),
        pal={
            "noon": dict(NOON_BASE, sky_top="#3567a8", mats=dict(
                snow=["#9fb0cc", "#f7f8fb", 0.8], rock=["#3d3a48", "#958679"], forest=["#2a3a37", "#4c6052"],
                range=["#6f84a6", "#b0bfd2"], ground=["#3c4240", "#7b7f6c"])),
            "night": dict(NIGHT_DESIGN, sky_gam=1.25, star_h=0.55, star_fade=0.7, star_big=0.2, star_gain=1.35, mats=dict(
                snow=["#4a5086", "#e3e8f7", 0.9], rock=["#0f1129", "#4b5183"], forest=["#0a0d20", "#181c38"],
                range=["#252a57", "#40467c"], ground=["#0a0c1f", "#1b1f3e"])),
        },
        app_frac=0.55, app_zoom=1.0, app_y0=0.0,
        wall_tod="noon", wall_frac=0.5, wall_zoom=1.0, wall_y0=0.0,
    ),
    "kilimanjaro": dict(
        light={"noon": (85.0, 22.0), "night": (265.0, 32.0)},
        moon=(470.0, 190.0, 9.0), sky_y=640.0, skip_near=2, snow_ramp=(0.3, 0.65), nstars=110,
        # far -> near: 80-100, 60-80, 45-60, 15-45 (Kibo + Mawenzi), 9-15, 5-9, 2.5-5 km
        bands=[dict(cell=50, tol=2.0, haze=0.5, mat="range"), dict(cell=46, tol=2.0, haze=0.45, mat="range"),
               dict(cell=42, tol=1.8, haze=0.4, mat="range"),
               dict(cell=24, tol=0.5, haze=0.14, mat="rock", forest_y=560.0, forest_jit=8.0, steps=4,
                    aspect=0.9, normal_blur=20, cap=dict(xs=[0, 1600], ys=[0, 0], jit=5.0, wave=(4.0, 40.0),
                    mxs=[0, 560, 620, 712, 800, 860, 1600], mdepth=[0, 0, 9, 15, 11, 0, 0])),
               dict(cell=40, tol=5.0, haze=0.12, mat="forest", snow=False, steps=3, normal_blur=20),
               dict(cell=40, tol=5.0, haze=0.08, mat="farm", snow=False, steps=3, normal_blur=20),
               dict(cell=40, tol=5.0, haze=0.05, mat="farm", snow=False, steps=3, normal_blur=20)],
        windows=dict(x0=300.0, x1=1300.0, y=664.0, dy=3.0, n=36, r=0.7, seed=7),
        pal={
            "noon": dict(NOON_BASE, sky_top="#3c6fae", bank=["#3c5434", "#1f2d1d"], belt=["#f4f6f8", "#c3cedc"],
                         mats=dict(
                snow=["#a9b8d0", "#f7f8fa", 0.8], rock=["#3e4466", "#8f8aa2"], forest=["#1d2f2c", "#2f4537"],
                range=["#7489a8", "#a9bacd"], farm=["#22362b", "#34492f"])),
            "night": dict(NIGHT_BASE, bank=["#1a2436", "#0e1422"], belt=["#9aa8c6", "#55658c"], mats=dict(
                snow=["#3c4b70", "#cbd6eb", 0.9], rock=["#1b2038", "#3d4468"], forest=["#121c31", "#213049"],
                range=["#26324f", "#3c4b70"], farm=["#131c30", "#22304a"])),
        },
        app_frac=0.36, app_zoom=1.25, app_y0=0.0,
        wall_tod="noon", wall_frac=0.45, wall_zoom=1.6, wall_y0=112.0,
    ),
    "everest": dict(
        light={"noon": (235.0, 48.0), "night": (215.0, 34.0)},
        moon=(1180.0, 150.0, 12.0), sky_y=660.0, skip_near=2, snow_ramp=(0.45, 0.55), snow_steps=1, nstars=140,
        # far -> near: 70-100, 40-70, 25-40, 16-25, 8-16 (Everest, Lhotse), 5.5-8 (Nuptse), 3.5-5.5, 2-3.5 km
        bands=[dict(cell=48, tol=2.0, haze=0.45, mat="range", normal_blur=10, cap=dict(
                    xs=[0, 1600], ys=[900, 900], steep=0.4, mxs=[0, 1600], mdepth=[0, 0])),
               dict(cell=44, tol=2.0, haze=0.4, mat="range", normal_blur=10, cap=dict(
                    xs=[0, 1600], ys=[900, 900], steep=0.4, mxs=[0, 1600], mdepth=[0, 0])),
               dict(cell=38, tol=1.6, haze=0.32, mat="range", normal_blur=8, cap=dict(
                    xs=[0, 1600], ys=[900, 900], jit=4.0, steep=0.45, mxs=[0, 1600], mdepth=[20, 20])),
               dict(cell=30, tol=1.2, haze=0.24, mat="range", normal_blur=8, cap=dict(
                    xs=[0, 1600], ys=[460, 460], jit=6.0, wave=(14.0, 80.0), steep=0.45, mxs=[0, 1600],
                    mdepth=[24, 24])),
               dict(cell=24, tol=0.5, haze=0.12, mat="rock", steps=4, aspect=0.9, normal_blur=6, cap=dict(
                    xs=[0, 600, 760, 900, 1600], ys=[420, 400, 420, 430, 440], jit=6.0, wave=(16.0, 70.0),
                    steep=0.42, mxs=[0, 700, 760, 820, 1600], mdepth=[26, 26, 6, 26, 26])),
               dict(cell=26, tol=0.7, haze=0.08, mat="rock", steps=4, aspect=0.9, normal_blur=8, cap=dict(
                    xs=[0, 1100, 1300, 1600], ys=[470, 440, 430, 460], jit=6.0, wave=(18.0, 90.0),
                    steep=0.3, mxs=[0, 1600], mdepth=[30, 30])),
               dict(cell=30, tol=1.2, haze=0.2, mat="ground", steps=3, normal_blur=20, squash=(900.0, 0.35), cap=dict(
                    xs=[0, 1600], ys=[0, 0], jit=5.0, wave=(6.0, 60.0), mxs=[0, 1600], mdepth=[16, 16])),
               dict(cell=34, tol=1.5, haze=0.12, mat="ground", steps=3, snow=False, normal_blur=20,
                    squash=(900.0, 0.3))],
        windows=dict(x0=380.0, x1=470.0, y=842.0, dy=2.0, n=6, r=1.0, seed=8),
        pal={
            "noon": dict(NOON_BASE, sky_top="#2f5f9f", mats=dict(
                snow=["#9fb0cc", "#f7f8fb", 0.8], rock=["#3b3644", "#8a7c78"], forest=["#2a3a37", "#4c6052"],
                range=["#7086a8", "#b5c3d5"], ground=["#4a4448", "#857a74"])),
            "night": dict(NIGHT_BASE, mats=dict(
                snow=["#38476c", "#c9d5ea", 0.9], rock=["#161b31", "#3c4262"], forest=["#0f1729", "#1c283b"],
                range=["#25314f", "#3a4970"], ground=["#1c2439", "#323e5c"])),
        },
        app_frac=0.38, app_zoom=1.25, app_y0=60.0,
        wall_tod="noon", wall_frac=0.38, wall_zoom=1.25, wall_y0=60.0,
    ),
}
