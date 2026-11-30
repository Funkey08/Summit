"""Oceania batch: Diamond Head, Kosciuszko, Taranaki, Aoraki / Mount Cook. See __init__.py for the config format."""

ATTRIBUTION = {
    "oceania_7summits": "Eagles Nest position and height: 7summits.com waypoint table",
    "oceania_fkt_cook": ("Linda Glacier route from the published FKT GPS track of the Aoraki/Mt Cook Grand Traverse "
                         "(fastestknowntime.com)"),
}

PEAKS = {}

# ---------------------------------------------------------------------------
PEAKS["diamond-head"] = dict(
    name="Diamond Head", localName="Lēʻahi", country="United States", country_code="US", region="Oceania",
    # Lēʻahi summit, the Fire Control Station at the end of the trail: OSM node 4984188460 (ele 232);
    # 761 ft / 232 m (Hawaiʻi Division of State Parks)
    lat=21.25975, lon=-157.81168, elevation=232, minutes=15, biome="volcanic", start_elevation=61,
    view=dict(name="Waikīkī Beach", lat=21.27660, lon=-157.82920, eye=1.7),
    frame=dict(fov=37.0, horizon_y=605, summit_y=315, summit_x=1040),
    bands=[0.05, 1.2, 6.0, 20.0, 40.0], soft=[0.2, 0.25, 0.25],
    dem=[("usgs3dep", dict(res=3, bbox=(21.248, -157.840, 21.285, -157.785), feather=200)),
         ("usgs3dep", dict(res=10, bbox=(21.20, -157.90, 21.33, -157.70), feather=500)),
         ("copernicus", {})],
    snow=None,
    water=dict(kind="sea", level=0.0, max_m=3000.0),
    route_bbox=(21.252, -157.818, 21.272, -157.795),
    places={
        "trailhead": (21.26339, -157.80518),       # start of the Diamond Head Summit Trail (OSM way 38547437),
                                                   # beside the Diamond Head Visitor Center (OSM)
        "tunnel": (21.26057, -157.81115),          # mouth of the 225 ft tunnel (OSM way 342106396)
        "summit": (21.25975, -157.81168),          # Diamond Head / Lēʻahi summit (OSM node 4984188460)
    },
    legs=[("osm", ["trailhead", "tunnel", "summit"])],
    prefer=r"Diamond Head Summit|Lēʻahi",
    trail_name="Diamond Head Summit Trail",
    camps=[("Trailhead, crater floor", "trailhead", 61), ("Tunnel and stairs", "tunnel", None)],
    # gates open 06:00 (first reservation slot); the hike takes 60-90 min round trip (State Parks FAQ) or
    # 1.5-2 h (DLNR park page): a 50-minute ascent from 06:15 reaches the summit around a January sunrise
    clock=[(0, 6.25), (1, 7.08)], tz=-10.0, date="01-15",
    attribution=["usgs3dep", "copernicus", "osm"],
    trail_sources=["OpenStreetMap: Diamond Head Summit Trail (way 38547437), its tunnel and stairs to the summit "
                   "(ways 342106396, 342106398, 342106401)",
                   "Hawaiʻi Division of State Parks: 0.8 mi from the trailhead to the 761 ft summit, gaining 560 ft "
                   "from the crater floor (trailhead about 201 ft / 61 m); gates open 06:00; allow 1.5-2 h round "
                   "trip (DLNR park page), 60-90 min (gostateparks.hawaii.gov FAQ)"],
)

# ---------------------------------------------------------------------------
PEAKS["kosciuszko"] = dict(
    name="Mount Kosciuszko", localName="Kunama Namadgi", country="Australia", country_code="AU", region="Oceania",
    # Mount Kosciuszko: OSM node 30880145 (ele 2228); 2,228 m (NSW National Parks)
    lat=-36.45583, lon=148.26351, elevation=2228, minutes=25, biome="alpine", start_elevation=1937,
    view=dict(name="Kosciuszko Lookout", lat=-36.47957, lon=148.27782, eye=1.7),
    frame=dict(fov=28.0, horizon_y=600, summit_y=318, summit_x=800),
    bands=[0.05, 1.2, 6.0, 25.0, 60.0], soft=[0.25, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=None,
    water=None,
    route_bbox=(-36.505, 148.240, -36.440, 148.320),
    places={
        "eagles_nest": (-36.49207, 148.28885),     # Eagles Nest, top of the Kosciuszko Express chairlift, 1,937 m
                                                   # (7summits.com waypoint table)
        "lookout": (-36.47957, 148.27782),         # Kosciusko Lookout (OSM node 635682449)
        "cootapatamba": (-36.47030, 148.27186),    # Cootapatamba Lookout (OSM node 4379806098)
        "rawson": (-36.45767, 148.26866),          # Rawson Pass, ele 2124 (OSM node 179245715)
        "summit": (-36.45583, 148.26351),          # Mount Kosciuszko (OSM node 30880145)
    },
    legs=[("osm", ["eagles_nest", "lookout", "cootapatamba", "rawson", "summit"])],
    prefer=r"Kosciuszko Walk|Kunama Namadgi",
    avoid=r"Dead Horse|Main Range|Merritts",
    trail_name="Kosciuszko Walk",
    camps=[("Eagles Nest, Thredbo top station", "eagles_nest", 1937), ("Kosciuszko Lookout", "lookout", None),
           ("Cootapatamba Lookout", "cootapatamba", None), ("Rawson Pass", "rawson", 2124)],
    # the Kosciuszko chairlift opens at 09:00 and rides 15 min (Thredbo); about 30 min to the lookout
    # (2 km), Rawson Pass at 5 km, then 1.7 km and 40 min to the summit (NSW National Parks brochure)
    clock=[(0, 9.25), ("Kosciuszko Lookout", 9.75), ("Rawson Pass", 10.75), (1, 11.42)], tz=11.0, date="01-20",
    attribution=["copernicus", "osm", "oceania_7summits"],
    trail_sources=["OpenStreetMap: Kosciuszko Walk (Kunama Namadgi Walk) from the top of the Kosciuszko Express "
                   "past Kosciusko and Cootapatamba lookouts to Rawson Pass and the summit",
                   "Eagles Nest top station: 7summits.com waypoint table (-36.49207, 148.28885, 1,937 m)",
                   "Distances and times: NSW National Parks Thredbo-Perisher walks brochure (lookout 2 km, Rawson "
                   "Pass 5 km, summit 6.5 km; Rawson Pass to the summit 1.7 km, 40 min; 4-5 h return); chairlift "
                   "09:00, 15 min (Thredbo)"],
)

# ---------------------------------------------------------------------------
PEAKS["taranaki"] = dict(
    name="Taranaki Maunga", localName="Taranaki Maunga", country="New Zealand", country_code="NZ", region="Oceania",
    # summit: OSM node 526617446 (natural=volcano, ele 2518); 2,518 m (DOC)
    lat=-39.29608, lon=174.06389, elevation=2518, minutes=45, biome="volcanic", start_elevation=946,
    # the "Pouākai Mirror Reflection" viewpoint on the north shore of Pouākai Reflective Tarn
    # (OSM node 4865633721, direction 170)
    view=dict(name="Pouākai Tarns", lat=-39.23380, lon=174.04722, eye=1.7),
    frame=dict(fov=52.0, horizon_y=660, summit_y=285, summit_x=800),
    bands=[0.05, 2.0, 20.0, 40.0, 80.0], soft=[0.25, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=None,
    # the tarn is too small for GLO-30: its level is the ground at the viewpoint, and its far shore along the
    # view azimuth is 30 m away (OSM way 63071736, Pouākai Reflective Tarn, about 27 m by 15 m)
    water=dict(kind="lake", probe=(-39.23380, 174.04722), max_m=30.0, tol=1.5),
    route_bbox=(-39.305, 174.050, -39.262, 174.110),
    places={
        "vc": (-39.27031, 174.09595),              # North Taranaki Visitor Centre, North Egmont (OSM way 459457703)
        "tahurangi": (-39.28929, 174.08254),       # Tahurangi Lodge (OSM way 362332712)
        "stairs": (-39.28876, 174.07659),          # top of the stairs out of the Hongi Valley (OSM way 1249737078)
        "summit": (-39.29608, 174.06389),          # Taranaki Maunga summit (OSM node 526617446)
    },
    legs=[("osm", ["vc", "tahurangi", "stairs", "summit"])],
    prefer=r"Translator|Northern Summit",
    avoid=r"Holly Hut|Veronica|Southern|Ram Track|Kokowai|Maketawa|Curtis|Manganui",
    trail_name="Taranaki Maunga Summit Climb",
    camps=[("North Egmont", "vc", 946), ("Tahurangi Lodge", "tahurangi", 1492), ("Top of the stairs", "stairs", None)],
    # DOC: North Egmont to Tahurangi Lodge 1 h 30 - 2 h, Tahurangi Lodge to the summit 3-4 h; leave early
    clock=[(0, 7.0), ("Tahurangi Lodge", 8.75), (1, 12.25)], tz=13.0, date="02-15",
    dem_note="GLO-30 rounds off the summit rocks above the crater (2,490 m); the Gaussian lift restores 2,518 m.",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap: Translator Road from North Egmont to Tahurangi Lodge, then the Northern Summit "
                   "Route (poled route, Hongi Valley stairs, scoria slope, the Lizard, crater) to the summit",
                   "Heights and times: Department of Conservation, Taranaki Maunga Summit Climb (North Egmont 946 m, "
                   "Tahurangi Lodge 1,492 m, summit 2,518 m; 1 h 30 - 2 h and 3-4 h; best January to April)"],
)

# ---------------------------------------------------------------------------
# Linda Glacier route above the Grand Plateau: points every ~100 m along the published FKT GPS track of the
# Aoraki/Mt Cook Grand Traverse (fastestknowntime.com, Aoraki_Mt_Cook_grand_traverse.gpx), whose descent follows
# the Linda Glacier route from High Peak to the Grand Plateau. Listed upward (track points 20622 -> 18338):
# lower Linda Glacier, the glacier head below the Gunbarrels, left across the Linda Shelf, the gully to
# Zurbriggen Ridge at the base of the Summit Rocks, the rocks and the ice cap to the summit.
FKT_LINDA = [
    (-43.58071, 170.15775), (-43.58054, 170.15652), (-43.58065, 170.15529), (-43.58042, 170.15407),
    (-43.57992, 170.15303), (-43.57988, 170.15178), (-43.58053, 170.15091), (-43.58139, 170.15050),
    (-43.58215, 170.14978), (-43.58297, 170.14922), (-43.58387, 170.14909), (-43.58472, 170.14954),
    (-43.58563, 170.14955), (-43.58614, 170.14853), (-43.58652, 170.14739), (-43.58657, 170.14613),
    (-43.58691, 170.14497), (-43.58762, 170.14420), (-43.58836, 170.14348), (-43.58926, 170.14351),
    (-43.58982, 170.14449), (-43.59048, 170.14535), (-43.59098, 170.14639), (-43.59181, 170.14690),
    (-43.59265, 170.14621), (-43.59311, 170.14514), (-43.59361, 170.14410), (-43.59423, 170.14319),
    (-43.59438, 170.14189),
]

PEAKS["aoraki"] = dict(
    name="Aoraki / Mount Cook", localName="Aoraki", country="New Zealand", country_code="NZ", region="Oceania",
    # High Peak: OSM node 2625064349 (ele 3724, LINZ); 3,724 m since the 2013-14 resurvey
    lat=-43.59500, lon=170.14217, elevation=3724, minutes=60, biome="glacier", start_elevation=2200,
    # Lake Matheson on the West Coast, the classic mirror view of Aoraki and Mt Tasman: the Reflection Island
    # viewpoint on the lake (OSM node 1314755212); lake surface 103 m in GLO-30. Hooker Lake and Mount Cook
    # Village were tried first: from the south, Low and Middle Peak are closer and stand 0.6-1.5 degrees above
    # High Peak (the flag would sit on a shoulder, failing the summit rule), and from the village the valley
    # walls fill the frame. From the north-west High Peak is the true top of the silhouette.
    view=dict(name="Lake Matheson", lat=-43.43782, lon=169.96304, eye=1.7),
    frame=dict(fov=31.0, horizon_y=700, summit_y=232, summit_x=820),
    bands=[0.05, 4.0, 40.0, 70.0, 110.0], soft=[0.25, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=dict(line=1900, amp=150, wavelength_m=2000, slope_lo=30, slope_max=48, slope_m_per_deg=40,
              sun_az=0, aspect_m=150, seed=17),
    water=dict(kind="lake", probe=(-43.43920, 169.96600), max_m=3000.0, tol=1.5),
    route_bbox=(-43.610, 170.120, -43.570, 170.200),
    places=dict({
        "hut": (-43.58373, 170.18411),             # Plateau Hut (OSM way 712599726; DOC NZTM E1372623 N5170577)
        "summit": (-43.59500, 170.14217),          # Aoraki / Mount Cook High Peak (OSM node 2625064349)
    }, **{f"fkt{i}": p for i, p in enumerate(FKT_LINDA)}),
    legs=[("line", ["hut"] + [f"fkt{i}" for i in range(len(FKT_LINDA))] + ["summit"])],
    trail_name="Linda Glacier",
    # Linda Shelf: where the track leaves the glacier head to traverse left (FKT point 19211); base of the
    # Summit Rocks: where it reaches Zurbriggen Ridge (FKT point 18722, on OSM way 697280818)
    camps=[("Plateau Hut", "hut", 2200), ("Linda Shelf", "fkt19", None), ("Summit Rocks", "fkt24", None)],
    # leave Plateau Hut about 01:00 (Alpine Guides; written 25.0, i.e. after the evening at the hut), onto the
    # Linda Shelf around 05:00 at first alpenglow (Gilbertson, countryhighpoints.com), the Summit Rocks just
    # after dawn, summit after 8-10 h of climbing
    clock=[(0, 25.0), ("Linda Shelf", 29.0), ("Summit Rocks", 30.25), (1, 33.5)], tz=13.0, date="11-25",
    dem_note="GLO-30 smooths High Peak's narrow summit ridge to 3,658 m; the Gaussian lift restores 3,724 m.",
    attribution=["copernicus", "oceania_fkt_cook", "osm_places"],
    trail_sources=["Grand Plateau crossing: straight leg from Plateau Hut (OpenStreetMap; DOC NZTM E1372623 "
                   "N5170577) west to the foot of the Linda Glacier",
                   "Linda Glacier route: points every ~100 m along the descent of the published FKT GPS track of "
                   "the Aoraki/Mt Cook Grand Traverse (fastestknowntime.com), joined by straight legs and draped "
                   "on the DEM; the track meets Zurbriggen Ridge (OSM way 697280818) at the base of the Summit Rocks",
                   "Route description: ClimbNZ (Linda Glacier, 4.29); Plateau Hut 2,200 m (DOC rock avalanche "
                   "assessment 2022); times: Alpine Guides (leave about 01:00, Summit Rocks just after dawn, "
                   "8-10 h to the summit), E. Gilbertson 2012 (Linda Shelf around 05:00)"],
)
