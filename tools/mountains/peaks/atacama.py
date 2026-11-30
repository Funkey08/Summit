"""Batch 'atacama': Nevado Ojos del Salado. See __init__.py for the config format."""

PEAKS = {}

# ---------------------------------------------------------------------------
PEAKS["ojos-del-salado"] = dict(
    name="Nevado Ojos del Salado", country="Chile", country_code="CL", region="South America",
    # Chilean summit, GPS by Petter Bjørstad (prominent-mountains.no, 8 Jan 2011): S 27°06.579', W 68°32.532'.
    # The Argentine summit is 67 m away (S 27°06.588', W 68°32.493') with a dip of about 15 m; OSM volcano node
    # 96183752 (ele 6891) sits by the Argentine top. Height 6,893 m (Wikipedia, Andeshandbook, Madison
    # Mountaineering). The standard route starts in Chile (Copiapó, Laguna Verde).
    lat=-27.10965, lon=-68.54220, elevation=6893, minutes=120, biome="desert", start_elevation=5255,
    # East shore of Laguna Verde (OSM lake way 24877579, 4,327 m in GLO-30), 60 m from the water: the view of
    # "El Muerto (nearer to the camera on the left) from the east end of the Laguna Verde" with Ojos del Salado
    # behind (andes.org.uk). The north and west shores do not see the summit (the Mulas Muertas hills hide it);
    # the walking route starts at the Atacama Refuge 22 km away, so no trail passes the viewer.
    view=dict(name="Laguna Verde", lat=-26.8896, lon=-68.4390, eye=1.7),
    frame=dict(fov=24.0, horizon_y=690, summit_y=290, summit_x=1040),
    # El Muerto (6,488 m, 19 km) stands higher in the frame than Ojos (26.5 km): the near band reaches 22 km so
    # El Muerto and the east ridge of Cerro Mulas Muertas (right) stay in front of the peak layer, as Nuptse
    # does for Everest
    bands=[0.1, 22.0, 45.0, 70.0, 110.0], soft=[0.08, 0.25, 0.25],
    dem=[("copernicus", {})],
    dem_note="GLO-30's highest cell (6,887 m) is on the Argentine top, 67 m ESE of the Chilean summit, which is a "
             "few centimetres higher (Andeshandbook); it is 6 m below the surveyed 6,893 m, so no lift is applied.",
    snow=None,                                     # late-season snowfields only; the drawn cap is the landscape's
    water=dict(kind="lake", probe=(-26.8900, -68.4600)),
    route_bbox=(-27.1150, -68.5650, -27.0500, -68.5300),
    places={
        "atacama": (-27.05977, -68.54761),        # Atacama Refuge (OSM way 639993032; Bjørstad's base-camp GPS
                                                  # S27°03.561' W68°32.852' is 47 m away)
        "tejos": (-27.08756, -68.53815),          # Refugio Tejos (OSM way 411376934; Bjørstad GPS S27.08759 W68.53821)
        "summit": (-27.10965, -68.54220),         # Chilean summit (Bjørstad GPS); OSM path 411346029 ends beside it
    },
    legs=[("osm", ["atacama", "tejos", "summit"])],
    trail_name="Ruta Normal",
    camps=[("Refugio Atacama", "atacama", 5255), ("Refugio Tejos", "tejos", 5825),
           ("High Andes rescue hut", "@elev:6100", 6100), ("Snowfield crossing", "@elev:6540", 6540),
           ("Crater rim", "@elev:6740", 6740)],
    # Move day: leave the Atacama base camp late morning ("well before noon ... in about 3 hours", Bjørstad 2011;
    # Andeshandbook about 3 h). Summit day: leave Tejos at 04:00 (Socorro Andino de Atacama and Cultura de Montaña
    # 2025 reports; Bjørstad 04:15), crater rim about 11:30, summit about 12:30 (Socorro Andino de Atacama,
    # Andeshandbook summit log); Madison Mountaineering gives a 3-5 AM start and 8-9 h up.
    # Chile summer time (UTC-3); 14 December 2019 was the AAM expedition's summit day.
    clock=[(0, 10.5), ("Refugio Tejos", 13.5), (("Refugio Tejos", 0.001), 28.0), ("Crater rim", 35.5), (1, 36.5)],
    tz=-3.0, date="12-14",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap: the 4x4 track from the Atacama Refuge to Refugio Tejos with the walkers' short "
                   "cuts (ways 626729446, 458115463, 1120662602, 458122934), then the summit path up the north side "
                   "and into the crater (ways 483534752, 411346029), as described by Bjørstad (prominent-mountains.no) "
                   "and Wikiexplora. The last stretch to the notch between the Chilean and "
                   "Argentine tops is an easy rock climb (UIAA II) and the crux slab to the Chilean summit YDS "
                   "class 4, both with old fixed ropes (Bjørstad; Andeshandbook; Wikiexplora).",
                   "Laguna Verde to the Atacama Refuge (CH-31 and 20 km of sandy 4x4 track past Refugio Claudio "
                   "Lucero) is a vehicle transfer (Andeshandbook, Madison Mountaineering), so the walked route starts "
                   "at the refuge.",
                   "Heights: Refugio Atacama 5,255 m and Refugio Tejos 5,825 m (Madison Mountaineering, jtreks); "
                   "High Andes rescue hut 6,100 m, snowfield crossing 6,540 m and crater rim 6,740 m (Wikiexplora), "
                   "each placed where the route reaches that height",
                   "Times: Bjørstad 2011 and Andeshandbook (move to Tejos); Socorro Andino de Atacama on "
                   "Andeshandbook, Cultura de Montaña 2025 and Bjørstad 2011 (summit day)"],
)
