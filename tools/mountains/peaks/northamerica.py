"""North America batch: Grouse Mountain, Mount Whitney, Denali. See __init__.py for the config format.

Mount Logan (King Trench) was assigned too but is not built: no published GPS track of the route is
available, and its main summit is hidden from the places climbers stand (King Peak hides it from the
Quintino Sella base camp, the West Peak from the summit plateau).
"""

ATTRIBUTION = {
    "northamerica_backpacker_denali": ("West Buttress waypoints WBR001-WBR025: Backpacker magazine GPS route "
                                       "(Mike Haugen, 2013)"),
    "northamerica_7summits_denali": "Denali camp waypoints cross-checked with 7summits.com (H. Kikstra)",
}

PEAKS = {}

# ---------------------------------------------------------------------------
PEAKS["grouse-mountain"] = dict(
    name="Grouse Mountain", country="Canada", country_code="CA", region="North America",
    # Grouse Mountain summit (OSM node 769386899, ele 1231; Wikipedia: 1,231 m)
    lat=49.38623, lon=-123.07608, elevation=1231, minutes=15, biome="conifer", start_elevation=290,
    view=dict(name="Brockton Point, Stanley Park", lat=49.30090, lon=-123.11720, eye=2.0),
    frame=dict(fov=40.0, horizon_y=660, summit_y=290, summit_x=800),
    bands=[0.1, 3.0, 12.0, 30.0, 60.0], soft=[0.25, 0.25, 0.25],
    dem=[("copernicus", {})],
    dem_note="GLO-30 is a 30 m surface model: it rounds the summit dome 8 m low (small Gaussian lift) and includes "
             "the forest canopy, so the trailhead reads about 30 m above its published 290 m.",
    snow=None,
    water=dict(kind="sea", level=0.0, max_m=8000.0),
    route_bbox=(49.365, -123.110, 49.392, -123.068),
    places={
        "base": (49.37123, -123.09804),            # GG 1/40, first Grouse Grind marker at the trailhead (OSM)
        "quarter": (49.37352, -123.09103),         # Grouse Grind Trail 1/4 Marker, ele 500 (OSM)
        "half": (49.37582, -123.08970),            # Grouse Grind Trail 1/2 Mark, ele 700 (OSM)
        "threeq": (49.37751, -123.08620),          # Grouse Grind Trail 3/4 Mark, ele 900 (OSM)
        "top": (49.37849, -123.08352),             # GG 40/40, top of the Grind at the Peak Chalet (OSM)
        "summit": (49.38623, -123.07608),          # Grouse Mountain (OSM)
    },
    legs=[("osm", ["base", "quarter", "half", "threeq", "top", "summit"])],
    prefer=r"Grouse Grind|Peak Trail",
    avoid=r"BCMC|Baden|SIMIC|Skyline|Larsen|Mackay|Dreamweaver|Taint",
    trail_name="Grouse Grind",
    camps=[("Grouse Grind trailhead", "base", 290), ("Quarter mark", "quarter", 500), ("Halfway mark", "half", 700),
           ("Three-quarter mark", "threeq", 900), ("Top of the Grind, Peak Chalet", "top", 1090)],
    clock=[(0, 7.0), ("Top of the Grind, Peak Chalet", 9.0), (1, 9.5)], tz=-7.0, date="07-15",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap paths (Grouse Grind, then the Peak Trail from the Peak Chalet to the summit)",
                   "Grind markers and quarter-mark heights (500, 700, 900 m): OpenStreetMap nodes; trailhead 290 m "
                   "and top of the Grind 1,090 m: Grouse Mountain Resort trail facts",
                   "Clock: the trail opens at 7:00 (Metro Vancouver, 2024 reopening release); the Grind takes about "
                   "two hours on average (North Shore News; Grouse Mountain: 2 to 2.5 h); the walk from the Peak "
                   "Chalet to the summit takes 20 to 35 minutes (SummitPost; vancouvertripguide.com), here 30"],
)

# ---------------------------------------------------------------------------
PEAKS["mount-whitney"] = dict(
    name="Mount Whitney", country="United States", country_code="US", region="North America",
    # summit: NGS position and height 14,505 ft / 4,421 m NAVD88 (Wikipedia; OSM node 944865772 is 13 m away)
    lat=36.57858, lon=-118.29199, elevation=4421, minutes=45, biome="granite", start_elevation=2548,
    # Movie Road in the northern Alabama Hills (OSM way 10378014); Mobius Arch (36.61355, -118.12575) sees only 17 %
    # of the trail, this bend of Movie Road 47 % (view_search / score_points)
    view=dict(name="Movie Road, Alabama Hills", lat=36.63164, lon=-118.12107, eye=2.0),
    # Lone Pine Peak (az 230) stands higher in the sky than Whitney from here: the frame starts just right of it.
    # The Sierra front (Candlelight, Thor, Mallory) rises almost as high as the crest, as it really does.
    frame=dict(fov=36.0, horizon_y=700, summit_y=240, summit_x=750),
    bands=[0.1, 7.5, 30.0, 50.0, 80.0], soft=[0.2, 0.25, 0.25],
    dem=[("usgs3dep", dict(res=5, bbox=(36.550, -118.310, 36.600, -118.225), feather=400)),
         ("usgs3dep", dict(res=10, bbox=(36.52, -118.33, 36.66, -118.05), feather=800)),
         ("copernicus", {})],
    snow=None,
    water=None,
    route_bbox=(36.560, -118.300, 36.600, -118.230),
    places={
        "portal": (36.58689, -118.24013),          # Whitney Portal Trailhead (OSM; Backpacker MWT001 36.58726, -118.23850)
        "outpost": (36.57133, -118.25878),         # Outpost Camp, ele 3173 (OSM; Backpacker MWT003)
        "trailcamp": (36.56312, -118.27848),       # Trail Camp, ele 3663.7 (OSM; Backpacker MWT004/005)
        "crest": (36.56059, -118.29310),           # Trail Crest 13,650 ft (Backpacker MWT007)
        "summit": (36.57859, -118.29214),          # Mount Whitney (OSM)
    },
    legs=[("osm", ["portal", "outpost", "trailcamp", "crest", "summit"])],
    prefer=r"Mount Whitney Trail|John Muir",
    avoid=r"Mountaineer|North Fork|Meysan|Old Whitney",
    trail_name="Mount Whitney Trail",
    camps=[("Whitney Portal", "portal", 2548), ("Outpost Camp", "outpost", 3158), ("Trail Camp", "trailcamp", 3658),
           ("Trail Crest", "crest", 4161)],
    clock=[(0, 3.0), ("Trail Camp", "sunrise"), (1, 11.0)], tz=-7.0, date="08-15",
    attribution=["usgs3dep", "copernicus", "osm"],
    trail_sources=["OpenStreetMap paths (Mount Whitney Trail from Whitney Portal, John Muir Trail to the summit)",
                   "Camp positions: OpenStreetMap, cross-checked with the Backpacker route waypoints MWT001-MWT010 "
                   "(R. Jain); Trail Crest from Backpacker MWT007",
                   "Heights: Whitney Portal 8,360 ft, Outpost Camp 10,360 ft, Trail Camp 12,000 ft (Hiking Project, "
                   "SummitPost route page), Trail Crest 13,650 ft (Backpacker)",
                   "Clock: day hikers leave the Portal before 3 a.m. (Backpacker), reach Trail Camp around sunrise and "
                   "top out late morning (Guidepole Whitney day-hike guide: 2-4 a.m. starts, summit around midday)"],
)

# ---------------------------------------------------------------------------
PEAKS["denali"] = dict(
    name="Denali", country="United States", country_code="US", region="North America",
    # summit: OSM node 2748929230 (7summits 63.06911, -151.00624); 20,310 ft / 6,190 m (2015 survey)
    lat=63.06911, lon=-151.00624, elevation=6190, minutes=120, biome="glacier", start_elevation=2195,
    # north shore of Reflection Pond (OSM way 263713328), the kettle pond beside the park road just east of Wonder
    # Lake. From the north tip of Wonder Lake a moraine rise and the ridge west of the lake hide the lower massif.
    view=dict(name="Reflection Pond, Wonder Lake", lat=63.47645, lon=-150.85000, eye=1.7),
    frame=dict(fov=32.0, horizon_y=690, summit_y=270, summit_x=720),
    bands=[0.1, 28.0, 70.0, 100.0, 140.0], soft=[0.25, 0.25, 0.25],
    dem=[("usgs3dep", dict(res=5, bbox=(63.040, -151.080, 63.100, -150.950), feather=300)),
         ("usgs3dep", dict(res=10, bbox=(62.93, -151.30, 63.13, -150.85), feather=800)),
         ("usgs3dep", dict(res=10, bbox=(63.40, -150.98, 63.52, -150.78), feather=500)),
         ("copernicus", {})],
    dem_note="The 3DEP Alaska IfSAR terrain model (5 m) puts the summit snow dome 23 m below the 2015 GPS survey "
             "(20,310 ft); the summit is lifted with a 90 m falloff. Base Camp reads 2,121 m against its published "
             "7,200 ft (IfSAR on snow runs low).",
    snow=dict(line=2500, amp=200, wavelength_m=3000, slope_lo=30, slope_max=50, slope_m_per_deg=40,
              sun_az=180, aspect_m=120, seed=17),
    water=dict(kind="lake", probe=(63.47596, -150.85000), max_m=400.0, tol=0.5),     # pond at 711 m in 3DEP
    route_bbox=(62.950, -151.250, 63.080, -150.980),
    places={
        # Backpacker WBR waypoints (Mike Haugen GPS, 2013); camps cross-checked with OSM camp ways and 7summits
        "wbr01": (62.968508, -151.17578),          # Basecamp (OSM Basecamp 62.96786, -151.17100; 7summits 62.96876, -151.17187)
        "wbr02": (63.001656, -151.199402),         # Kahiltna Glacier
        "wbr03": (63.029162, -151.178806),         # Camp I 7,800 ft (OSM Camp 1 63.03077, -151.18450)
        "wbr04": (63.051594, -151.183167),         # camp between 7,800 and 11,000 ft
        "wbr05": (63.065857, -151.178894),         # cache area below Kahiltna Pass
        "wbr06": (63.075306, -151.168518),         # turn before the base of Kahiltna Pass
        "wbr07": (63.07444, -151.145493),          # 11,000 ft camp (OSM Camp 2 63.07429, -151.14680)
        "wbr08": (63.075687, -151.136169),         # Motorcycle Hill
        "wbr09": (63.072845, -151.124067),         # flat traverse at the base of the West Buttress
        "wbr10": (63.070572, -151.115097),         # beginning of the hill up to Windy Corner
        "wbr11": (63.068211, -151.109009),         # Windy Corner (OSM saddle 63.06760, -151.10661)
        "wbr12": (63.067924, -151.099625),         # traverse towards 14,000 ft camp
        "wbr13": (63.071293, -151.087524),         # swing uphill around the big crevasse
        "wbr14": (63.069702, -151.076004),         # 14,000 ft camp (OSM 63.06984, -151.07668)
        "wbr15": (63.07626, -151.073273),          # 14,928 ft, below the fixed lines
        "wbr16": (63.08049, -151.071457),          # West Buttress crest
        "wbr17": (63.080444, -151.066925),         # Washburn's Thumb
        "wbr18": (63.079849, -151.056473),         # 17,000 ft High Camp (OSM 63.07874, -151.05409)
        "wbr19": (63.078865, -151.049026),         # start of the traverse (Autobahn)
        "wbr20": (63.079933, -151.037277),         # the traverse
        "wbr21": (63.082954, -151.030777),         # Denali Pass (7summits 63.08154, -151.03062)
        "wbr22": (63.076904, -151.033188),         # 18,701 ft, past the weather station
        "wbr23": (63.071583, -151.021515),         # Football Field
        "wbr24": (63.069252, -151.015472),         # Summit Ridge
        "wbr25": (63.069256, -151.006622),         # summit (OSM 63.06911, -151.00624)
    },
    legs=[("line", [f"wbr{i:02d}" for i in range(1, 26)])],
    trail_name="West Buttress",
    camps=[("Kahiltna Base Camp", "wbr01", 2195), ("Camp 1, Ski Hill", "wbr03", 2377), ("Kahiltna Pass", "wbr06", None),
           ("11,000 ft Camp", "wbr07", 3353), ("Windy Corner", "wbr11", 4115), ("14,200 ft Camp", "wbr14", 4328),
           ("High Camp", "wbr18", 5243), ("Denali Pass", "wbr21", 5547), ("Football Field", "wbr23", 5913)],
    # Mountain Trip itinerary: day 3 Base Camp to Camp 1, day 5 to 11,200 ft, day 8 to 14,200 ft, day 12 to
    # High Camp, day 14 summit day (leave High Camp 7-10 a.m.). Leg times are 7summits stage averages.
    clock=[(0, 6.0), ("Camp 1, Ski Hill", 10.5), (("Camp 1, Ski Hill", 0.001), 55.0), ("11,000 ft Camp", 61.5),
           (("11,000 ft Camp", 0.001), 128.0), ("14,200 ft Camp", 134.0), (("14,200 ft Camp", 0.001), 225.0),
           ("High Camp", 231.0), (("High Camp", 0.001), 273.0), (1, 280.0)],
    tz=-8.0, date="06-05",
    attribution=["usgs3dep", "copernicus", "northamerica_backpacker_denali", "northamerica_7summits_denali",
                 "osm_places"],
    trail_sources=["No West Buttress route is mapped in OpenStreetMap: straight legs between the 25 published GPS "
                   "waypoints of the Backpacker route (WBR001-WBR025, Mike Haugen, 2013), draped on the DEM",
                   "Camp positions cross-checked against OpenStreetMap camp ways and the 7summits.com waypoint table; "
                   "camp heights from 7summits.com (Base Camp 7,200 ft, Camp 1 7,800 ft, 11,000 ft camp, Windy "
                   "Corner 13,500 ft, 14,200 ft camp, High Camp 17,200 ft, Denali Pass 18,200 ft) and "
                   "mountainplanet.com (Football Field 19,400 ft)",
                   "Clock: Mountain Trip International itinerary (move days 3, 5, 8, 12, summit day 14); an early "
                   "start from Base Camp (7summits.com: travel the lower glacier at night or early morning); leaving "
                   "High Camp at 9 a.m. (guides: 7-10 a.m.); leg durations are mid-range 7summits.com stage averages"],
)

