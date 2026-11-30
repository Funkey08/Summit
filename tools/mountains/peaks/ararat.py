"""Batch 'ararat': Mount Ararat (Ağrı Dağı). See __init__.py for the config format and starter.py for worked
examples.

Ararat's Copernicus GLO-30 tiles (N39E044, N40E044) are withheld from the public GLO-30 release, so dem.py fills
them from Copernicus GLO-90 (90 m), bilinearly resampled. The whole scene, viewpoint included, lies in N39E044, so
this mountain is built from 90 m data.
"""

ATTRIBUTION = {
    "ararat_glo90": ("Copernicus DEM GLO-90 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, "
                     "provided under COPERNICUS by the European Union and ESA"),
}

PEAKS = {}

# ---------------------------------------------------------------------------
PEAKS["ararat"] = dict(
    name="Mount Ararat", localName="Ağrı Dağı", country="Turkey", country_code="TR", region="Asia",
    # summit: OSM node 130065410 "Ağrı Dağı" (natural=volcano, ele 5137); 5,137 m (Wikipedia "Mount Ararat")
    lat=39.70193, lon=44.29840, elevation=5137, minutes=90, biome="volcanic", start_elevation=2080,
    # Upper street of Doğubayazıt's south-west quarter (OSM node 4262980032 on residential way 427051538), 50 m above
    # the town centre: Ararat rises behind the town's roofs with Little Ararat to the right, the classic view "from
    # Doğubayazıt: the snowy summit, Little Ararat on the right, the town's buildings in front" (turkiyecennet.com).
    # Chosen from the DEM among the town's street nodes for line of sight over the whole town in the frame; the whole
    # southern route is in line of sight too. Ishak Pasha Palace is not usable: from the palace, its car park, café
    # and the OSM viewpoint the castle crag north-east of the palace hides the summit in the DEM, and from the camp
    # sites south-west of it (where the palace stands in front of the peak) a ridge 2 km out hides all but the top
    # 0.8 degrees. From the town the palace lies 60 degrees right of the summit, outside the frame. From Sağdıç, the
    # village above the town, a rise north-east of the village hides the town.
    view=dict(name="Doğubayazıt", lat=39.53933, lon=44.05744, eye=2.0),
    frame=dict(fov=42.0, horizon_y=650, summit_y=295, summit_x=640),
    bands=[0.1, 6.0, 40.0, 70.0, 120.0], soft=[0.3, 0.25, 0.25],
    dem=[("copernicus", {})],
    lift_sigma=180.0,
    dem_note="Built from 90 m data: the public Copernicus GLO-30 release withholds every tile of this scene "
             "(N39E044, N39E045, N40E044, N40E045), so the mountain, the route and the viewpoint come from Copernicus "
             "GLO-90 (90 m), bilinearly resampled. The 90 m cells smooth the broad summit ice dome about 30 m low "
             "(raw 5,107 m); a wide Gaussian lift (sigma 180 m) restores the surveyed 5,137 m.",
    snow=dict(line=4600, amp=150, wavelength_m=1800, slope_lo=30, slope_max=48, slope_m_per_deg=35,
              sun_az=180, aspect_m=200, seed=29),
    water=None,
    route_bbox=(39.600, 44.180, 39.710, 44.360),
    places={
        "eli": (39.63242, 44.24062),               # Eliköy (Eli village), OSM place=hamlet node 1364548062
        "junction": (39.67971, 44.27393),          # OSM node 2993910023: the main path (way 70544469, alpine_hiking)
                                                   # meets the path from the Camp 1 tent sites (way 295652716); Zeki
                                                   # Guide's Camp 1 lies 0.46 km east, as outestapp.com describes
        "camp2": (39.68964, 44.28488),             # "Camp 2", OSM node 841907977 (tourism=camp_site)
        "summit": (39.70194, 44.29834),            # end of the summit path (OSM way 70544489) at the summit
    },
    legs=[("osm", ["eli", "junction", "camp2", "summit"])],
    trail_name="Southern Route",
    camps=[("Eli village", "eli", None), ("Camp 1", "@elev:3200", 3200), ("Camp 2", "camp2", 4200)],
    clock=[(0, 10.0), ("Camp 1", 14.5), (("Camp 1", 0.001), 57.0), ("Camp 2", 61.0), (("Camp 2", 0.001), 74.0),
           (1, 80.0)],
    tz=3.0, date="08-01",
    attribution=["ararat_glo90", "osm"],
    trail_sources=["OpenStreetMap paths of the southern route from Eliköy (Eli village): tracks and alpine_hiking "
                   "paths to Camp 1 (ways 122028717, 122028719, 70544593, 70544516, 70544569, 70544469), the path past "
                   "the Camp 1 sites to the Camp 2 path (ways 295652716, 46120394), and the summit path (ways "
                   "610437966, 70544489); about 12 km on the map, matching outestapp.com's 12 km (stages 6.6, 3.2, 2.3 km)",
                   "Heights: Camp 1 3,200 m and Camp 2 4,200 m (orientotravel.com, outestapp.com, kuluarclimbing.com); "
                   "Camp 1 placed where the route first reaches 3,200 m, as outestapp.com ends its 6.6 km first stage "
                   "at 3,191 m (the agency tent sites on OSM spread from about 3,220 to 3,400 m); Camp 2 at OSM node "
                   "'Camp 2'; Eli village from the DEM (published 'about 2,200 m', kuluarclimbing.com '2,000-2,200 m'); "
                   "summit 5,137 m (Wikipedia)",
                   "Times (Turkey, UTC+3): day 1 leave Doğubayazıt about 09:00 (ararat-travel.com), an hour's drive to "
                   "Eli (outestapp.com), then 4-5 h on foot to Camp 1 (outestapp.com, kuluarclimbing.com); day 2 "
                   "acclimatisation hike towards Camp 2 and back, second night at Camp 1 (orientotravel.com); day 3 "
                   "after breakfast about 4 h to Camp 2 (thinairtrips.com, tourhq.com); day 4 summit start around "
                   "02:00 (orientotravel.com, tourhq.com), 5-7 h to the top (araratpeak.com, extremetour.pro)"],
)
