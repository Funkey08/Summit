"""Batch "himalaya": Sigiriya, Ama Dablam, Cho Oyu, K2 and Manaslu.

Manaslu replaces Kangchenjunga in the 120-minute slot: no published position
exists for any camp of Kangchenjunga's southwest-face route (or the north
side), and OpenStreetMap maps none, so that route could not be drawn without
inventing it. Manaslu's normal route has a published GPS track.

See __init__.py for the config format and starter.py for the reference configs.
Every coordinate and height below carries its source in a comment or in the
peak's `trail_sources`.
"""

ATTRIBUTION = {
    "himalaya_dargaud": ("Cho Oyu camp waypoints: GPS positions published by Guillaume Dargaud "
                         "(Roma 8000 expedition, 2000, gdargaud.net)"),
    "himalaya_fkt_manaslu": ("Manaslu route from the published FKT GPS track (T. Andrews, 2024, "
                             "fastestknowntime.com)"),
}

PEAKS = {}

# ---------------------------------------------------------------------------
# Ama Dablam, Southwest Ridge, from Tengboche
PEAKS["ama-dablam"] = dict(
    name="Ama Dablam", localName="आमा दब्लम", country="Nepal", country_code="NP", region="Asia",
    # Wikipedia: 6,812 m, 27°51′40″N 86°51′40″E
    lat=27.8611, lon=86.8611, elevation=6812, minutes=90, biome="alpine", start_elevation=4600,
    # Tengboche (OSM node 274018195, ele 3867), the monastery village on the Everest trail. Pangboche and
    # Dingboche are too close: the summit stands 22-28 degrees up, which the frame's layout cannot hold.
    view=dict(name="Tengboche", lat=27.83581, lon=86.76461, eye=2.0),
    frame=dict(fov=58.0, horizon_y=700, summit_y=235, summit_x=760),
    bands=[0.1, 5.0, 14.0, 30.0, 80.0], soft=[0.3, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=dict(line=5600, amp=150, wavelength_m=1500, slope_lo=30, slope_max=50, slope_m_per_deg=35,
              sun_az=180, aspect_m=120, seed=21),
    water=None,
    route_bbox=(27.830, 86.800, 27.875, 86.875),
    places={
        "bc": (27.85398, 86.82629),            # start of OSM way 457217876 "Southwest Ridge Route" at the
                                               # Ama Dablam Base Camp area (OSM way 36479489, ele 4600)
        "yak": (27.83981, 86.84299),           # Yak Camp (OSM node 13353897160)
        "c1": (27.85273, 86.85128),            # Camp 1 (OSM way 1456070595, centroid)
        "c2": (27.85660, 86.85449),            # Camp 2 (OSM node 13353897506)
        "c3": (27.85970, 86.85750),            # Camp 3 (OSM node 13357969032)
        "summit": (27.86210, 86.86043),        # Ama Dablam (OSM node 477904058)
    },
    legs=[("osm", ["bc", "yak", "c1", "c2", "c3", "summit"])],
    prefer=r"Southwest Ridge",
    trail_name="Southwest Ridge",
    camps=[("Ama Dablam Base Camp", "bc", 4600), ("Yak Camp", "yak", None), ("Camp 1", "c1", 5800),
           ("Camp 2", "c2", 6000), ("Camp 3", "c3", 6300)],
    # SummitPost route guide: base camp to Camp 1 4-8 h, Camp 1 to Camp 2 2-5 h; one camp per day on
    # the summit push; summit from Camp 2. treknepalhimalayas.com: leave Camp 2 around 2 am, summit
    # after six to eight hours.
    clock=[(0, 7.0), ("Camp 1", 13.0), (("Camp 1", 0.001), 32.0), ("Camp 2", 35.5),
           (("Camp 2", 0.001), 50.0), ("Camp 3", 53.5), (1, 57.5)],
    tz=5.75, date="10-25",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap paths: Southwest Ridge Route (ways 457217876, 1481557400, 1456531349) from "
                   "Ama Dablam Base Camp past Yak Camp and Camps 1 to 3 to the summit",
                   "Camp positions: OpenStreetMap; heights: base camp 4,600 m (OpenStreetMap, SummitPost), Camp 1 "
                   "5,800 m and Camp 2 6,000 m (Wikipedia, treknepalhimalayas.com), Camp 3 6,300 m "
                   "(nepaltrekkingtour.com); Yak Camp height from the DEM",
                   "Times: SummitPost SW Ridge route guide (base camp to Camp 1 4-8 h, Camp 1 to Camp 2 2-5 h), "
                   "treknepalhimalayas.com (leave Camp 2 about 02:00, summit 6-8 h later)"],
)

# ---------------------------------------------------------------------------
# K2, Abruzzi Spur, from Concordia
PEAKS["k2"] = dict(
    name="K2", localName="کے ٹو", country="Pakistan", country_code="PK", region="Asia",
    # Wikipedia: 8,611 m, 35°52′57″N 76°30′48″E
    lat=35.8825, lon=76.5133, elevation=8611, minutes=120, biome="glacier", start_elevation=4965,
    # Concordia campsite at the Baltoro / Godwin-Austen glacier junction (OSM node 1407583985, ele 4600)
    view=dict(name="Concordia", lat=35.74162, lon=76.51189, eye=2.0),
    frame=dict(fov=52.0, horizon_y=700, summit_y=240, summit_x=760),
    # Broad Peak's west flank (9-11 km away) stands higher in the sky than K2 from Concordia, so the near band
    # reaches 11.5 km and it becomes the foreground wall (as Nuptse is for Everest from Kala Patthar)
    bands=[0.1, 11.5, 25.0, 50.0, 100.0], soft=[0.05, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=dict(line=5400, amp=150, wavelength_m=1800, slope_lo=32, slope_max=50, slope_m_per_deg=35,
              sun_az=180, aspect_m=120, seed=23),
    water=None,
    route_bbox=(35.700, 76.440, 35.900, 76.580),
    places={
        "bc": (35.83454, 76.50927),            # K2 Base Camp (OSM node 4844636351, ele 4965)
        "abc": (35.85815, 76.54124),           # foot of the spur: OSM path "ABC to Camp 1" (way 896493445) starts here
        "c1": (35.86600, 76.53609),            # Camp 1 (OSM node 8333608341)
        "c2": (35.86849, 76.53295),            # Camp 2 (OSM node 8333608342)
        "c3": (35.87241, 76.53164),            # Camp 3 (OSM node 8333608343)
        "summit": (35.88165, 76.51347),        # K2 (OSM node 13681846534)
    },
    legs=[("osm", ["bc", "abc", "c1"]), ("line", ["c1", "c2", "c3", "summit"])],
    prefer=r"Camp",
    trail_name="Abruzzi Spur",
    camps=[("K2 Base Camp", "bc", 4965), ("Advanced Base Camp", "@elev:5400", 5400), ("Camp 1", "c1", 6050),
           ("Camp 2", "@elev:6700", 6700), ("Camp 3", "@elev:7200", 7200), ("Camp 4, the Shoulder", "@elev:7600", 7600),
           ("The Bottleneck", "@elev:8200", 8200)],
    # chogoriadventure.com section times (BC-ABC 2-3 h, ABC-C1 4-6 h, C1-C2 5-7 h, C2-C3 2-4 h, C3-C4 about 3 h;
    # leave Camp 4 about midnight, Bottleneck 03:00-06:00, summit 10:00-13:00); E. Gilbertson's 2022 trip
    # report (early starts about 04:00, start up the Bottleneck at 23:00, summit about 08:00).
    clock=[(0, 4.0), ("Advanced Base Camp", 6.5), ("Camp 1", 11.5), (("Camp 1", 0.001), 28.0), ("Camp 2", 34.0),
           (("Camp 2", 0.001), 54.0), ("Camp 3", 57.0), (("Camp 3", 0.001), 78.0), ("Camp 4, the Shoulder", 81.0),
           (("Camp 4, the Shoulder", 0.001), 95.5), ("The Bottleneck", 100.0), (1, 106.0)],
    tz=5.0, date="07-25",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap paths from K2 Base Camp up the Godwin-Austen Glacier to the foot of the spur and "
                   "'ABC to Camp 1' (ways 1578270491, 896493445)",
                   "Above Camp 1 no route is mapped: straight legs through the OpenStreetMap camp nodes (Camps 1-3) to "
                   "the summit, draped on the DEM",
                   "Heights: base camp 4,965 m (OpenStreetMap); Advanced Base Camp where the spur begins at 5,400 m "
                   "(Wikipedia, K2); Camp 1 6,050 m, Camp 2 6,700 m, Camp 3 7,200 m, Camp 4 7,600 m (alanarnette.com); "
                   "Bottleneck 8,200 m (chogoriadventure.com). Camps 2-4 and the Bottleneck are placed where the route "
                   "reaches those heights, because the DEM reads about 270 m lower at the mapped Camp 2 and 3 nodes",
                   "Times: chogoriadventure.com Abruzzi section times and summit-day example; E. Gilbertson, "
                   "cascadeclimbers.com trip report, 28 July 2022"],
)

# ---------------------------------------------------------------------------
# Cho Oyu, Northwest Ridge (Tibet)
PEAKS["cho-oyu"] = dict(
    name="Cho Oyu", localName="ཇོ་བོ་དབུ་ཡ", country="China", country_code="CN", region="Asia",
    # Wikipedia: 8,188 m, 28°05′39″N 86°39′39″E
    lat=28.0942, lon=86.6608, elevation=8188, minutes=120, biome="glacier", start_elevation=5730,
    # Tingri town (Gangga), on the plateau 54 km north (Wikipedia: 28°34′52″N 86°36′36″E). The classic Tibet-side
    # view; it shows the NW-ridge route, which the Gokyo views from Nepal hide behind the mountain. The Chinese Base
    # Camp (Dargaud GPS 28.27292, 86.59717) was tried too: a moraine hill hides most of the peak from there.
    view=dict(name="Tingri", lat=28.581, lon=86.610, eye=2.0),
    frame=dict(fov=20.0, horizon_y=690, summit_y=260, summit_x=840),
    bands=[0.2, 35.0, 75.0, 110.0, 160.0], soft=[0.3, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=dict(line=5800, amp=150, wavelength_m=1800, slope_lo=30, slope_max=48, slope_m_per_deg=35,
              sun_az=180, aspect_m=150, seed=27),
    water=None,
    route_bbox=(28.070, 86.560, 28.250, 86.720),
    places={
        # GPS fixes published by G. Dargaud (Roma 8000 expedition, Sept 2000), UTM zone 45R, converted to WGS84
        "abc": (28.12169, 86.59942),           # Base Camp (= ABC), 460658/3110747, 5730 m
        "c1": (28.10664, 86.62577),            # Camp 1, 463241/3109072, 6430 m
        "c2": (28.10351, 86.64330),            # Camp 2, 464962/3108720, 7129 m
        "c3": (28.10132, 86.65045),            # Camp 3, 465663/3108476, 7522 m
        "plateau": (28.09585, 86.66098),       # summit plateau high point reached, 466696/3107867, 8186 m
        "summit": (28.09675, 86.65963),        # Cho Oyu (OSM node 288180659)
    },
    legs=[("line", ["abc", "c1", "c2", "c3", "plateau", "summit"])],
    trail_name="Northwest Ridge",
    camps=[("Advanced Base Camp", "abc", 5730), ("Camp 1", "c1", 6430), ("Ice cliff", "@elev:6700", 6700),
           ("Camp 2", "c2", 7129), ("Camp 3", "c3", 7522), ("Summit plateau", "plateau", 8100)],
    clock=[(0, 8.0), ("Camp 1", 11.5), (("Camp 1", 0.001), 32.0), ("Camp 2", 37.0), (("Camp 2", 0.001), 57.0),
           ("Camp 3", 60.0), (("Camp 3", 0.001), 73.0), ("Summit plateau", 78.5), (1, 80.0)],
    tz=5.75, date="09-24",
    attribution=["copernicus", "himalaya_dargaud", "osm_places"],
    trail_sources=["No climbing route is mapped in OpenStreetMap: straight legs between the GPS fixes of Advanced Base "
                   "Camp and Camps 1-3 published by G. Dargaud (Roma 8000 expedition, 2000), draped on the DEM",
                   "Ice cliff placed where the route reaches 6,700 m (globalsummitguide.com: ~100 m ice cliff at about "
                   "6,700 m); summit plateau at Dargaud's GPS high point; summit from OpenStreetMap",
                   "Times in Nepal time, which Tibet-side expeditions keep (SummitClimb 2011, Adventure Peaks 2009 "
                   "dispatches): ABC to Camp 1 3 h 15, Camp 1 to Camp 2 5 h, Camp 2 to Camp 3 3 h (Dargaud); leave "
                   "Camp 3 about 01:00, summit 07:00-10:00 (Satori Adventures), plateau to summit about an hour "
                   "(SummitClimb 2011)"],
)

# ---------------------------------------------------------------------------
# Sigiriya (Lion Rock), the stair route from the western entrance
PEAKS["sigiriya"] = dict(
    name="Sigiriya", localName="සීගිරිය", country="Sri Lanka", country_code="LK", region="Asia",
    # Wikipedia: 07°57′25″N 80°45′35″E, elevation 349 m
    lat=7.9569, lon=80.7597, elevation=349, minutes=15, biome="rainforest", start_elevation=198,
    # on the western approach, just outside the western entrance to the royal gardens (OSM footway 23811160)
    view=dict(name="Sigiriya water gardens, western entrance", lat=7.95805, lon=80.75080, eye=1.7),
    frame=dict(fov=56.0, horizon_y=690, summit_y=270, summit_x=800),
    bands=[0.05, 0.45, 3.0, 15.0, 40.0], soft=[0.2, 0.25, 0.25],
    dem=[("copernicus", {})],
    lift_center="surveyed", lift_sigma=110.0,
    dem_note="GLO-30 smears the sheer-sided granite inselberg into a low dome (293 m against 349 m, highest "
             "point on the north side); the lift is centred on the surveyed summit with a wide falloff.",
    snow=None,
    water=None,
    route_bbox=(7.945, 80.745, 7.970, 80.770),
    places={
        "west": (7.95796, 80.75143),           # western entrance: Talkotta Road meets the garden axis (OSM)
        "boulder": (7.95715, 80.75695),        # boulder gardens, end of the garden axis (OSM footway 267800810)
        "wall": (7.95635, 80.75929),           # foot of the steps to the Mirror Wall gallery (OSM steps 23811158)
        "paw": (7.95788, 80.76000),            # Lion's Paw Terrace (OSM way 267803103)
        "summit": (7.95666, 80.75993),         # Sigiriya (OSM node 4366143463)
    },
    legs=[("osm", ["west", "boulder", "wall", "paw", "summit"])],
    trail_name="Lion Staircase",
    # Only the garden-level stops are listed as camps: on the rock itself the lifted DEM reads too high (the
    # Mirror Wall gallery and the Lion's Paw Terrace, about halfway up, come out at 320-340 m).
    camps=[("Western entrance", "west", 198), ("Boulder gardens", "boulder", None)],
    # Grounds open about 07:00 (sigiriya.com); traveltriangle.com: boulder garden about 15 min from the gate,
    # Mirror Wall 35-40 min, Lion's Paw 45-60 min, summit palace 60-85 min
    clock=[(0, 7.0), ("Boulder gardens", 7.25), (1, 8.2)], tz=5.5, date="02-15",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap paths and steps from the western entrance along the water-garden axis, through the "
                   "boulder gardens, up the Mirror Wall gallery to the Lion's Paw Terrace and the summit palace "
                   "(the visitor route described by sigiriya.com)",
                   "Western entrance height from the DEM (198 m); summit 349 m (Wikipedia)",
                   "Times: traveltriangle.com stop-by-stop times from the gate; opening hours from sigiriya.com"],
)

# ---------------------------------------------------------------------------
# Manaslu, Northeast Face normal route (replaces Kangchenjunga: no published positions exist for any
# Kangchenjunga camp, so its route could not be drawn without inventing it)
PEAKS["manaslu"] = dict(
    name="Manaslu", localName="मनास्लु", country="Nepal", country_code="NP", region="Asia",
    # Wikipedia: 8,163 m, 28°33′00″N 84°33′35″E
    lat=28.5500, lon=84.5597, elevation=8163, minutes=120, biome="glacier", start_elevation=4800,
    # Lho village on the Manaslu circuit (OSM node 1782474498, ele 3170), home of Ribung Gompa
    view=dict(name="Lho", lat=28.57405, lon=84.70199, eye=2.0),
    frame=dict(fov=68.0, horizon_y=700, summit_y=240, summit_x=800),
    bands=[0.1, 6.0, 20.0, 45.0, 100.0], soft=[0.3, 0.25, 0.25],
    dem=[("copernicus", {})],
    snow=dict(line=5300, amp=150, wavelength_m=1800, slope_lo=30, slope_max=48, slope_m_per_deg=35,
              sun_az=180, aspect_m=150, seed=29),
    water=None,
    route_bbox=(28.545, 84.545, 28.600, 84.605),
    places={
        "bc": (28.59405, 84.60018),            # Manaslu Base Camp (OSM node 5255108622, ele 4800)
        "summit": (28.5500, 84.5597),          # summit (Wikipedia)
    },
    legs=[("gpx", dict(url="https://fastestknowntime.com/system/files/routes/gps_data/Apu_Manaslu_.gpx",
                       **{"from": "bc", "to": "summit"}))],
    trail_name="Northeast Face",
    camps=[("Manaslu Base Camp", "bc", 4800), ("Camp 1", "@elev:5700", 5700), ("Camp 2", "@elev:6400", 6400),
           ("Camp 3", "@elev:6800", 6800), ("Camp 4", "@elev:7400", 7400)],
    # nepaltreksandtour.com section times (BC-C1 5-7 h, C1-C2 3-5 h, C2-C3 about 3 h, C3-C4 3-4 h);
    # makaluadventure.com / excellenttrek.com: leave Camp 4 at 01:00, summit between 07:00 and 10:00
    clock=[(0, 6.0), ("Camp 1", 12.0), (("Camp 1", 0.001), 31.0), ("Camp 2", 35.0), (("Camp 2", 0.001), 55.0),
           ("Camp 3", 58.0), (("Camp 3", 0.001), 79.0), ("Camp 4", 83.0), (("Camp 4", 0.001), 97.0), (1, 104.5)],
    tz=5.75, date="09-26",
    attribution=["copernicus", "osm_places", "himalaya_fkt_manaslu"],
    trail_sources=["Ascent half of the published FKT GPS track of the normal route (T. Andrews, 19 Sept 2024, "
                   "fastestknowntime.com), Base Camp to summit, thinned to 8 m spacing, draped on the DEM",
                   "Base Camp: OpenStreetMap node 5255108622 (4,800 m); Camps 1-4 placed where the route reaches their "
                   "published heights of 5,700, 6,400, 6,800 and 7,400 m (fastestknowntime.com route description, "
                   "nepaltreksandtour.com)",
                   "Times: nepaltreksandtour.com section times; summit day from makaluadventure.com and "
                   "excellenttrek.com (leave Camp 4 at 01:00, summit 07:00-10:00); earlier departures assumed at "
                   "06:00-07:00"],
)
