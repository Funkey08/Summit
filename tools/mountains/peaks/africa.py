"""Batch 'africa': Toubkal, Teide, Mount Kenya (Point Lenana), Mount Stanley (Margherita Peak).
See __init__.py for the config format and starter.py for the reference style."""

ATTRIBUTION = {}

PEAKS = {}

# ---------------------------------------------------------------------------
PEAKS["toubkal"] = dict(
    name="Jbel Toubkal", localName="جبل توبقال", country="Morocco", country_code="MA", region="Africa",
    # Jbel Toubkal summit (OSM node 87828608, ele 4167)
    lat=31.05983, lon=-7.91494, elevation=4167, minutes=45, biome="alpine", start_elevation=1740,
    # north edge of Imlil, on the approach road (DEM line of sight: the summit shows at the head of the
    # Mizane valley; from the OSM town node, 600 m further south, a spur hides it). Aroumd sits on its
    # spur 1.8 km ahead.
    view=dict(name="Imlil", lat=31.14200, lon=-7.91780, eye=2.0),
    frame=dict(fov=54.0, horizon_y=700, summit_y=250, summit_x=760),
    # the valley walls and side peaks nearer than ~7.4 km (Tichki's ridge, Aguelzim) rise higher in the view
    # than Toubkal: they go in the near band; Afekhoi, Imouzzer and the summit massif form the peak band
    bands=[0.1, 7.4, 15.0, 30.0, 70.0], soft=[0.03, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=None,
    water=None,
    route_bbox=(31.040, -7.950, 31.140, -7.880),
    places={
        "imlil": (31.13682, -7.92076),             # Imlil (OSM node 87828616)
        "aroumd": (31.12587, -7.91706),            # Aroumd (OSM node 3078936779)
        "sidi": (31.09792, -7.91236),              # Sidi Chamarouch shrine village (OSM node 748369069, ele 2350)
        "refuge": (31.06352, -7.93754),            # Refuge CAF du Toubkal / Neltner (OSM way 307322838, ele 3207)
        "tizi": (31.05598, -7.91858),              # Tizi n'Toubkal, col on the summit ridge (OSM node 277903711)
        "summit": (31.05983, -7.91494),            # Jbel Toubkal (OSM node 87828608)
    },
    legs=[("osm", ["imlil", "aroumd", "sidi", "refuge", "tizi", "summit"])],
    prefer=r"Arumd|Sidi Chamarouch|CAF Refuge",
    trail_name="Ikhibi Sud (South Cirque)",
    camps=[("Imlil", "imlil", 1740), ("Aroumd", "aroumd", 1900), ("Sidi Chamharouch", "sidi", 2350),
           ("Toubkal Refuge", "refuge", 3207), ("Tizi n'Toubkal", "tizi", 3950)],
    clock=[(0, 10.0), ("Toubkal Refuge", 16.0), (("Toubkal Refuge", 0.001), 29.0), (1, 32.5)],
    tz=1.0, date="06-15",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap paths: mule track Imlil - Aroumd - Sidi Chamharouch - CAF refuge "
                   "('Arumd-Sidi Chamarouch-CAF Refuge'), then the South Cirque (Ikhibi Sud) path to Tizi n'Toubkal "
                   "and the summit ridge",
                   "Place positions: OpenStreetMap nodes (Imlil, Aroumd, Sidi Chamarouch, Refuge CAF du Toubkal, "
                   "Tizi n'Toubkal, Jbel Toubkal)",
                   "Heights: Imlil 1,740 m, Aroumd 1,900 m, Sidi Chamharouch 2,350 m, refuge 3,207 m, Tizi n'Toubkal "
                   "3,950 m (trailandpass.com Toubkal route guide; refuge and Sidi Chamharouch also on OSM)",
                   "Times: Imlil to the refuge 5-6 h; breakfast 04:30, walking by 05:00, refuge to summit 3-4 h "
                   "(moroccotravelinsider.com Toubkal guide)"],
)

# ---------------------------------------------------------------------------
PEAKS["teide"] = dict(
    name="Pico del Teide", country="Spain", country_code="ES", region="Africa",
    # Teide summit (OSM node 6447099369, ele 3715; IGN 3,715 m)
    lat=28.27269, lon=-16.64227, elevation=3715, minutes=45, biome="volcanic", start_elevation=2348,
    # El Portillo, the north-east gate of Las Cañadas: park trail 6 (OSM way 25344816, node 12902586135), 600 m
    # from its start at the visitor centre, on open ground (at the centre itself buildings and pines in the
    # surface model block the near view). Looking south-west across the caldera floor to Montaña Blanca and the
    # cone; the Montaña Blanca route climbs the face turned towards this view (from Roques de García, the
    # classic postcard, 95 % of it is hidden).
    view=dict(name="El Portillo", lat=28.29949, lon=-16.57777, eye=2.0),
    frame=dict(fov=60.0, horizon_y=690, summit_y=270, summit_x=1000),
    bands=[0.1, 3.0, 14.0, 30.0, 70.0], soft=[0.2, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=None,
    water=None,
    route_bbox=(28.230, -16.660, 28.300, -16.570),
    places={
        "trailhead": (28.25939, -16.60345),        # PNT 7 start on the TF-21 (OSM way 551008899, ref 7)
        "altavista": (28.27408, -16.62955),        # PNT 7 path node at Refugio de Altavista (OSM node 2546508160;
                                                   # refuge way 85423015, ele 3260, is 21 m away)
        "rambleta": (28.27000, -16.63879),         # La Rambleta, upper cable-car station (OSM node 5233294196)
        "summit": (28.27269, -16.64227),           # Teide (OSM node 6447099369)
    },
    legs=[("osm", ["trailhead", "altavista", "rambleta", "summit"])],
    prefer=r"Montaña Blanca|Rambleta|Telesforo|Fortaleza",
    avoid=r"Pico Viejo|Sendero 9",
    trail_name="Montaña Blanca (PNT 7)",
    camps=[("Montaña Blanca trailhead", "trailhead", 2348), ("Altavista Refuge", "altavista", 3260),
           ("La Rambleta", "rambleta", 3555)],
    clock=[(0, 12.5), ("Altavista Refuge", 17.0), (("Altavista Refuge", 0.001), 30.0), ("La Rambleta", 31.0),
           (1, 31.6)],
    tz=1.0, date="08-15",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap paths: PNT 7 Montaña Blanca track and path to La Rambleta (ways 551008899, "
                   "10714321, 25423205, 10714320), PNT 10 Telesforo Bravo to the summit",
                   "Place positions: OpenStreetMap (Refugio de Altavista, La Rambleta, Teide)",
                   "Heights: trailhead 2,348 m at TF-21 km 40.2 (teideinolvidable.com PNT 07 guide), Altavista 3,260 m "
                   "and La Rambleta 3,555 m (OpenStreetMap ele tags), summit 3,715 m (IGN)",
                   "Times: refuge opens at 17:00, almost everyone leaves it at 06:00 for the summit sunrise (Wikiloc trail "
                   "7647052 report); refuge stays include summit access 06:00-09:00 (thesummitgoat.com Teide guide); "
                   "La Rambleta to the summit 40-50 min"],
)

# ---------------------------------------------------------------------------
PEAKS["mount-stanley"] = dict(
    name="Mount Stanley", localName="Margherita Peak", country="Uganda", country_code="UG", region="Africa",
    # Margherita Peak (OSM node 633856924, ele 5109)
    lat=0.38561, lon=29.87295, elevation=5109, minutes=90, biome="glacier", start_elevation=1615,
    # John Matte Hut, where Central Circuit parties spend their second night, looking west up the Bujuku
    # valley: Stanley's glaciers framed by the spurs of Mount Baker (left) and Mount Speke (right), which are
    # nearer and rise higher in the view (DEM line of sight: Margherita itself is visible)
    view=dict(name="John Matte Hut", lat=0.38325, lon=29.92962, eye=2.0),
    frame=dict(fov=58.0, horizon_y=700, summit_y=260, summit_x=800),
    # Baker's and Speke's spurs (up to 5 km) go in the near band, so Stanley is the highest point of its band
    bands=[0.1, 5.3, 12.0, 30.0, 70.0], soft=[0.08, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=dict(line=4650, amp=80, wavelength_m=900, slope_lo=30, slope_max=50, slope_m_per_deg=30, seed=21),
    water=None,
    route_bbox=(0.270, 29.840, 0.420, 30.060),
    places={
        "nyakalengija": (0.34217, 30.04321),       # Nyakalengija Trading Center (OSM node 1393751178), by the RMS office
        "nyabitaba": (0.35813, 29.97893),          # Nyabitaba Hut (OSM node 1394135579, ele 2652)
        "johnmatte": (0.38325, 29.92962),          # John Matte Hut (OSM node 1394135577, ele 3430)
        "bujuku": (0.38482, 29.88793),             # Bujuku Hut (OSM node 1394135569, ele 3962)
        "elena": (0.37302, 29.88238),              # Elena Hut (OSM node 1394135571, ele 4540)
        "summit": (0.38561, 29.87295),             # Margherita (OSM node 633856924)
    },
    legs=[("osm", ["nyakalengija", "nyabitaba", "johnmatte", "bujuku", "elena", "summit"])],
    trail_name="Central Circuit",
    camps=[("Nyakalengija", "nyakalengija", 1615), ("Nyabitaba Hut", "nyabitaba", 2651),
           ("John Matte Hut", "johnmatte", 3430), ("Bujuku Hut", "bujuku", 3962), ("Elena Hut", "elena", 4541)],
    # day 1 to Nyabitaba (about 5 h), day 2 to John Matte (6-7 h), day 3 to Bujuku (5-6 h), day 4 to Elena
    # (5-7 h); summit day leaves Elena between midnight and 02:00 and reaches Margherita 05:00-08:00
    clock=[(0, 9.0), ("Nyabitaba Hut", 14.0), (("Nyabitaba Hut", 0.001), 32.0), ("John Matte Hut", 38.5),
           (("John Matte Hut", 0.001), 56.0), ("Bujuku Hut", 61.5), (("Bujuku Hut", 0.001), 80.0),
           ("Elena Hut", 86.0), (("Elena Hut", 0.001), 98.0), (1, 103.0)],
    tz=3.0, date="01-15",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap paths of the Central Circuit: Nyakalengija - Nyabitaba - Kurt Schafer Bridge - "
                   "John Matte - Bigo Bog - Bujuku - Elena Hut, and the GPS-surveyed Stanley Plateau path from Elena "
                   "Hut to Margherita (OSM ways 138711163 to 138711177)",
                   "Hut positions: OpenStreetMap nodes; hut heights from the Rwenzori Mountaineering Services Central "
                   "Circuit itinerary (rwenzoriexpeditions.com: Nyabitaba 2,651, Bujuku 3,962, Elena 4,541, Margherita "
                   "5,109 m); John Matte 3,430 m from its OpenStreetMap ele tag (itineraries quote 3,380 to 3,505 m; the "
                   "DEM gives 3,416 m at the hut); Nyakalengija 1,615 m (extremetour.pro Central Circuit programme)",
                   "Times: rwenzoritrekkingexpeditions.com 7-day Central Circuit (daily walking hours; summit departure "
                   "from Elena between midnight and 02:00, Margherita between 05:00 and 08:00)"],
)

# ---------------------------------------------------------------------------
PEAKS["mount-kenya"] = dict(
    name="Mount Kenya", localName="Point Lenana", country="Kenya", country_code="KE", region="Africa",
    # Point Lenana, the trekkers' summit (OSM node 612932142, ele 4985). Batian (5,199 m) and Nelion are rock
    # climbs; this climb ends on Lenana, and the elevation is Lenana's.
    lat=-0.15516, lon=37.31776, elevation=4985, minutes=60, biome="savanna", start_elevation=2650,
    # Upper Mackinder Valley on the Sirimon route, 170 m west of the path (4,006 m, DEM), 18 km from the gate:
    # Point Lenana on the skyline at the head of the valley, Batian and Nelion's north face to its right.
    # Standing west of the path keeps the whole route on one side of the viewer (a viewer on the path
    # has the route behind them wrap round from far left to far right of the frame). Batian stands 0.7 km
    # nearer and 4 deg higher, so it goes in the near band (as Nuptse does for Everest) and Lenana is the
    # top of the peak band. Further out (Lake Ellis, the Sirimon gate, the
    # moorland) the summit crown only just clears the nearer ridges, and from the west and north Batian hides
    # or towers over Lenana. Cost: the first 18 km of the route (gate to here) lie behind the viewer.
    view=dict(name="Mackinder Valley", lat=-0.11600, lon=37.29000, eye=2.0),
    frame=dict(fov=58.0, horizon_y=610, summit_y=290, summit_x=640),
    bands=[0.1, 5.0, 12.0, 30.0, 70.0], soft=[0.01, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=dict(line=4750, amp=80, wavelength_m=900, slope_lo=30, slope_max=50, slope_m_per_deg=30, seed=17),
    water=None,
    route_bbox=(-0.200, 37.150, 0.030, 37.340),
    places={
        "gate": (0.00513, 37.24658),               # Sirimon Gate: where the park road (OSM way 230359296, paved)
                                                   # meets the public Sirimon road (way 41446535); DEM 2,647 m
        "oldmoses": (-0.04881, 37.28713),          # Old Moses Camp (OSM way 220440393, ele 3300)
        "shipton": (-0.14136, 37.31482),           # Shipton's Camp (OSM way 230354786)
        "summit": (-0.15516, 37.31776),            # Point Lenana (OSM node 612932142)
    },
    legs=[("osm", ["gate", "oldmoses", "shipton", "summit"])],
    trail_name="Sirimon Route to Point Lenana",
    camps=[("Sirimon Gate", "gate", 2650), ("Old Moses Camp", "oldmoses", 3300), ("Shipton's Camp", "shipton", 4200)],
    # day 1 gate to Old Moses (3-4 h), day 2 Old Moses to Shipton's (6-7 h), summit day leaves Shipton's at
    # 03:00 and reaches Point Lenana about 06:30 for sunrise
    clock=[(0, 11.0), ("Old Moses Camp", 14.5), (("Old Moses Camp", 0.001), 32.0), ("Shipton's Camp", 39.0),
           (("Shipton's Camp", 0.001), 51.0), (1, 54.5)],
    tz=3.0, date="02-01",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap: the Sirimon park road from the gate to Old Moses (way 230359296), then the "
                   "unnamed footpaths over the moorland and up the Mackinder Valley to Shipton's Camp and the "
                   "north-side path to Point Lenana",
                   "Sirimon Gate placed at the end of the public Sirimon road where the paved park road begins: "
                   "DEM 2,647 m against the published 2,650 m, 8.6 km below Old Moses (published about 9 km)",
                   "Camp heights: Sirimon Gate 2,650 m, Old Moses 3,300 m, Shipton's Camp 4,200 m, Point Lenana 4,985 m "
                   "(kenyaexperience.org Sirimon route; bushtroop-safaris.com 3-day Sirimon itinerary)",
                   "Times: gate to Old Moses 3-4 h; Old Moses to Shipton's 6-7 h; wake 02:30, leave 03:00, Point Lenana "
                   "about 06:30 (bushtroop-safaris.com; mountkenyahiking.com)"],
)
