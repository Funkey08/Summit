"""Batch "latam": Huayna Picchu, Nevado de Toluca, Rucu Pichincha, Cotopaxi and Pico de Orizaba.
See __init__.py for the config format. Only the starter attribution keys are used."""

ATTRIBUTION = {}

PEAKS = {}

# ---------------------------------------------------------------------------
PEAKS["huayna-picchu"] = dict(
    name="Huayna Picchu", localName="Wayna Pikchu", country="Peru", country_code="PE", region="South America",
    # Montaña Huayna Picchu, OSM node 1696000048 (ele 2693); 2,693 m: Wikipedia "Huayna Picchu"
    lat=-13.15666, lon=-72.54599, elevation=2693, minutes=15, biome="rainforest", start_elevation=2460,
    # the postcard view from the upper terraces beside the Guardhouse (Casa del Guardián), a few metres from the
    # Funerary Rock (OSM node 13198843223, -13.16539 -72.54471), looking north over the citadel
    view=dict(name="Guardhouse, Machu Picchu", lat=-13.16560, lon=-72.54462, eye=1.7),
    frame=dict(fov=66.0, horizon_y=610, summit_y=315, summit_x=860),
    bands=[0.03, 0.55, 3.0, 12.0, 40.0], soft=[0.25, 0.25, 0.25],
    dem=[("copernicus", {})],
    lift_center="surveyed", lift_sigma=120.0,
    dem_note="GLO-30 loses the steep granite horn: its highest point near the summit is 2,554 m, 159 m north of "
             "the surveyed top, and the surveyed point itself sits at about 2,460 m. The lift is centred on the "
             "surveyed summit (sigma 120 m), so the upper part of the peak's shape is a smooth reconstruction.",
    snow=None,
    water=None,
    route_bbox=(-13.172, -72.552, -13.150, -72.536),
    places={
        "city_gate": (-13.16475, -72.54504),       # Puerta de la Ciudad, the City Gate (OSM node 874540069)
        "sacred_plaza": (-13.16367, -72.54533),    # Plaza Sagrada, the Sacred Plaza (OSM node 5852235125)
        "sacred_rock": (-13.16175, -72.54580),     # Roca Sagrada, the Sacred Rock (OSM node 9726879350)
        "control": (-13.16159, -72.54579),         # Control Montaña Wayna Picchu, the trail gate (OSM node 5942890354)
        "summit": (-13.15666, -72.54599),          # Montaña Huayna Picchu (OSM node 1696000048)
    },
    legs=[("osm", ["city_gate", "sacred_plaza", "sacred_rock", "control", "summit"])],
    trail_name="Huayna Picchu stairs",
    camps=[("City Gate", "city_gate", None), ("Sacred Rock", "sacred_rock", None)],
    clock=[(0, 7.0), (1, 8.0)], tz=-5.0, date="07-15",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap footways from the City Gate across the Sacred Plaza to the Sacred Rock, then the "
                   "stepped Huayna Picchu trail past the control (OSM ways 42871036, 629542957) to the summit. "
                   "The walk from the City Gate is included because the stairs alone (0.9 km) are too short for "
                   "the schema's 120 trail points.",
                   "Summit 2,693 m, the 07:00-08:00 entry slot, the one-hour climb and the May-September dry "
                   "season: Wikipedia 'Huayna Picchu'. Camp heights from the DEM."],
)

# ---------------------------------------------------------------------------
PEAKS["nevado-de-toluca"] = dict(
    name="Nevado de Toluca", localName="Xinantécatl", country="Mexico", country_code="MX", region="North America",
    # Pico del Fraile, the highest point of the crater rim (OSM node 8895922655). 4,680 m: Wikipedia
    # "Nevado de Toluca", which gives 4,640 m for the second summit, Pico del Aguila; GLO-30 agrees on the order
    # (Fraile 4,658 m, Aguila about 4,600 m in the data).
    lat=19.10186, lon=-99.76763, elevation=4680, minutes=25, biome="volcanic", start_elevation=4160,
    # Cerro del Calvario, the hill above Metepec in the Toluca valley (OSM peak, via Nominatim)
    view=dict(name="Cerro del Calvario, Metepec", lat=19.24838, lon=-99.60512, eye=2.0),
    frame=dict(fov=36.0, horizon_y=630, summit_y=300, summit_x=800),
    bands=[0.2, 4.0, 30.0, 50.0, 90.0], soft=[0.25, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=None,
    water=None,
    route_bbox=(19.090, -99.790, 19.160, -99.720),
    places={
        "parking": (19.11899, -99.74874),          # parking at the end of the park road, "Campamento Nevado de
                                                   # Toluca", 4,160 m (outdooractive route 15670978 coordinates)
        "luna": (19.10880, -99.75180),             # Laguna de la Luna: flat lake surface in the DEM, east of the
                                                   # El Ombligo dome (OSM node 1445503342)
        "sol": (19.10900, -99.76240),              # west shore of Laguna del Sol, on OSM footway 380528885
        "fraile_path": (19.10412, -99.76894),      # top of the OSM path "Route Up Nevado de Toluca" (way 496255939)
        "fraile": (19.10186, -99.76763),           # Pico del Fraile (OSM node 8895922655)
    },
    legs=[("osm", ["parking", "luna", "sol", "fraile_path", "fraile"])],
    prefer=r"Route Up",
    trail_name="Pico del Fraile via the crater lakes",
    camps=[("Parking, end of the park road", "parking", 4160), ("Laguna de la Luna", "luna", 4200),
           ("Laguna del Sol", "sol", 4200)],
    clock=[(0, 8.75), (1, 12.0)], tz=-6.0, date="12-10",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap paths from the parking at the end of the park road over the north rim into the "
                   "crater, past Laguna de la Luna and the west shore of Laguna del Sol, then the path 'Route Up "
                   "Nevado de Toluca' (way 496255939) up the sandy west wall to Pico del Fraile",
                   "Parking position and 4,160 m: outdooractive route 'Nevado de Toluca 4680m: Travesía por el Pico "
                   "del Fraile' (Alpenverein Braunau); crater lakes at about 4,200 m: Wikipedia",
                   "Schedule: Ecotura guided day (walking from 08:45, Pico del Fraile around noon); dry season"],
)

# ---------------------------------------------------------------------------
PEAKS["rucu-pichincha"] = dict(
    name="Rucu Pichincha", localName="Ruku Pichincha", country="Ecuador", country_code="EC", region="South America",
    # Rucu Pichincha, OSM node 249414034 (ele 4696); 4,698 m: Wikipedia "Pichincha (volcano)"
    lat=-0.16271, lon=-78.56671, elevation=4698, minutes=25, biome="highland", start_elevation=3945,
    # Bellavista viewpoint on the hill east of the city (OSM node 2987441650), looking west across Quito
    view=dict(name="Bellavista, Quito", lat=-0.19022, lon=-78.47288, eye=2.0),
    frame=dict(fov=56.0, horizon_y=650, summit_y=290, summit_x=760),
    bands=[0.2, 4.0, 14.0, 40.0, 80.0], soft=[0.25, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=None,
    water=None,
    route_bbox=(-0.200, -78.610, -0.150, -78.520),
    places={
        "cruz_loma": (-0.18827, -78.53505),        # Cruz Loma, at the TelefériQo top station (OSM node 346124997, ele 3945)
        "arenal": (-0.16203, -78.56441),           # foot of the sandy final slope, where the route joins the OSM
                                                   # ways "Arenal Subida" / "Arenal Bajada" (377339143, 377339146)
        "summit": (-0.16271, -78.56671),           # Rucu Pichincha (OSM node 249414034)
    },
    legs=[("osm", ["cruz_loma", "summit"])],
    prefer=r"Sendero Cumbre Rucu|Arenal Subida",
    avoid=r"Muerte|Bajada|Ladrillos|Padre Encantado|Guagua|Yanacocha",
    trail_name="Rucu Pichincha from Cruz Loma",
    camps=[("Cruz Loma (TelefériQo)", "cruz_loma", 3945), ("The arenal", "arenal", None)],
    clock=[(0, 8.5), (1, 12.0)], tz=-5.0, date="08-05",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap paths 'Sendero Cumbre Rucu Pichincha', 'Arenal Subida' and the last metres of "
                   "'Arenal Bajada' from Cruz Loma to the summit",
                   "Cruz Loma 3,945 m: OpenStreetMap and the TelefériQo; 3 to 4 hours up from Cruz Loma, páramo "
                   "then a sandy slope and a final scramble: marcaecuador.com and perladelamontana.com; start "
                   "after the first cable cars (hikers advised to arrive before 08:00, TripAdvisor reviews); "
                   "June-September dry season"],
)

# ---------------------------------------------------------------------------
PEAKS["cotopaxi"] = dict(
    name="Cotopaxi", country="Ecuador", country_code="EC", region="South America",
    # Cotopaxi, OSM node 249418469 (ele 5897); 5,897 m: Wikipedia "Cotopaxi"
    lat=-0.68056, lon=-78.43777, elevation=5897, minutes=60, biome="glacier", start_elevation=4600,
    # north shore of Laguna de Limpiopungo (OSM way 169305819), looking south-east across the lagoon
    view=dict(name="Limpiopungo Lagoon", lat=-0.61190, lon=-78.47470, eye=1.7),
    frame=dict(fov=64.0, horizon_y=660, summit_y=270, summit_x=820),
    bands=[0.1, 4.0, 14.0, 40.0, 90.0], soft=[0.25, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=dict(line=5000, amp=80, wavelength_m=1800, slope_lo=30, slope_max=48, slope_m_per_deg=30, seed=21),
    water=dict(kind="lake", probe=(-0.61350, -78.47450), max_m=3000.0, tol=1.0),
    route_bbox=(-0.700, -78.460, -0.640, -78.410),
    places={
        "parking": (-0.65722, -78.43837),          # end of the road 'Vía al Refugio Ribas', the upper parking (OSM way 148012111)
        "refuge": (-0.66383, -78.43844),           # Refugio José Rivas, 4,864 m (OSM way 246109919)
        "upper": (-0.67955, -78.43925),            # top of the OSM climbing path below the crater rim (way 1075548686)
        "summit": (-0.68056, -78.43777),           # Cotopaxi (OSM node 249418469)
    },
    legs=[("osm", ["parking", "refuge", "upper", "summit"])],
    trail_name="North route",
    camps=[("Parking", "parking", 4600), ("Refugio José Rivas", "refuge", 4864), ("Glacier edge", "@elev:5000", 5000),
           ("Yanasacha", "@elev:5600", 5600)],
    clock=[(0, 15.0), ("Refugio José Rivas", 16.0), (("Refugio José Rivas", 0.001), 24.5), (1, 30.5)],
    tz=-5.0, date="01-10",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap paths from the upper parking past Refugio José Rivas and up the north flank to "
                   "the crater rim",
                   "Parking about 4,600 m, 45-60 minutes to the refuge (4,864 m), glacier edge about 5,000 m, "
                   "departure around midnight, 6 to 8 hours up: volcano-guide.com and expedreview.com; start around "
                   "00:30 and summit by about 06:30-07:30: Wikipedia 'Cotopaxi'; Yanasacha rock wall about 5,600 m: "
                   "mountainplanet.com; December-January dry season: cotopaxidaytours.com"],
)

# ---------------------------------------------------------------------------
PEAKS["pico-de-orizaba"] = dict(
    name="Pico de Orizaba", localName="Citlaltépetl", country="Mexico", country_code="MX", region="North America",
    # Pico de Orizaba, OSM node 2441934796 (ele 5636); 5,636 m: outdooractive north route, globalsummitguide.com
    lat=19.03033, lon=-97.26982, elevation=5636, minutes=90, biome="glacier", start_elevation=4260,
    # Tlachichuca, the climbers' town north-west of the volcano where the 4x4s to Piedra Grande start (Nominatim)
    view=dict(name="Tlachichuca", lat=19.11497, lon=-97.41916, eye=2.0),
    frame=dict(fov=44.0, horizon_y=660, summit_y=280, summit_x=800),
    bands=[0.2, 3.0, 24.0, 50.0, 90.0], soft=[0.25, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=dict(line=5000, amp=100, wavelength_m=1800, slope_lo=30, slope_max=48, slope_m_per_deg=30,
              sun_az=180, aspect_m=150, seed=17),
    water=None,
    route_bbox=(19.020, -97.290, 19.080, -97.240),
    places={
        "piedra_grande": (19.05819, -97.26990),    # start of the OSM path "Ruta normal (F)" at Refugio Piedra Grande
        "summit": (19.03033, -97.26982),           # Pico de Orizaba (OSM node 2441934796)
    },
    legs=[("osm", ["piedra_grande", "summit"])],
    prefer=r"Ruta normal",
    avoid=r"cara sur",
    trail_name="Jamapa Glacier (north route)",
    camps=[("Piedra Grande hut", "piedra_grande", 4260), ("End of the Labyrinth", "@elev:4900", 4900),
           ("Jamapa Glacier", "@elev:5050", 5050), ("Crater rim", "@elev:5582", 5582)],
    clock=[(0, 1.0), (1, 8.0)], tz=-6.0, date="12-15",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap path 'Ruta normal (F)' (way 315838303) from Piedra Grande to the summit",
                   "Heights along the route (hut 4,260 m, end of the Labyrinth about 4,900 m, glacier about "
                   "5,050 m, crater rim 5,582 m): outdooractive 'Pico de Orizaba 5636 m, north route'; departure "
                   "around 1 a.m. and 6 to 9 hours to the summit: globalsummitguide.com, kuluarclimbing.com; "
                   "November-February season"],
)
