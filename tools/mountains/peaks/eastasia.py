"""East and South-East Asia (and New Guinea): batch 'eastasia'. See __init__.py for the config format.

Victoria Peak, Gunung Batur, Hallasan, Mount Kinabalu, Carstensz Pyramid.
"""

ATTRIBUTION = {
    "eastasia_carstensz": ("Carstensz Normal Route waypoints: 7summits.com (Harry Kikstra), derived from recorded "
                           "GPS tracks"),
}

PEAKS = {}

# ---------------------------------------------------------------------------
PEAKS["victoria-peak"] = dict(
    name="Victoria Peak", localName="太平山", country="Hong Kong", country_code="HK", region="Asia",
    # 扯旗山 Victoria Peak summit (OSM node 26412171, ele 552; Wikipedia 552 m)
    lat=22.27604, lon=114.14546, elevation=552, minutes=15, biome="rainforest", start_elevation=120,
    view=dict(name="Tsim Sha Tsui waterfront", lat=22.2932, lon=114.1745, eye=2.0),
    frame=dict(fov=44.0, horizon_y=660, summit_y=300, summit_x=880),
    bands=[0.1, 1.3, 5.0, 12.0, 30.0], soft=[0.15, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=None,
    water=dict(kind="sea", level=0.0, max_m=5000.0),
    route_bbox=(22.262, 114.138, 22.285, 114.165),
    places={
        "robinson": (22.27723, 114.15462),        # foot of Old Peak Road at Robinson Road (OSM way 995099230)
        "gap": (22.27145, 114.14956),             # top of Old Peak Road at Victoria Gap (OSM way 23212180;
                                                  # saddle node 1513645292, ele 395)
        "garden": (22.27548, 114.14423),          # end of public Mount Austin Road at Victoria Peak Garden
                                                  # (OSM ways 492214623 / 474950203)
    },
    legs=[("osm", ["robinson", "gap", "garden"])],
    prefer=r"Old Peak|Austin",
    trail_name="Old Peak Road",
    camps=[("Robinson Road", "robinson", None), ("Victoria Gap", "gap", 395),
           ("Victoria Peak Garden", "garden", None)],
    clock=[(0, 16.5), ("Victoria Gap", 17.35), (1, 17.8)], tz=8.0, date="11-20",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap ways: 舊山頂道 Old Peak Road from Robinson Road to Victoria Gap, 柯士甸山道 Mount "
                   "Austin Road to Victoria Peak Garden",
                   "Victoria Gap 395 m (OSM saddle node); summit 552 m (OSM / Wikipedia). The summit itself is "
                   "fenced (radio station): the walk ends at Victoria Peak Garden, about 140 m away",
                   "Walking time: 45 to 60 min for Old Peak Road (about.travel; Tripadvisor reports), plus Mount "
                   "Austin Road; timed for sunset (about 17:41 HKT on 20 November)"],
)

# ---------------------------------------------------------------------------
PEAKS["mount-batur"] = dict(
    name="Mount Batur", localName="Gunung Batur", country="Indonesia", country_code="ID", region="Asia",
    # Summit: the high point on the north rim of the Batur I crater (Peakbagger -8.23715, 115.37691; Gunung
    # Bagging -8.2372, 115.3769: "mid-way along the crater trail"). 1,717 m (Wikipedia, Peakbagger). The OSM
    # summit node (292801401) sits on the inner slope of the crater, 1,547 m in GLO-30, so it is not used.
    lat=-8.23715, lon=115.37691, elevation=1717, minutes=25, biome="volcanic", start_elevation=1050,
    view=dict(name="Trunyan, Lake Batur", lat=-8.2520, lon=115.4250, eye=2.0),
    frame=dict(fov=40.0, horizon_y=660, summit_y=300, summit_x=820),
    bands=[0.1, 2.0, 9.0, 20.0, 50.0], soft=[0.25, 0.25, 0.25],
    dem=[("copernicus", {})],
    summit_search_m=120.0,
    dem_note="GLO-30 puts the north-rim high point at 1,698 m, 19 m low; lifted to the surveyed 1,717 m.",
    snow=None,
    water=dict(kind="lake", probe=(-8.2520, 115.4200), max_m=8000.0),
    route_bbox=(-8.285, 115.355, -8.230, 115.405),
    places={
        "toya": (-8.24767, 115.39582),            # Toya Bungkah: east end of the lane to the trailhead (OSM way 200768396)
        "trailhead": (-8.24779, 115.39139),       # car park at the foot of the Jalur Daki Batur path (OSM way 619063389)
        "sunrise": (-8.24072, 115.37967),         # Sunrise Point on the crater rim (OSM viewpoint node 4131909690)
        "summit": (-8.23715, 115.37691),          # high point of the north rim (Peakbagger; rim path in OSM)
    },
    legs=[("osm", ["toya", "trailhead", "sunrise", "summit"])],
    prefer=r"Jalur Daki|Batur",
    trail_name="Toya Bungkah route",
    camps=[("Toya Bungkah", "toya", 1050), ("Trailhead car park", "trailhead", None),
           ("Sunrise Point", "sunrise", None)],
    clock=[(0, 4.0), ("Sunrise Point", 5.75), (1, 6.05)], tz=8.0, date="09-15",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap: lane from Toya Bungkah to the car park, path Jalur Daki Batur to Sunrise Point, "
                   "crater-rim path to the summit", "Toya Bungkah trailhead 1,050 m (Gunung Bagging, quoted by "
                   "surfspotguide.com; thebaliguideline.com)", "Summit position: Peakbagger / Gunung Bagging",
                   "Start about 04:00 WITA, 1.5 to 2 h up, at the top before sunrise (about 06:12 on 15 September) "
                   "(thebaliguideline.com, surfspotguide.com, volcano-guide.com)"],
)

# ---------------------------------------------------------------------------
PEAKS["hallasan"] = dict(
    name="Hallasan", localName="한라산", country="South Korea", country_code="KR", region="Asia",
    # Summit: the west rim of the Baengnokdam crater, NGII triangulation point 1,947.269 m (2008); OSM volcano
    # node 8334051398 (ele 1947). Closed to hikers: the trails end on the east rim (Dongneung, 1,929 m).
    lat=33.36143, lon=126.52942, elevation=1947, minutes=25, biome="temperate", start_elevation=750,
    view=dict(name="Sangumburi", lat=33.43527, lon=126.68927, eye=2.0),     # 산굼부리 crater park (OSM node 11338572178)
    frame=dict(fov=34.0, horizon_y=680, summit_y=300, summit_x=940),
    bands=[0.1, 4.0, 28.0, 45.0, 80.0], soft=[0.25, 0.25, 0.25],
    dem=[("copernicus", {})],
    summit_search_m=120.0,
    dem_note="GLO-30 has the west rim at 1,919 m, 28 m low; lifted to the NGII height (1,947.27 m, rounded).",
    snow=None,
    water=None,
    route_bbox=(33.352, 126.515, 33.395, 126.630),
    places={
        "seongpanak": (33.38497, 126.61914),      # 성판악탐방안내소 Seongpanak visitor centre (OSM node 11477683644)
        "sokbat": (33.38021, 126.58115),          # 속밭대피소 Sokbat Shelter (OSM way 753013034)
        "jindallae": (33.36985, 126.55550),       # 진달래밭대피소 Jindallaebat Shelter (OSM way 753013036, ele 1497)
        "dongneung": (33.36094, 126.53568),       # 한라산 동능 정상, east rim of Baengnokdam (OSM node 7036109099)
    },
    legs=[("osm", ["seongpanak", "sokbat", "jindallae", "dongneung"])],
    avoid=r"비법정|Restricted",
    trail_name="Seongpanak Trail",
    camps=[("Seongpanak", "seongpanak", 750), ("Sokbat Shelter", "sokbat", None),
           ("Jindallaebat Shelter", "jindallae", 1500), ("Baengnokdam east rim", "dongneung", 1929)],
    clock=[(0, 7.83), ("Sokbat Shelter", 9.0), ("Jindallaebat Shelter", 10.67), ("Baengnokdam east rim", 12.17),
           (1, 12.3)], tz=9.0, date="10-20",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap paths of the Seongpanak Trail through the Sokbat and Jindallaebat shelters to the "
                   "east rim of Baengnokdam", "Seongpanak 750 m, Jindallaebat Shelter 1,500 m, 9.6 km to the rim "
                   "(Hallasan National Park figures quoted by roowanders.com, jeju-escape.com, greatwideopen.blog)",
                   "East rim 1,929 m, the highest point open to hikers; summit 1,947 m on the closed west rim (NGII "
                   "2008; Dong-A Ilbo 2022-10-25). The trail ends on the east rim; the last 0.6 km to the closed west-rim "
                   "summit is the pipeline's straight final leg",
                   "Times from an AllTrails trip report: start 07:50, Sokbat Shelter 09:00, Jindallaebat Shelter "
                   "10:40, rim 12:10; consistent with the park's figures (about 3 h to Jindallaebat, 1 h 30 min "
                   "to the rim; greatwideopen.blog) and the Jindallaebat cut-off"],
)

# ---------------------------------------------------------------------------
PEAKS["kinabalu"] = dict(
    name="Mount Kinabalu", localName="Gunung Kinabalu", country="Malaysia", country_code="MY", region="Asia",
    # Low's Peak (OSM node 777468533, ele 4095.2; Sabah Parks 4,095.2 m)
    lat=6.07507, lon=116.55870, elevation=4095, minutes=45, biome="rainforest", start_elevation=1866,
    view=dict(name="Kundasang", lat=5.97726, lon=116.57921, eye=2.0),   # hill of the Perkasa Hotel (OSM node 5303027437)
    frame=dict(fov=63.5, horizon_y=630, summit_y=290, summit_x=860),
    bands=[0.1, 5.0, 16.0, 35.0, 80.0], soft=[0.3, 0.25, 0.25],
    dem=[("copernicus", {})],
    dem_note="GLO-30 smooths the granite summit: Low's Peak comes out at 4,046 m, 49 m low, 79 m from the "
             "surveyed point; lifted to 4,095 m.",
    snow=None,
    water=None,
    route_bbox=(6.020, 116.530, 6.090, 116.575),
    places={
        "timpohon": (6.02970, 116.54707),         # Timpohon Gate (OSM node 10089329221; trail way 1102567817)
        "layang": (6.04639, 116.56065),           # junction with the Mesilau trail by Pondok Layang-Layang (OSM)
        "laban_rata": (6.05901, 116.56587),       # Laban Rata (OSM way 438483178)
        "ranau": (6.06192, 116.56775),            # Ranau Trail, the post-2015 summit trail (OSM way 564319202)
        "sayat": (6.06566, 116.56554),            # Sayat-Sayat Check Point (OSM way 1528363198)
        "lows": (6.07507, 116.55870),             # Low's Peak (OSM)
    },
    legs=[("osm", ["timpohon", "layang", "laban_rata", "ranau", "sayat", "lows"])],
    prefer=r"Timpohon|Summit Trail|Ranau",
    avoid=r"Mesilau|Liwagu|Bukit Ular|Mempening",
    trail_name="Ranau Trail",
    camps=[("Timpohon Gate", "timpohon", 1866), ("Pondok Layang-Layang", "layang", 2702),
           ("Laban Rata", "laban_rata", 3272), ("Sayat-Sayat", "sayat", 3668)],
    clock=[(0, 10.0), ("Laban Rata", 15.0), (("Laban Rata", 0.001), 26.5), ("Sayat-Sayat", 27.75), (1, 29.67)],
    tz=8.0, date="04-15",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap paths: Timpohon Summit Trail, Summit Trail to Panalaban, Ranau Trail, Kinabalu "
                   "Summit Trail to Low's Peak", "Heights: Timpohon Gate 1,866 m, Laban Rata 3,272 m, Sayat-Sayat "
                   "3,668 m, Low's Peak 4,095.2 m (Sabah Parks figures quoted by mountkinabalutours.com, "
                   "sohikers.com); Pondok Layang-Layang 2,702 m (OSM)",
                   "Day 1: start about 10:00, about 5 h to Laban Rata; day 2: leave 02:30, Sayat-Sayat (\"about an "
                   "hour above the huts\") about 03:45, Low's Peak about 05:30 to 06:00, before sunrise "
                   "(sohikers.com, outestapp.com, river-junkie.com, mountkinabalutours.com)"],
)

# ---------------------------------------------------------------------------
PEAKS["carstensz"] = dict(
    name="Carstensz Pyramid", localName="Puncak Jaya", country="Indonesia", country_code="ID", region="Oceania",
    # Summit: 7summits.com waypoint table (-4.07883, 137.15947), mountainguides.pro (S 04°04.733 E 137°09.572);
    # 4,884 m. The OSM peak node (1248787509) lies 95 m further west.
    lat=-4.07883, lon=137.15947, elevation=4884, minutes=90, biome="alpine", start_elevation=4250,
    # Lakes Valley (Lembah Danau-Danau): the old base camp "among the tarns at around 4,250 m", about 1.5 km
    # from today's Yellow Valley camp on the old track over a col at about 4,340 m (7summits.com). The observer
    # stands on that track (OSM way 507053841) in the tarn valley, 4,241 m in GLO-30.
    view=dict(name="Lakes Valley", lat=-4.06823, lon=137.16548, eye=2.0),
    frame=dict(fov=88.0, horizon_y=700, summit_y=230, summit_x=1038),
    bands=[0.05, 0.5, 4.0, 12.0, 40.0], soft=[0.3, 0.25, 0.25],
    dem=[("copernicus", {})],
    dem_note="GLO-30 smears the steep limestone summit ridge to 4,790 m, 94 m low (24 m from the surveyed "
             "point); lifted to 4,884 m. The ridge's towers and notches are below the grid's resolution.",
    snow=None,
    water=None,
    route_bbox=(-4.110, 137.130, -4.050, 137.210),
    places={
        "lakes": (-4.07016, 137.16586),           # old base camp in the tarn valley, on the old track (OSM way 507053841)
        "col": (-4.07380, 137.16686),             # col on the old track, 4,348 m in GLO-30 (7summits: about 4,340 m)
        "bc": (-4.07296, 137.15979),              # Yellow Valley Base Camp (7summits.com; OSM node 13229920101)
        "foot": (-4.07503, 137.15963),            # foot of the north face (7summits.com)
        "ridge": (-4.07770, 137.15631),           # summit ridge gained at its western end (7summits.com)
        "summit": (-4.07883, 137.15947),          # Puncak Jaya / Carstensz Pyramid (7summits.com)
    },
    legs=[("osm", ["lakes", "col", "bc"]), ("line", ["bc", "foot", "ridge", "summit"])],
    snap_tol=60.0,
    trail_name="Normal Route",
    camps=[("Lakes Valley camp", "lakes", 4250), ("Col", "col", 4340), ("Yellow Valley Base Camp", "bc", 4270),
           ("Foot of the north face", "foot", None), ("Summit ridge", "ridge", None)],
    clock=[(0, 1.0), ("Yellow Valley Base Camp", 2.0), ("Summit ridge", 6.0), (1, 7.5)], tz=9.0, date="08-15",
    attribution=["copernicus", "osm", "eastasia_carstensz"],
    trail_sources=["Old track from the Lakes Valley camp over the col to the Yellow Valley: OpenStreetMap path "
                   "(way 507053841), matching the 7summits.com description (about 1.5 km, col at about 4,340 m, "
                   "tarns at about 4,250 m)",
                   "North face and summit ridge: no climbing route is mapped in OpenStreetMap; straight legs between "
                   "the published waypoints of the Normal (Harrer) Route (7summits.com waypoint table, derived from "
                   "seven recorded GPS tracks), draped on the DEM",
                   "Yellow Valley Base Camp 4,270 m (7summits.com: two terrain models and the median of seven "
                   "climbers' barometers)",
                   "Times: the Lakes camp adds about an hour to the walk to the face (Alan Arnette, Carstensz FAQ, "
                   "quoted in search results); from the Yellow Valley, headlamps on at 02:00, the ridge at "
                   "sunrise, summit 07:30 (M. Milewski, UConn Magazine 2020, climb of 15 August 2019)"],
)
