"""Batch 'caucasus': Mount Sinai, Damavand, Elbrus and Kazbek. See __init__.py for the config format and
starter.py for worked examples.

Ararat (slot 'ararat', 90 min) is deliberately not configured: its summit lies in the Copernicus GLO-30 tile
N39E044, which is withheld from the public GLO-30 release (Armenia/Azerbaijan), so dem.py would fill the whole
mountain with sea level. It needs a DEM source the pipeline does not have yet (for example GLO-90 for missing
GLO-30 tiles)."""

ATTRIBUTION = {}

PEAKS = {}

# ---------------------------------------------------------------------------
PEAKS["mount-sinai"] = dict(
    name="Mount Sinai", localName="جبل موسى", country="Egypt", country_code="EG", region="Asia",
    # Jebel Musa summit (OSM node 329996453, ele 2285; Wikipedia "Mount Sinai": 2,285 m)
    lat=28.53881, lon=33.97518, elevation=2285, minutes=25, biome="desert", start_elevation=1570,
    # South-west slope of Jebel ed-Deir (Mount Episteme), the mountain north of the monastery, at the height of the
    # hermitage of Saints Galakteon and Episteme, which the monastery describes as having "a commanding view of the
    # summit of Sinai opposite" (sinaimonastery.com). Position chosen from the DEM for line of sight to the summit and
    # the Camel Path. From the valley floor and the town (St Catherine, Nabi Harun, the er-Raha plain) the summit is
    # hidden behind Ras Safsafa's ridge by 1.4 to 3.3 degrees, and the only spots that show both the monastery and the
    # summit (the south flank of Jebel Suna) put Ras Safsafa in front, taller than the summit.
    view=dict(name="Jebel ed-Deir", lat=28.5580, lon=33.9830, eye=2.0),
    frame=dict(fov=66.0, horizon_y=610, summit_y=315, summit_x=640),
    bands=[0.05, 1.5, 5.0, 20.0, 60.0], soft=[0.25, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=None,
    water=None,
    route_bbox=(28.525, 33.955, 28.570, 34.000),
    places={
        "monastery": (28.55594, 33.97694),         # St Catherine's Monastery: foot of the Camel Path and the
                                                   # Steps of Repentance at the monastery wall (OSM ways 111338818,
                                                   # 39865617; St Catherine's Monastery node 2701123706)
        "camel_e": (28.54556, 33.98326),           # Camel Path (Siket El Basha) switchbacks east of the summit
                                                   # (OSM way 39865619, camel=yes, node 392008902)
        "camel_s": (28.53908, 33.97850),           # Camel Path, southernmost bend (OSM way 39865619, node 478198913)
        "elijah": (28.54265, 33.97562),            # Elijah's Basin: end of the Camel Path, foot of the 750 steps
                                                   # (OSM way 34171839, steps, camel=no)
        "summit": (28.53869, 33.97520),            # top of the 750 steps at the summit chapel (OSM)
    },
    legs=[("osm", ["monastery", "camel_e", "camel_s", "elijah", "summit"])],
    trail_name="Camel Path and the 750 Steps",
    camps=[("St Catherine's Monastery", "monastery", 1570), ("Elijah's Basin", "elijah", None)],
    clock=[(0, 2.0), ("Elijah's Basin", 4.25), (1, "sunrise-0.5")], tz=2.0, date="03-20",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap paths: Wadi El Deir and the Camel Path (Siket El Basha, camel=yes) from the "
                   "monastery to Elijah's Basin, then the 750 steps (camel=no) to the summit",
                   "Summit 2,285 m (OSM node, Wikipedia); trailhead at the monastery 1,570 m (Noble Travel and "
                   "sinaihikes.com); Elijah's Basin height from the DEM",
                   "Times: start 01:30-02:00, Elijah's Basin 04:00-04:30, summit 30-45 min before sunrise "
                   "(thisis-egypt.com sunrise guide; nobletravel.com.au)",
                   "Viewpoint: hermitage of Galakteon and Episteme on Jebel ed-Deir, 'a commanding view of the summit "
                   "of Sinai opposite' (sinaimonastery.com); position from the DEM"],
)

# ---------------------------------------------------------------------------
PEAKS["damavand"] = dict(
    name="Damavand", localName="دماوند", country="Iran", country_code="IR", region="Asia",
    # summit: OSM node 25944923 (volcano); height 5,610 m (Wikipedia "Mount Damavand")
    lat=35.95437, lon=52.11034, elevation=5610, minutes=60, biome="volcanic", start_elevation=3050,
    # South shore of the Lar Dam reservoir, west-south-west of the peak (Wikipedia: "View of Damavand from near the
    # Lar Dam"); water level 2,488.5 m from the DEM. From Polour the foothills north of the village rise to 10 degrees
    # and hide all but the top third of the cone (summit at 15 degrees).
    view=dict(name="Lar Lake", lat=35.8950, lon=51.9500, eye=1.7),
    frame=dict(fov=56.0, horizon_y=690, summit_y=262, summit_x=640),
    bands=[0.1, 6.0, 22.0, 45.0, 90.0], soft=[0.3, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=dict(line=4700, amp=200, wavelength_m=1500, slope_lo=28, slope_max=42, slope_m_per_deg=30,
              sun_az=180, aspect_m=250, seed=17),
    water=dict(kind="lake", probe=(35.8968, 51.9560), max_m=8000.0, tol=1.0),
    route_bbox=(35.840, 52.040, 35.960, 52.140),
    places={
        "goosfand": (35.90161, 52.10959),          # Goosfand Sara (Camp 2, Saheb al-Zaman mosque): end of the jeep road
                                                   # and foot of the Khomeh Spur path (OSM ways 125118038, 203845919;
                                                   # shelter way 203845912; damavand-tour.com gives 35.9020, 52.1094)
        "bargah3": (35.93082, 52.10947),           # Bargah-e Sevom (Camp 3): top of the Khomeh Spur path, start of the
                                                   # South Spur path, beside the new hut (OSM ways 203845919, 72515396,
                                                   # hut way 307642862)
        "summit": (35.95428, 52.11032),            # end of the South Spur path at the summit (OSM way 72515400)
    },
    legs=[("osm", ["goosfand", "bargah3", "summit"])],
    prefer=r"یال جنوبی|یال خومه|South Spur|Khomeh",
    avoid=r"ملاخوران|Mollakhoran|یال غربی|West Spur|شمال",
    trail_name="South Route",
    camps=[("Goosfand Sara", "goosfand", 3050), ("Bargah-e Sevom", "bargah3", 4250)],
    clock=[(0, 9.0), ("Bargah-e Sevom", 14.0), (("Bargah-e Sevom", 0.001), 29.0), (1, 36.0)],
    tz=3.5, date="07-20",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap paths: Khomeh Spur (یال خومه) from Goosfand Sara to Bargah-e Sevom, South Spur "
                   "(یال جنوبی) to the summit",
                   "Heights: Goosfand Sara 3,050 m and Bargah-e Sevom new hut 4,250 m (damavand-guide.com itinerary), "
                   "summit 5,610 m (Wikipedia)",
                   "Times: 4 to 6 hours from Goosfand Sara to Bargah-e Sevom; summit day starts about 05:00 and "
                   "reaches the top around midday (damavand-guide.com, damawand.de itineraries)"],
)

# ---------------------------------------------------------------------------
PEAKS["elbrus"] = dict(
    name="Mount Elbrus", localName="Эльбрус", country="Russia", country_code="RU", region="Europe",
    # West summit: OSM node 281936304 (ele 5642); 5,642 m (Wikipedia "Mount Elbrus")
    lat=43.35241, lon=42.43784, elevation=5642, minutes=60, biome="glacier", start_elevation=2350,
    # Peak of Three Seas (Трёх морей, 3,512 m, OSM node 676020320) on the ridge south-west of Azau, 600 m south of
    # the OSM viewpoint "Азау" (node 1835072811), where Azaubashi rises almost to the summit's height just left of
    # it. From the south-east (Cheget, Terskol) the nearer East summit hides or out-tops the West summit; from this
    # ridge the twin summits read as near equals (East 0.13 degrees higher) and the whole south route is in view.
    view=dict(name="Peak of Three Seas, Azau", lat=43.25698, lon=42.41378, eye=2.0),
    frame=dict(fov=70.0, horizon_y=660, summit_y=285, summit_x=600),
    bands=[0.1, 4.0, 18.0, 45.0, 100.0], soft=[0.3, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=dict(line=3700, amp=150, wavelength_m=1800, slope_lo=30, slope_max=48, slope_m_per_deg=35,
              sun_az=180, aspect_m=150, seed=23),
    water=None,
    route_bbox=(43.255, 42.400, 43.360, 42.520),
    places={
        "azau": (43.26632, 42.47997),              # Azau glade, foot of the Elbrus cable car (OSM node 7506872383)
        "mir": (43.28960, 42.46036),               # Mir station, 3,500 m (OSM node 8354087118 "Станция Мир (высота 3500)")
        "barrels": (43.29894, 42.46406),           # Bochki, the Barrels huts at the Garabashi chairlift (OSM node 93717447)
        "garabashi": (43.30441, 42.46034),         # foot of the South trail by the Garabashi hut (OSM ways 201256336,
                                                   # 226056643; Garabashi hut node 7678079406)
        "diesel": (43.31390, 42.45927),            # Diesel Hut, beside the site of the Priyut 11 hut (OSM node 4398608907)
        "south_top": (43.33835, 42.45638),         # top of the South trail, start of the traverse (OSM way 226056654)
        "traverse": (43.34827, 42.44707),          # end of the traverse ("Косая полка") below the saddle (OSM)
        "saddle": (43.35041, 42.44731),            # Saddle of Elbrus, 5,373 m (OSM node 1834897336)
        "summit": (43.35241, 42.43784),            # West summit (OSM)
    },
    legs=[("line", ["azau", "mir", "barrels"]),
          ("osm", ["barrels", "garabashi", "diesel", "south_top", "traverse", "saddle", "summit"])],
    prefer=r"Южная тропа|South trail|Косая полка|Траверс|зомби",
    trail_name="South Route",
    camps=[("Azau", "azau", None), ("Mir station", "mir", 3500), ("The Barrels (Garabashi)", "barrels", 3750),
           ("Diesel Hut", "diesel", 4130), ("Pastukhov Rocks", "@elev:4700", 4700), ("Saddle", "saddle", 5373)],
    clock=[(0, 10.0), ("The Barrels (Garabashi)", 11.0), (("The Barrels (Garabashi)", 0.001), 74.0),
           ("Pastukhov Rocks", 77.5), (1, 82.0)],
    tz=3.0, date="08-05",
    attribution=["copernicus", "osm"],
    trail_sources=["Cable car and chairlift from Azau via Mir station to the Barrels: straight legs between the "
                   "OpenStreetMap station nodes; above the Barrels, OpenStreetMap paths (South trail, the traverse "
                   "'Kosaya polka', the saddle and the final slope to the West summit)",
                   "Heights: Mir 3,500 m, Garabashi 3,750 m (Alpindustria route PDF), Diesel Hut 4,130 m and the "
                   "saddle 5,373 m (OSM ele tags), Pastukhov Rocks 4,700 m (Russia Discovery; placed where the route "
                   "first reaches 4,700 m), summit 5,642 m (Wikipedia); Azau from the DEM",
                   "Times: cable car to the Barrels in the morning; acclimatisation hike and rest day; summit push "
                   "leaves the huts at 02:00 (MountainFYI, Russia Discovery), Barrels to Pastukhov Rocks about "
                   "3.5 h (Alpindustria), summit about 8 h after leaving (7summits.com: 6 to 9 h on foot)"],
)

# ---------------------------------------------------------------------------
PEAKS["kazbek"] = dict(
    name="Kazbek", localName="მყინვარწვერი", country="Georgia", country_code="GE", region="Europe",
    # summit: OSM node 427975406 (ele 5054); 5,054 m is the official Georgian figure (Wikipedia, maspindzeli.ge)
    lat=42.69694, lon=44.51811, elevation=5054, minutes=90, biome="alpine", start_elevation=1830,
    # Car park of the Church of Elijah the Prophet (ელია წინასწარმეტყველის ეკლესია, tagged tourism=attraction) on
    # the slope east of Stepantsminda, at the end of the road up from town (OSM). Gergeti Trinity Church stands on
    # its hill 3.2 km away, 12 degrees left of the summit. From the town centre the church hill hides the route
    # below about 4,200 m (8% of it visible).
    view=dict(name="Stepantsminda, Elijah church", lat=42.65761, lon=44.65973, eye=2.0),
    frame=dict(fov=60.0, horizon_y=690, summit_y=255, summit_x=980),
    bands=[0.1, 3.6, 18.0, 40.0, 80.0], soft=[0.06, 0.25, 0.25],     # near band ends in the dip behind the church
    dem=[("copernicus", {})],
    snow=dict(line=3550, amp=150, wavelength_m=1800, slope_lo=30, slope_max=48, slope_m_per_deg=35,
              sun_az=180, aspect_m=150, seed=21),
    water=None,
    route_bbox=(42.640, 44.490, 42.710, 44.660),
    places={
        "gergeti": (42.66266, 44.63129),           # Gergeti quarter of Stepantsminda (OSM node 930097301)
        "church": (42.66231, 44.62021),            # Gergeti Trinity Church, churchyard entrance (OSM way 1312761858)
        "sabertse": (42.65879, 44.57357),          # Sabertse Pass, 2,940 m (OSM node 13972318839)
        "altihut": (42.66020, 44.55832),           # Sabertse camp / AltiHut, 3,014 m (OSM node 2456173448, way 710523552)
        "bethlemi": (42.67988, 44.53383),          # Bethlemi Hut (Meteo Station), 3,650 m (OSM node 4692548699)
        "plateau": (42.68322, 44.51377),           # glacier plateau route below the summit (OSM way 122221613)
        "saddle": (42.69970, 44.51307),            # top of the plateau route below the summit ridge (OSM way 122221613)
        "summit": (42.69694, 44.51811),            # Kazbek (OSM)
    },
    legs=[("osm", ["gergeti", "church", "sabertse", "altihut", "bethlemi", "plateau", "saddle", "summit"])],
    trail_name="Gergeti Route",
    camps=[("Gergeti, Stepantsminda", "gergeti", None), ("Gergeti Trinity Church", "church", 2170),
           ("Sabertse Pass", "sabertse", 2940), ("AltiHut", "altihut", 3014),
           ("Bethlemi Hut (Meteo Station)", "bethlemi", 3650)],
    clock=[(0, 8.0), ("AltiHut", 14.5), (("AltiHut", 0.001), 32.5), ("Bethlemi Hut (Meteo Station)", 36.5),
           (("Bethlemi Hut (Meteo Station)", 0.001), 74.0), (1, 82.0)],
    tz=4.0, date="07-25",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap paths from Gergeti (Stepantsminda) past Gergeti Trinity Church, over the "
                   "Sabertse Pass and the Gergeti glacier to the Bethlemi hut, and the glacier route to the summit",
                   "Heights: Gergeti Trinity Church 2,170 m (maspindzeli.ge), Sabertse Pass 2,940 m and Bethlemi Hut "
                   "3,650 m (OSM ele tags; KE Adventure), AltiHut 3,014 m (KE Adventure), summit 5,054 m; Gergeti "
                   "from the DEM",
                   "Times: day 1 Stepantsminda through the birch forest and over the Sabertse Pass to AltiHut, day 2 "
                   "AltiHut to the Bethlemi hut, day 3 acclimatisation, day 4 summit push leaving at 02:00 (Kandoo "
                   "Adventures itinerary) and reaching the top about 10:00 (georgia-spirit.com, Georgia Adventure "
                   "Club); walking times from maspindzeli.ge (church to hut 6 to 8 h)"],
)
