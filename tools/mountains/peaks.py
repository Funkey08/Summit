"""Per-peak configuration for build.py.

Coordinates and heights come from the sources named in each `trail_sources`
list and in README.md. Route legs:
  ("osm",  [place, place, ...])  shortest path through the OSM path network,
                                 forced through every listed place in order
  ("line", [place, place, ...])  straight segments between published waypoints
  ("gpx",  {url, from, [to]})    a published GPS track (ascent part only)
Camps: (name, place | "@elev:<m>" | "summit", published elevation or None for DEM).
Clock: (0 | 1 | camp name | (camp name, dt), civil hour or sun expression).
"""

ATTRIBUTION = {
    "copernicus": ("Copernicus DEM GLO-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH "
                   "2014-2018, provided under COPERNICUS by the European Union and ESA"),
    "usgs3dep": "USGS 3D Elevation Program (3DEP), public domain",
    "swissalti3d": "swissALTI3D © swisstopo",
    "gsi": "Digital elevation model tiles © Geospatial Information Authority of Japan (GSI)",
    "osm": "Trail © OpenStreetMap contributors (ODbL)",
    "osm_places": "Huts and camps © OpenStreetMap contributors (ODbL)",
    "7summits": "Everest camp waypoints: 7summits.com and OpenStreetMap contributors (ODbL)",
    "fkt": "Upper South Face route from the published FKT GPS track (M. Burke, 2024, fastestknowntime.com)",
    "backpacker": "Disappointment Cleaver waypoints: Backpacker magazine route guide",
}

PEAKS = {}

# ---------------------------------------------------------------------------
PEAKS["table-mountain"] = dict(
    name="Table Mountain", country="South Africa", region="Africa",
    # Maclear's Beacon, the highest point (OSM node; Wikipedia "Maclear's Beacon")
    lat=-33.9668, lon=18.4256, elevation=1086, minutes=15, biome="fynbos", start_elevation=360,
    view=dict(name="Bloubergstrand", lat=-33.8070, lon=18.4620, eye=2.0),
    frame=dict(fov=27.0, horizon_y=655, summit_y=292, summit_x=640),
    bands=[0.2, 14.0, 30.0, 50.0, 80.0], soft=[0.12, 0.25, 0.25],
    dem=[("copernicus", {})],
    lift=False,
    snow=None,
    water=dict(kind="sea", level=0.0, max_m=20000.0),
    route_bbox=(-33.975, 18.390, -33.945, 18.430),
    places={
        "tafelberg": (-33.95535, 18.41585),        # Platteklip Gorge sign on Tafelberg Road (OSM)
        "plateau": (-33.9592, 18.4110),            # top of Platteklip Gorge
        "beacon": (-33.96683, 18.42556),           # Maclear's Beacon (OSM)
    },
    legs=[("osm", ["tafelberg", "plateau", "beacon"])],
    prefer=r"Platteklip|Maclear|Beacon",
    trail_name="Platteklip Gorge",
    camps=[("Tafelberg Road", "tafelberg", 360), ("Top of Platteklip Gorge", "plateau", None)],
    clock=[(0, 17.8), (1, 19.9)], tz=2.0, date="01-15",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap paths (Platteklip Gorge, plateau path to Maclear's Beacon)",
                   "Maclear's Beacon position: OpenStreetMap / Wikipedia"],
)

# ---------------------------------------------------------------------------
PEAKS["half-dome"] = dict(
    name="Half Dome", country="United States", region="North America",
    lat=37.7459, lon=-119.5332, elevation=2694, minutes=25, biome="granite", start_elevation=1230,
    view=dict(name="Glacier Point", lat=37.7306, lon=-119.5738, eye=2.0),
    frame=dict(fov=42.5, horizon_y=600, summit_y=318, summit_x=700),
    bands=[0.03, 2.6, 9.0, 25.0, 60.0], soft=[0.0, 0.25, 0.25],
    dem=[("usgs3dep", dict(res=3, bbox=(37.715, -119.590, 37.765, -119.480), feather=300)),
         ("usgs3dep", dict(res=10, bbox=(37.66, -119.68, 37.86, -119.36), feather=800)),
         ("copernicus", {})],
    snow=None,
    water=None,
    route_bbox=(37.715, -119.565, 37.752, -119.495),
    places={
        "happy_isles": (37.73282, -119.55778),     # Happy Isles Trailhead (OSM)
        "vernal": (37.72755, -119.54375),          # Vernal Fall (OSM)
        "nevada": (37.72490, -119.53336),          # Nevada Fall (OSM)
        "lyv": (37.73291, -119.51445),             # Little Yosemite Valley Campground (OSM)
        "subdome": (37.74669, -119.52990),         # Sub Dome (OSM)
        "summit": (37.74600, -119.53325),          # Half Dome (OSM)
    },
    legs=[("osm", ["happy_isles", "vernal", "nevada", "lyv", "subdome", "summit"])],
    prefer=r"Mist Trail|John Muir|Half Dome|Cables",
    avoid=r"Stock|Snake Dike|Climber",
    trail_name="Half Dome Trail",
    camps=[("Happy Isles", "happy_isles", 1230), ("Vernal Fall", "vernal", None), ("Nevada Fall", "nevada", None),
           ("Little Yosemite Valley", "lyv", None), ("Sub Dome", "@elev:2400", None),
           ("Base of the cables", "subdome", None)],
    clock=[(0, 6.0), (1, 11.5)], tz=-7.0, date="06-20",
    attribution=["usgs3dep", "copernicus", "osm"],
    trail_sources=["OpenStreetMap paths (Mist Trail, John Muir Trail, Half Dome Trail, The Cables)"],
)

# ---------------------------------------------------------------------------
PEAKS["fuji"] = dict(
    name="Mt. Fuji", localName="富士山", country="Japan", region="Asia",
    lat=35.3606, lon=138.7274, elevation=3776, minutes=45, biome="conifer", start_elevation=2305,
    view=dict(name="Lake Kawaguchi", lat=35.5199, lon=138.7470, eye=3.0),
    frame=dict(fov=48.0, horizon_y=655, summit_y=292, summit_x=800),
    bands=[0.3, 8.0, 30.0, 50.0, 80.0], soft=[0.25, 0.25, 0.25],
    dem=[("gsi", dict(layer="dem5a_png", z=15, bbox=(35.32, 138.68, 35.42, 138.78), feather=250)),
         ("gsi", dict(layer="dem_png", z=14, bbox=(35.28, 138.60, 35.56, 138.88), feather=600)),
         ("copernicus", {})],
    summit_search_m=120.0,
    snow=None,                                    # August: Fuji is snow-free
    water=dict(kind="lake", probe=(35.5130, 138.7500)),
    route_bbox=(35.355, 138.720, 35.400, 138.760),
    places={
        "5th": (35.39433, 138.73260),              # 五合目 Fuji Subaru Line 5th Station (OSM)
        "7th": (35.37899, 138.74440),              # 花小屋 Hana-goya, start of the 7th station (OSM)
        "8th": (35.37404, 138.74139),              # 太子館 Taishi-kan, 8th station (OSM)
        "hon8": (35.36903, 138.73919),             # 本八合目 Hon-Hachigome (OSM)
        "kusushi": (35.36566, 138.73286),          # 久須志神社 Kusushi shrine, crater rim (OSM)
        "kengamine": (35.36068, 138.72735),        # 剣ヶ峰 Kengamine (OSM)
    },
    legs=[("osm", ["5th", "7th", "8th", "hon8", "kusushi", "kengamine"])],
    prefer=r"吉田ルート|上り|Yoshida|お鉢",
    avoid=r"下り|下山|ブルドーザー|須走ルート「下",
    trail_name="Yoshida Trail",
    camps=[("Fuji Subaru Line 5th Station", "5th", 2305), ("6th Station", "@elev:2390", 2390),
           ("7th Station", "7th", 2700), ("8th Station", "8th", 3100), ("Hon-Hachigome", "hon8", 3400),
           ("Kusushi Shrine, crater rim", "kusushi", 3715)],
    clock=[(0, 21.5), (1, 28.5)], tz=9.0, date="08-10",
    attribution=["gsi", "copernicus", "osm"],
    trail_sources=["OpenStreetMap paths (吉田ルート「上り」 Yoshida ascent trail, お鉢巡り crater-rim path)",
                   "Station positions and heights: OpenStreetMap; 6th Station placed where the route reaches its "
                   "published 2,390 m"],
)

# ---------------------------------------------------------------------------
PEAKS["matterhorn"] = dict(
    name="Matterhorn", localName="Matterhorn / Cervino", country="Switzerland", region="Europe",
    lat=45.97639, lon=7.65861, elevation=4478, minutes=50, biome="alpine", start_elevation=3260,
    view=dict(name="Riffelsee", lat=45.98337, lon=7.76288, eye=1.7, ground=2757.6),   # east shore
    frame=dict(fov=46.0, horizon_y=680, summit_y=255, summit_x=720),
    bands=[0.1, 3.2, 13.0, 25.0, 60.0], soft=[0.3, 0.25, 0.25],
    dem=[("swissalti3d", dict(bbox=(45.955, 7.625, 46.000, 7.780), feather=200)),
         ("copernicus", {})],
    summit_search_m=80.0,
    snow=dict(line=3350, amp=140, wavelength_m=1100, slope_lo=30, slope_max=50, slope_m_per_deg=28,
              sun_az=180, aspect_m=180, seed=11),
    water=dict(kind="lake", probe=(45.98336, 7.76205), max_m=3000.0, tol=1.0),
    route_bbox=(45.970, 7.650, 45.992, 7.700),
    places={
        "hornli": (45.98220, 7.67701),             # Hörnlihütte 3260 (OSM)
        "gelbes": (45.98053, 7.66888),             # Gelbes Band 3570 (OSM)
        "p3746": (45.98034, 7.66664),              # P3746 (OSM)
        "solvay": (45.97869, 7.66297),             # Solvayhütte 4003 (OSM)
        "schulter": (45.97844, 7.66058),           # Schulter (the Shoulder) 4200 (OSM)
        "summit": (45.97643, 7.65860),             # Matterhorn 4478 (OSM)
    },
    legs=[("line", ["hornli", "gelbes", "p3746", "solvay", "schulter", "summit"])],
    trail_name="Hörnli Ridge",
    camps=[("Hörnli Hut", "hornli", 3260), ("Solvay Hut", "solvay", 4003), ("The Shoulder", "schulter", 4200)],
    clock=[(0, 4.33), ("Solvay Hut", 6.6), (1, 9.0)], tz=2.0, date="08-05",
    attribution=["swissalti3d", "copernicus", "osm_places"],
    trail_sources=["Hörnli ridge waypoints from OpenStreetMap nodes: Hörnlihütte (3260), Gelbes Band (3570), "
                   "P3746, Solvayhütte (4003), Schulter (4200), summit (4478); straight legs draped on swissALTI3D"],
)

# ---------------------------------------------------------------------------
PEAKS["rainier"] = dict(
    name="Mount Rainier", localName="Tahoma", country="United States", region="North America",
    lat=46.8529, lon=-121.7604, elevation=4392, minutes=60, biome="conifer", start_elevation=1646,
    view=dict(name="Reflection Lakes", lat=46.76865, lon=-121.73000, eye=1.7, ground=1481.5),   # south shore
    frame=dict(fov=70.0, horizon_y=700, summit_y=245, summit_x=820),
    bands=[0.1, 5.0, 20.0, 40.0, 80.0], soft=[0.3, 0.25, 0.25],
    dem=[("usgs3dep", dict(res=5, bbox=(46.745, -121.830, 46.885, -121.660), feather=500)),
         ("copernicus", {})],
    snow=dict(line=2050, amp=160, wavelength_m=2200, slope_lo=28, slope_max=44, slope_m_per_deg=45,
              sun_az=180, aspect_m=120, seed=5),
    water=dict(kind="lake", probe=(46.76950, -121.73050), max_m=3000.0, tol=1.0),
    route_bbox=(46.780, -121.780, 46.860, -121.700),
    places={
        "paradise": (46.78648, -121.73547),        # Paradise Climbing Information Center (OSM; Backpacker UTM agrees)
        "muir": (46.83544, -121.73285),            # Camp Muir (OSM; Backpacker UTM 596635E 5187659N agrees)
        "ingraham": (46.84503, -121.73382),        # Ingraham Flats (OSM)
        "dc_bottom": (46.84789, -121.73722),       # bottom of the Cleaver (Backpacker UTM 596275E 5189035N)
        "dc_top": (46.84945, -121.74208),          # top of the Cleaver, 12,300 ft (Backpacker UTM 595902E 5189202N)
        "crater": (46.85125, -121.75630),          # summit crater rim (Backpacker UTM 594815E 5189385N)
        "summit": (46.85287, -121.76041),          # Columbia Crest (OSM)
    },
    legs=[("osm", ["paradise", "muir", "ingraham", "summit"])],
    prefer=r"Skyline|Pebble|Muir|Disappointment|Cleaver",
    avoid=r"Emmons|Van Trump|Golden Gate|Mazama|Glacier Vista|Dead Horse",
    trail_name="Disappointment Cleaver",
    camps=[("Paradise", "paradise", 1646), ("Pebble Creek", "@elev:2195", 2195), ("Camp Muir", "muir", 3105),
           ("Ingraham Flats", "ingraham", None), ("Disappointment Cleaver", "dc_top", 3750)],
    clock=[(0, 9.0), ("Camp Muir", 15.5), (("Camp Muir", 0.001), 25.0), (1, 31.0)], tz=-7.0, date="07-20",
    attribution=["usgs3dep", "copernicus", "osm"],
    trail_sources=["OpenStreetMap paths (Skyline Trail, Pebble Creek Trail, Camp Muir Route, Disappointment "
                   "Cleaver Route)", "Camp positions: OpenStreetMap, cross-checked against the Backpacker route "
                   "guide UTM waypoints; Pebble Creek placed at its published 7,200 ft (NPS route brief)"],
)

# ---------------------------------------------------------------------------
PEAKS["robson"] = dict(
    name="Mount Robson", country="Canada", region="North America",
    lat=53.1105, lon=-119.1566, elevation=3954, minutes=75, biome="conifer", start_elevation=850,
    view=dict(name="Mount Robson Visitor Centre", lat=53.03551, lon=-119.22906, eye=2.0),
    frame=dict(fov=66.0, horizon_y=700, summit_y=245, summit_x=820),
    bands=[0.1, 5.0, 16.0, 35.0, 80.0], soft=[0.3, 0.25, 0.25],
    dem=[("copernicus", {})],
    lift_sigma=110.0,
    snow=dict(line=2650, amp=160, wavelength_m=1800, slope_lo=30, slope_max=48, slope_m_per_deg=35,
              sun_az=180, aspect_m=150, seed=3),
    water=None,
    route_bbox=(53.030, -119.250, 53.120, -119.130),
    places={
        "trailhead": (53.05069, -119.21431),       # Berg Lake trailhead (start of the FKT GPS track; on OSM)
        "kinney": (53.07648, -119.18422),          # Kinney Lake (OSM information board)
        "turnoff": (53.08379, -119.18429),         # where the GPS track leaves the Berg Lake Trail
        "hut": (53.09050, -119.15343),             # Ralph Forster Hut: GPS track position at 2 h 15 min, the
                                                   # reported hut arrival time (FKT report, M. Burke 2024)
    },
    legs=[("osm", ["trailhead", "kinney", "turnoff"]),
          ("gpx", dict(url="https://fastestknowntime.com/system/files/routes/gps_data/Mount_Robson_South_Face.gpx",
                       **{"from": "turnoff"}))],
    prefer=r"Berg Lake",
    trail_name="South Face",
    camps=[("Berg Lake Trailhead", "trailhead", 850), ("Kinney Lake", "kinney", 985),
           ("Ralph Forster Hut", "hut", 2500)],
    clock=[(0, 6.0), ("Ralph Forster Hut", 15.0), (("Ralph Forster Hut", 0.001), 26.0), (1, 34.0)],
    tz=-7.0, date="07-25",
    attribution=["copernicus", "osm", "fkt"],
    trail_sources=["OpenStreetMap Berg Lake Trail from the trailhead past Kinney Lake",
                   "South Face climbers' route above Kinney Lake: published FKT GPS track (Michael Burke, "
                   "2024-09-05, fastestknowntime.com), ascent half only, thinned to 8 m spacing",
                   "Ralph Forster Hut: 2,500 m (Canadian Alpine Journal 1971: about 8,200 ft on the SSW ridge)"],
)

# ---------------------------------------------------------------------------
PEAKS["kilimanjaro"] = dict(
    name="Kilimanjaro", localName="Uhuru Peak", country="Tanzania", region="Africa",
    lat=-3.0758, lon=37.3533, elevation=5895, minutes=90, biome="savanna", start_elevation=1800,
    view=dict(name="Moshi", lat=-3.3350, lon=37.3400, eye=2.0),
    frame=dict(fov=56.0, horizon_y=660, summit_y=290, summit_x=1030),
    bands=[0.2, 15.0, 40.0, 60.0, 100.0], soft=[0.3, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=dict(line=5520, amp=80, wavelength_m=2500, slope_lo=25, slope_max=40, slope_m_per_deg=25, seed=9),
    water=None,
    route_bbox=(-3.200, 37.180, -3.050, 37.380),
    places={
        "gate": (-3.17347, 37.23922),              # Machame Gate (OSM)
        "machame": (-3.09528, 37.26657),           # Machame Camp (OSM)
        "shira2": (-3.05450, 37.27619),            # Shira 2 Camp (OSM)
        "lava": (-3.06782, 37.32731),              # Lava Tower Camp (OSM)
        "barranco": (-3.09493, 37.32954),          # Barranco Camp (OSM)
        "karanga": (-3.11250, 37.35493),           # Karanga Camp (OSM)
        "barafu": (-3.09971, 37.37832),            # Barafu Camp (OSM)
        "stella": (-3.07823, 37.36262),            # Stella Point (OSM)
        "uhuru": (-3.07641, 37.35400),             # Uhuru Peak (OSM)
    },
    legs=[("osm", ["gate", "machame", "shira2", "lava", "barranco", "karanga", "barafu", "stella", "uhuru"])],
    prefer=r"Machame|Barranco|Barafu|Karanga|Shira|Lava",
    avoid=r"Mweka|Umbwe|Lemosho|Marangu|Rongai",
    trail_name="Machame Route",
    camps=[("Machame Gate", "gate", 1800), ("Machame Camp", "machame", 3000), ("Shira 2 Camp", "shira2", 3850),
           ("Lava Tower", "lava", 4600), ("Barranco Camp", "barranco", 3960), ("Karanga Camp", "karanga", 4035),
           ("Barafu Camp", "barafu", 4673), ("Stella Point", "stella", 5756)],
    clock=[(0, 11.0), ("Machame Camp", 17.0), (("Machame Camp", 0.001), 32.0), ("Shira 2 Camp", 37.0),
           (("Shira 2 Camp", 0.001), 56.0), ("Lava Tower", 60.0), ("Barranco Camp", 63.0),
           (("Barranco Camp", 0.001), 80.0), ("Karanga Camp", 84.5), (("Karanga Camp", 0.001), 104.0),
           ("Barafu Camp", 108.0), (("Barafu Camp", 0.001), 119.5), ("Stella Point", 125.75), (1, 126.75)],
    tz=3.0, date="02-10",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap paths of the Machame Route (Machame Gate to Uhuru Peak via the southern circuit)",
                   "Camp positions: OpenStreetMap; camp heights: Kilimanjaro National Park signboard values "
                   "(Machame 3,000, Shira 2 3,850, Lava Tower 4,600, Barranco 3,960, Karanga 4,035, Barafu 4,673, "
                   "Stella Point 5,756 m)"],
)

# ---------------------------------------------------------------------------
PEAKS["everest"] = dict(
    name="Mount Everest", localName="Sagarmatha / Chomolungma", country="Nepal", region="Asia",
    lat=27.9881, lon=86.9250, elevation=8849, minutes=120, biome="glacier", start_elevation=5364,
    view=dict(name="Kala Patthar", lat=27.9958, lon=86.8285, eye=2.0),
    frame=dict(fov=72.0, horizon_y=700, summit_y=245, summit_x=760),
    bands=[0.1, 7.2, 16.0, 40.0, 100.0], soft=[0.28, 0.25, 0.25],
    dem=[("copernicus", {})],
    lift_center="surveyed", lift_sigma=220.0,
    dem_note="GLO-30 smears the summit into a broad dome about 120 m too low, 130 m off the surveyed point; "
             "the lift is centred on the surveyed summit with a wide falloff.",
    snow=dict(line=5700, amp=150, wavelength_m=1500, slope_lo=30, slope_max=47, slope_m_per_deg=40,
              sun_az=180, aspect_m=100, seed=13),
    water=None,
    route_bbox=(27.960, 86.830, 28.010, 86.940),
    places={
        "ebc": (27.99966, 86.84879),               # Everest Base Camp (OSM; 7summits 27.99970, 86.84880)
        "c1": (27.98642, 86.87652),                # Camp 1 (OSM; 7summits 27.98640, 86.87650)
        "c2": (27.98156, 86.89914),                # Camp 2 (OSM; 7summits 27.98160, 86.89910)
        "c3": (27.96889, 86.91781),                # Camp 3 (OSM; 7summits 27.96845, 86.91937)
        "c4": (27.97337, 86.93025),                # Camp 4, South Col (OSM; 7summits 27.97340, 86.93030)
        "balcony": (27.98234, 86.92902),           # The Balcony 8,400 m (OSM)
        "south_summit": (27.98498, 86.92540),      # South Summit 8,749 m (OSM; 7summits 27.98500, 86.92520)
        "summit": (27.98806, 86.92521),            # Mount Everest (OSM)
    },
    legs=[("line", ["ebc", "c1", "c2", "c3", "c4", "balcony", "south_summit", "summit"])],
    trail_name="South Col Route",
    camps=[("Everest Base Camp", "ebc", 5364), ("Khumbu Icefall", "@elev:5650", None), ("Camp 1", "c1", 6065),
           ("Camp 2", "c2", 6400), ("Camp 3", "c3", 7162), ("South Col", "c4", 7906),
           ("The Balcony", "balcony", 8400), ("South Summit", "south_summit", 8749)],
    clock=[(0, 3.0), ("Camp 1", 9.0), (("Camp 1", 0.001), 29.5), ("Camp 2", 33.0), (("Camp 2", 0.001), 54.0),
           ("Camp 3", 60.0), (("Camp 3", 0.001), 78.0), ("South Col", 84.0), (("South Col", 0.001), 93.0),
           ("The Balcony", 97.0), ("South Summit", 101.0), (1, 102.5)],
    tz=5.75, date="05-20",
    attribution=["copernicus", "7summits"],
    trail_sources=["No climbing route above Base Camp is mapped in OpenStreetMap: straight legs between published "
                   "camp waypoints (OpenStreetMap camp nodes, cross-checked with the 7summits.com waypoint table), "
                   "draped on the DEM", "Khumbu Icefall stop placed mid-icefall where the route reaches 5,650 m",
                   "Camp heights: 7summits.com / Alan Arnette (Camp 3 7,162 m), South Col 7,906 m (Wikipedia)"],
)
