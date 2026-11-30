"""Batch 'europe': Arthur's Seat, Observation Hill, Ben Nevis, Mont Blanc, Vinson.
See __init__.py for the config format and starter.py for the conventions."""

ATTRIBUTION = {
    "europe_7summits_vinson": "Vinson camp waypoints: 7summits.com (H. Kikstra, Normal route waypoint table)",
}

PEAKS = {}

# ---------------------------------------------------------------------------
PEAKS["arthurs-seat"] = dict(
    name="Arthur's Seat", country="United Kingdom", country_code="GB", region="Europe",
    # OSM node 31209291 (ele 251); Wikipedia 251 m
    lat=55.94407, lon=-3.16160, elevation=251, minutes=15, biome="highland", start_elevation=40,
    # Regent Road on the south flank of Calton Hill, by the Burns Monument and Regent Road Park: the
    # postcard view over Holyrood (Palace, Parliament) to Arthur's Seat and Salisbury Crags
    view=dict(name="Regent Road, Calton Hill", lat=55.95330, lon=-3.17830, eye=1.7),
    frame=dict(fov=60.0, horizon_y=620, summit_y=320, summit_x=760),
    bands=[0.05, 0.7, 4.0, 15.0, 40.0], soft=[0.2, 0.25, 0.25],
    dem=[("copernicus", {})],
    # GLO-30 rounds the summit knob to ~232 m; within 180 m the data's highest point is the Nether Hill
    # (237 m on the map) to the south, so search close to the surveyed summit and lift it with a tight falloff
    summit_search_m=60.0, lift_sigma=60.0,
    dem_note="GLO-30 smooths the 251 m summit knob to about 232 m; the lift is centred on the data's summit "
             "20 m from the surveyed point, with a 60 m falloff so the Nether Hill to the south is untouched.",
    snow=None,
    water=None,
    route_bbox=(55.935, -3.180, 55.956, -3.150),
    places={
        "palace": (55.95174, -3.17325),            # Holyrood Park information board by the Palace (OSM node 3173421381)
        "drydam": (55.94810, -3.16150),            # floor of the Dry Dam between Lang Rig and Whinny Hill, which
                                                   # opens north between Haggis Knowe and St Anthony's Chapel
                                                   # (OSM nodes 258022769, 3798302142; HES Holyrood Park plan)
        "col": (55.94463, -3.15928),               # saddle below the summit (OSM viewpoint node 10765920705)
        "summit": (55.94407, -3.16160),            # Arthur's Seat (OSM node 31209291)
    },
    legs=[("osm", ["palace", "drydam", "col", "summit"])],
    trail_name="Dry Dam path",
    camps=[("Holyrood Palace", "palace", None), ("The Dry Dam", "drydam", None), ("Summit saddle", "col", None)],
    clock=[(0, "sunset-0.75"), (1, "sunset")], tz=1.0, date="09-20",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap paths of the Dry Dam route (Historic Environment Scotland, Holyrood Park "
                   "plan: \"the principal route to the summit\"): from the Palace past St Margaret's Loch, up the "
                   "Dry Dam to the saddle and the summit rocks",
                   "Clock: 45 minutes from the Palace to the summit (tourli.com, cityexplorerstours.com), timed to "
                   "reach the top at sunset, a popular Edinburgh evening walk"],
)

# ---------------------------------------------------------------------------
PEAKS["observation-hill"] = dict(
    name="Observation Hill", country="Antarctica", country_code="AQ", region="Antarctica",
    # OSM node 4244029090 (ele 230); Wikipedia: 230 m, 77.85 S 166.69 E
    lat=-77.85212, lon=166.69446, elevation=230, minutes=15, biome="polar", start_elevation=30,
    # Hut Point Ridge, on the OSM footway "Hut Point Ridge Loop" just north of Discovery Hut (Wikipedia
    # 77.845825 S 166.641697 E): Winter Quarters Bay's sea ice below, McMurdo Station beyond, Ob Hill behind
    view=dict(name="Hut Point Ridge", lat=-77.84252, lon=166.64599, eye=1.7),
    frame=dict(fov=44.0, horizon_y=640, summit_y=290, summit_x=880),
    bands=[0.05, 0.7, 6.0, 25.0, 60.0], soft=[0.2, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=None,
    water=None,
    route_bbox=(-77.856, 166.640, -77.840, 166.700),
    places={
        "mainst": (-77.84461, 166.66429),          # west end of Main Street, McMurdo Station (OSM way node)
        "trailhead": (-77.84819, 166.67817),       # start of the OSM way "Observation Hill Trail" (way end in town)
        "summit": (-77.85212, 166.69452),          # end of the OSM trail at the summit cross
    },
    legs=[("osm", ["mainst", "trailhead", "summit"])],
    prefer=r"Main Street|Observation Hill Trail|Ob Hill Trail",
    trail_name="Observation Hill Trail",
    camps=[("McMurdo Station, Main Street", "mainst", None), ("Ob Hill trailhead", "trailhead", None)],
    clock=[(0, 16.5), (1, 17.08)], tz=13.0, date="12-29",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap: Main Street through McMurdo Station (\"a 0.5 mile walk down the main street\", "
                   "SummitPost), then the footway \"Observation Hill Trail\" from behind the Byrd Field Center to "
                   "the summit cross",
                   "Clock (NZDT, UTC+13, McMurdo's time zone): 15 minutes through town and 20 minutes up the "
                   "summit trail on 29 December (H. Glazer, 2016); a 25-minute hike back in time for dinner "
                   "(Glacier Explorer blog, 2013)"],
)

# ---------------------------------------------------------------------------
PEAKS["ben-nevis"] = dict(
    name="Ben Nevis", localName="Beinn Nibheis", country="United Kingdom", country_code="GB", region="Europe",
    # OSM node 8870212 (via Nominatim); Ordnance Survey height 1,345 m
    lat=56.79686, lon=-5.00353, elevation=1345, minutes=25, biome="highland", start_elevation=20,
    # the Road to the Isles at the west end of Corpach, by the "Annat View" bus stop (OSM node 562716760), on the
    # shore where Loch Eil meets Loch Linnhe. From Corpach village, the sea lock and Banavie, GLO-30 puts the
    # summit 0.1-0.4 deg behind the shoulder of Carn Dearg; from Annat it just clears it.
    view=dict(name="Corpach, Annat shore", lat=56.84324, lon=-5.13807, eye=1.7),
    frame=dict(fov=50.0, horizon_y=660, summit_y=300, summit_x=720),
    bands=[0.1, 3.0, 8.0, 25.0, 70.0], soft=[0.3, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=None,
    water=dict(kind="sea", level=0.0, max_m=5000.0),
    route_bbox=(56.790, -5.090, 56.825, -4.995),
    places={
        "vc": (56.81002, -5.07574),                # footbridge over the River Nevis at the Glen Nevis Visitor Centre (OSM way 485095338)
        "yhjunction": (56.80212, -5.05875),        # Youth Hostel path joins the Mountain Path (OSM node 9802123)
        "lochan": (56.80617, -5.03632),            # Halfway Lochan junction, North Face path branches off (OSM node 8871677)
        "summit": (56.79686, -5.00353),            # Ben Nevis trig point (OSM node 8870212)
    },
    legs=[("osm", ["vc", "yhjunction", "lochan", "summit"])],
    prefer=r"Ben Nevis Mountain Path",
    avoid=r"North Face Path|Cow Hill|Outlandia",
    trail_name="Mountain Track",
    camps=[("Glen Nevis Visitor Centre", "vc", 20), ("Halfway Lochan", "lochan", 570)],
    clock=[(0, 8.0), ("Halfway Lochan", 9.75), (1, 12.25)], tz=1.0, date="07-15",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap: the \"Ben Nevis Mountain Path\" ways from the Glen Nevis Visitor Centre footbridge "
                   "over the River Nevis, past the Youth Hostel path junction and the Halfway Lochan junction (where "
                   "the North Face path branches off), up the zigzags to the summit trig point",
                   "Heights: Ordnance Survey 1,345 m summit; visitor centre 20 m and the Halfway Lochan junction "
                   "570 m (lovefromscotland.co.uk and globalsummitguide.com route guides)",
                   "Clock (BST, summer): start 08:00 (the visitor centre car park fills by 8 am on summer weekends), "
                   "1.5-2 h to the Halfway Lochan, about 4-4.5 h to the summit (lovefromscotland.co.uk, "
                   "'Climbing Ben Nevis', stage times)"],
)

# ---------------------------------------------------------------------------
PEAKS["mont-blanc"] = dict(
    name="Mont Blanc", localName="Mont Blanc / Monte Bianco", country="France", country_code="FR", region="Europe",
    # OSM node 281399025 (ele 4807.3); Haute-Savoie surveys: 4,807.3 m (2025, Wikipedia), 4,807.47 m (2026)
    lat=45.83271, lon=6.86517, elevation=4807, minutes=60, biome="alpine", start_elevation=2412,
    # the terrace of the Refuge du Lac Blanc (OSM way 262228030, via Nominatim) on the lake's south-east shore;
    # from the lake's west and north shores GLO-30 hides Mont Blanc behind the lake's southern rim
    view=dict(name="Refuge du Lac Blanc", lat=45.98169, lon=6.89190, eye=1.7),
    frame=dict(fov=56.0, horizon_y=640, summit_y=300, summit_x=700),
    bands=[0.1, 4.0, 22.0, 40.0, 80.0], soft=[0.3, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=dict(line=3000, amp=150, wavelength_m=1800, slope_lo=32, slope_max=50, slope_m_per_deg=35,
              sun_az=180, aspect_m=150, seed=17),
    water=None,
    route_bbox=(45.825, 6.800, 45.880, 6.870),
    places={
        "nid": (45.856047, 6.799556),              # Refuge du Nid d'Aigle at the tramway terminus (FFCAM)
        "teterousse": (45.85493, 6.81755),         # Refuge de Tête Rousse 3165 (OSM way 246399018; FFCAM agrees)
        "couloir": (45.85454, 6.82452),            # Grand Couloir crossing (OSM node 858029428)
        "gouter": (45.85109, 6.83060),             # Refuge du Goûter 3815 (OSM way 246399016; FFCAM agrees)
        "dome": (45.84258, 6.84347),               # Dôme du Goûter 4304 (OSM node 3559071817), camp marker only
        "vallot": (45.83909, 6.85218),             # Refuge Vallot (OSM way 117546967)
        "bosses": (45.83606, 6.85460),             # Grande Bosse 4513 (OSM node 7164818517)
        "summit": (45.83271, 6.86517),             # Mont Blanc 4807.3 (OSM node 281399025)
    },
    legs=[("osm", ["nid", "teterousse", "couloir", "gouter", "vallot", "bosses", "summit"])],
    prefer=r"Bosses|Go[uû]ter|T[eê]te Rousse|Aigle",
    avoid=r"Grands? Mulets|Rognes|Tricot|Miage",
    trail_name="Goûter Route",
    camps=[("Nid d'Aigle", "nid", 2412), ("Tête Rousse Hut", "teterousse", 3165), ("Goûter Hut", "gouter", 3815),
           ("Dôme du Goûter", "dome", 4304), ("Vallot Refuge", "vallot", 4362), ("Arête des Bosses", "bosses", 4513)],
    clock=[(0, 8.1), ("Tête Rousse Hut", 10.1), ("Goûter Hut", 12.6), (("Goûter Hut", 0.001), 27.0),
           ("Dôme du Goûter", 28.5), (1, 31.5)],
    tz=2.0, date="07-20",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap paths of the Goûter route: Nid d'Aigle, the Rognes path to Tête Rousse, the Grand "
                   "Couloir and the Goûter ridge to the Goûter Hut, the glacier route past the Dôme du Goûter and "
                   "the Vallot hut, and the path \"Les Bosses\" to the summit",
                   "Hut positions and heights: OpenStreetMap, cross-checked with the FFCAM hut pages (Tête Rousse "
                   "3,165 m, Goûter 3,815 m); Dôme du Goûter 4,304 m and Grande Bosse 4,513 m from OSM; Vallot hut "
                   "4,362 m (published guides); Nid d'Aigle terminus and refuge 2,412 m (Tramway du Mont-Blanc, 2026)",
                   "Clock (CEST): the climbers' tram reaches the Nid d'Aigle at 08:05 (Tramway du Mont-Blanc 2026 "
                   "timetable; Petzl Foundation: climbers leave the Nid d'Aigle around 8 am); 2 h to Tête Rousse and "
                   "4 h 30 to the Goûter Hut, then leave the hut at 03:00, Dôme du Goûter 1 h 30 later and the "
                   "summit 4 h 30 after leaving (barrabes.com route guide)"],
)

# ---------------------------------------------------------------------------
PEAKS["vinson"] = dict(
    name="Mount Vinson", country="Antarctica", country_code="AQ", region="Antarctica",
    # summit: 7summits.com waypoint table (-78.52558, -85.61596); Wikipedia 78°31'31.74"S 85°37'1.73"W agrees
    lat=-78.52558, lon=-85.61596, elevation=4892, minutes=120, biome="polar", start_elevation=2110,
    # On the Nimitz Glacier, 28 km west of the summit, below the mouth of the Branscomb Glacier.
    # From Vinson Base Camp itself the summit only just shows over the closer west-face ridges (the 6-7.5 km
    # ridges stand 0.5-1.3 deg higher in GLO-30; climbers describe seeing the peak "at the top of its ridge"),
    # so the scene is drawn from the open glacier further west, a point picked by a viewpoint scan (GLO-30 line of
    # sight to the route) where the summit tops the massif; no named place west of the range gives this view.
    view=dict(name="Nimitz Glacier", lat=-78.57158, lon=-86.84737, eye=1.7),
    frame=dict(fov=42.0, horizon_y=640, summit_y=320, summit_x=820),
    bands=[0.1, 10.0, 40.0, 70.0, 120.0], soft=[0.3, 0.25, 0.25],
    dem=[("copernicus", {})],
    # ice everywhere except rock steeper than about 40 degrees (the renderer draws the cap from the landscape)
    snow=dict(line=0, amp=0, slope_lo=40, slope_max=55, slope_m_per_deg=600, seed=21),
    water=None,
    route_bbox=(-78.540, -86.010, -78.485, -85.600),
    places={
        # 7summits.com Normal route waypoint table (WGS84)
        "bc": (-78.53397, -85.99994),              # Vinson Base Camp
        "low": (-78.50526, -85.79392),             # Low Camp
        "ropes0": (-78.49015, -85.80038),          # Fixed Ropes Start
        "ropes1": (-78.49189, -85.74392),          # Fixed Ropes Top
        "high": (-78.49365, -85.73800),            # High Camp
        "saddle": (-78.52197, -85.61469),          # Summit Saddle
        "summit": (-78.52558, -85.61596),          # Mount Vinson summit
    },
    legs=[("line", ["bc", "low", "ropes0", "ropes1", "high", "saddle", "summit"])],
    trail_name="Normal Route (Branscomb Glacier)",
    camps=[("Vinson Base Camp", "bc", 2110), ("Low Camp", "low", 2780), ("Fixed ropes", "ropes0", 3100),
           ("High Camp", "high", 3770), ("Summit Saddle", "saddle", 4600)],
    clock=[(0, 11.0), ("Low Camp", 16.0), (("Low Camp", 0.001), 34.0), ("High Camp", 39.5),
           (("High Camp", 0.001), 57.5), (1, 63.5)],
    tz=-3.0, date="12-13",
    attribution=["copernicus", "europe_7summits_vinson"],
    trail_sources=["No route is mapped in OpenStreetMap: straight legs between the 7summits.com Normal route "
                   "waypoints (Base Camp, Low Camp, Fixed Ropes Start and Top, High Camp, Summit Saddle, summit), "
                   "draped on Copernicus GLO-30",
                   "Camp heights: 7summits.com route guide (Base Camp ~2,110 m, Low Camp ~2,780 m, High Camp "
                   "~3,770 m, fixed ropes 3,100 m, Summit Saddle 4,600 m)",
                   "Clock (Chilean time, UTC-3, as used by the Antarctic camps): Base Camp left mid-morning and "
                   "Low Camp reached in about 5 h (Monkey's Tale 2019: 4.5-5 h; Sultan of Snow 2010: 4.5 h); Low "
                   "to High Camp 5.5 h (Sultan of Snow 2010); summit day leaves High Camp at 09:30 (Sultan of "
                   "Snow 2010) and takes about six hours up (Madison Mountaineering 2024/25; summit at 15:25 "
                   "local time, Madison 2025)"],
)
