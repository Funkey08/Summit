"""Batch 'nordic': Kirkjufell.
See __init__.py for the config format and starter.py for the conventions."""

ATTRIBUTION = {}

PEAKS = {}

# ---------------------------------------------------------------------------
PEAKS["kirkjufell"] = dict(
    name="Kirkjufell", country="Iceland", country_code="IS", region="Europe",
    # OSM node 311763129 (ele 463, source gps); Icelandic Wikipedia 463 m
    lat=64.93995, lon=-23.30748, elevation=463, minutes=25, biome="highland", start_elevation=20,
    # the knoll on the east bank just above Kirkjufellsfoss (OSM viewpoint node 4886159887), where the postcard
    # photos are taken: the falls and Kirkjufellsá in front, the mountain's narrow south end (the steeple) behind,
    # Grundarfjörður bay to the right (E. Kilby's photo GPS 64.92634 N 23.31040 W, 7 m away)
    # GLO-30 puts this 30 m cell on the tidal flats east of the knoll (3 m); the knoll stands just above the
    # 16 m falls (OSM height tag) and the cells 60-90 m west read 20-25 m, so the ground is set to 20 m
    view=dict(name="Kirkjufellsfoss", lat=64.92631, lon=-23.31031, eye=1.7, ground=20.0),
    frame=dict(fov=68.0, horizon_y=660, summit_y=280, summit_x=760),
    bands=[0.05, 0.6, 3.5, 15.0, 45.0], soft=[0.2, 0.25, 0.25],
    dem=[("copernicus", {})],
    summit_search_m=150.0, lift_sigma=80.0,
    snow=None,
    # Grundarfjörður bay: the open sea line north past the mountain's foot (az 0-10 deg reaches 20 km of sea);
    # toward the bay itself (az 20-120) the probe stops on the estuary flats a few hundred metres away
    water=dict(kind="sea", level=0.0, probe_az=5.0, max_m=20000.0),
    route_bbox=(64.924, -23.322, 64.945, -23.300),
    places={
        "park": (64.92821, -23.31345),             # Kirkjufellsfoss car park by Route 54 (OSM way 688056330)
        "trail": (64.92980, -23.31309),            # start of the OSM summit path (way 702073943, demanding_mountain_hiking)
        "ridge": (64.93547, -23.30567),            # foot of the south-west ridge, where the path turns alpine_hiking (way 368997330)
        "rope1": (64.93764, -23.30612),            # first rope step (way 368997336, demanding_alpine_hiking)
        "rope2": (64.93867, -23.30674),            # upper rope steps below the summit ridge (ways 368997332/335)
        "summit": (64.93995, -23.30748),           # Kirkjufell 463 (OSM node 311763129)
    },
    legs=[("osm", ["park", "trail", "ridge", "rope1", "rope2", "summit"])],
    trail_name="South-west ridge",
    camps=[("Kirkjufellsfoss car park", "park", None), ("Foot of the ridge", "ridge", None),
           ("First rope", "rope1", None), ("Summit ropes", "rope2", None)],
    # a midsummer evening climb, on top as the sun touches the sea (sunset 00:2x on 21 June at 64.9 N, 23.3 W)
    clock=[(0, "sunset-1.9"), ("Foot of the ridge", "sunset-1.2"), (1, "sunset")], tz=0.0, date="06-21",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap paths of the summit route: from the Kirkjufellsfoss car park west of the falls "
                   "across the meadow to the mountain's south-west foot, up the steep grass path (sac_scale "
                   "demanding_mountain_hiking) to the ridge, then the alpine_hiking ways with three "
                   "demanding_alpine_hiking rope steps to the summit",
                   "Route facts: about 7.9 km return and at least 3 hours, from the Kirkjufellsfoss car park, "
                   "steep grass then rocky scrambling with three fixed ropes of about 5, 5.5 and 9 m "
                   "(adventures.is, 'Kirkjufell: How to See the Most Photographed Mountain'; happywhenhiking.com)",
                   "Clock (Iceland, UTC+0, 21 June): leave the car park about two hours before sunset, on top as "
                   "the midnight sun sets into the sea (AllTrails reviews: 'we summited near midnight'; about "
                   "1.5 h up for a fit pair, the round trip about 3 h)"],
)
