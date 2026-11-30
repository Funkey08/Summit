"""Batch 'andes': Volcán Villarrica, Huayna Potosí, Aconcagua. See __init__.py for the config format."""

ATTRIBUTION = {
    "andes_7summits": "Aconcagua waypoints cross-checked with the 7summits.com Normal Route waypoint table",
}

PEAKS = {}

# ---------------------------------------------------------------------------
PEAKS["villarrica"] = dict(
    name="Volcán Villarrica", localName="Rucapillán", country="Chile", country_code="CL", region="South America",
    # Volcán Villarrica (OSM volcano node 2702757050); height 2,847 m (Smithsonian Global Volcanism Program, also
    # used by the Pucón operators; English Wikipedia and OSM give 2,860/2,861 m)
    lat=-39.42103, lon=-71.93956, elevation=2847, minutes=45, biome="volcanic", start_elevation=1400,
    # Muelle La Poza, the wooden pier on the north side of La Poza bay, Pucón (OSM way 181097825): the
    # recommended spot for the volcano reflected across the bay
    view=dict(name="La Poza, Pucón", lat=-39.27632, lon=-71.98138, eye=2.0),
    frame=dict(fov=44.0, horizon_y=665, summit_y=285, summit_x=800),
    bands=[0.3, 6.0, 22.0, 45.0, 80.0], soft=[0.25, 0.25, 0.25],
    dem=[("copernicus", {})],
    dem_note="GLO-30 puts the crater rim at 2,857 m, 10 m above the surveyed 2,847 m (the active crater's rim "
             "changes with eruptions); the summit is lowered to the surveyed height.",
    snow=dict(line=2050, amp=120, wavelength_m=1800, slope_lo=30, slope_max=45, slope_m_per_deg=30,
              sun_az=0, aspect_m=120, seed=21),
    water=dict(kind="lake", probe=(-39.2780, -71.9810)),     # La Poza bay, Lake Villarrica
    route_bbox=(-39.430, -71.975, -39.370, -71.915),
    places={
        "parking": (-39.39154, -71.95964),         # end of the Camino a Centro de Ski Pucón, the ski-centre car park (OSM)
        "capilla": (-39.40447, -71.94337),         # La Capilla, ruins of the old ski lift (OSM shelter "Capilla")
        "rim": (-39.41937, -71.93906),             # end of the crater path on the rim (OSM way 1238191215)
    },
    legs=[("osm", ["parking", "capilla", "rim"])],
    avoid=r"Descenso|Bicicleta",
    trail_name="North Face Route",
    camps=[("Centro de Ski Pucón", "parking", 1400), ("La Capilla", "capilla", 2000), ("El Tubo", "@elev:2400", 2400),
           ("La Colada", "@elev:2600", 2600)],
    # Sol y Nieve: leave Pucón 7:00, gear up at the 1,400 m base, 4-5 h up; CLST (UTC-3) in summer
    clock=[(0, 8.0), (1, 12.5)], tz=-3.0, date="01-20",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap paths from the Centro de Ski Pucón car park past La Capilla to the crater rim "
                   "(the single authorised CONAF route on the north face)",
                   "Stops and heights from the Sol y Nieve Pucón route profile: base 1,400 m, La Capilla 2,000 m, "
                   "El Tubo 2,400 m, La Colada 2,600 m, crater 2,847 m; El Tubo and La Colada placed where the "
                   "route reaches those heights",
                   "Times: Sol y Nieve Pucón (leave Pucón 7:00, 4-5 h up from the base)"],
)

# ---------------------------------------------------------------------------
PEAKS["huayna-potosi"] = dict(
    name="Huayna Potosí", localName="Wayna Potosí", country="Bolivia", country_code="BO", region="South America",
    # Huayna Potosí (OSM peak node 582796952, ele 6088; Wikipedia and Wikidata 6,088 m; some Bolivian operators
    # and Spanish Wikipedia say 6,094 m)
    lat=-16.26244, lon=-68.15413, elevation=6088, minutes=90, biome="glacier", start_elevation=4700,
    # south shore of Laguna Milluni (Wikipedia: El Alto municipality, 4,565 m), a classic stop on the road from El
    # Alto to Paso Zongo (lake surface 4,532 m in GLO-30). El Alto itself also sees the peak (about 25% of the route in
    # sight against 21% here), but from 25 km away and with no town style that draws its brick houses honestly.
    view=dict(name="Laguna Milluni", lat=-16.3668, lon=-68.1672, eye=1.7, ground=4533.0),
    frame=dict(fov=42.0, horizon_y=665, summit_y=290, summit_x=620),
    bands=[0.3, 5.0, 20.0, 45.0, 90.0], soft=[0.25, 0.25, 0.25],
    dem=[("copernicus", {})],
    dem_note="GLO-30 smooths the summit ridge to 6,065 m, 23 m below the surveyed 6,088 m; lifted.",
    snow=dict(line=5050, amp=120, wavelength_m=1500, slope_lo=32, slope_max=50, slope_m_per_deg=30,
              sun_az=0, aspect_m=120, seed=23),
    water=dict(kind="lake", probe=(-16.3560, -68.1660), max_m=5000.0),
    route_bbox=(-16.300, -68.170, -16.250, -68.110),
    places={
        "zongo": (-16.28119, -68.12179),           # Refugio Huayna Potosí at Paso Zongo (OSM node 1617132841)
        "roca": (-16.27538, -68.13750),            # Refugio Campo Alto Roca, 5,130 m (OSM node 946342048)
        "summit": (-16.26244, -68.15413),          # Huayna Potosí, 6,088 m (OSM node 582796952)
    },
    legs=[("osm", ["zongo", "roca", "summit"])],
    prefer=r"Huayna|Huaina|Cumbre",
    trail_name="Normal Route",
    camps=[("Paso Zongo", "zongo", 4700), ("Campo Alto Roca", "roca", 5130),
           ("Foot of the summit wall", "@elev:5890", 5890)],
    # 3-day programme, days 2 and 3 (turismolapaz.com): after lunch, 3-4 h up to high camp; leave at 1:00-1:30,
    # aiming for the top around sunrise. BOT (UTC-4); dry-season date.
    clock=[(0, 13.0), ("Campo Alto Roca", 16.5), (("Campo Alto Roca", 0.001), 25.25), (1, "sunrise@1")],
    tz=-4.0, date="07-10",
    attribution=["copernicus", "osm"],
    trail_sources=["OpenStreetMap paths: Paso Zongo to Campo Alto Roca, then 'Sendero a la Cumbre del Huayna "
                   "Potosí' over the glacier to the summit",
                   "Paso Zongo 4,700 m and Campamento Roca: Andeshandbook (Ruta Normal); Campo Alto Roca 5,130 m: "
                   "OpenStreetMap and turismolapaz.com; foot of the 200 m summit wall (Andeshandbook) placed where "
                   "the route reaches 5,890 m",
                   "Times: turismolapaz.com 3-day programme (after lunch, 3-4 h to high camp; leave about "
                   "1:00-1:30, top around sunrise)"],
)

# ---------------------------------------------------------------------------
PEAKS["aconcagua"] = dict(
    name="Aconcagua", country="Argentina", country_code="AR", region="South America",
    # Cerro Aconcagua (OSM peak node 1504741757, ele 6961; 7summits -32.65313, -70.01198; Wikipedia 6,961 m)
    lat=-32.65315, lon=-70.01196, elevation=6961, minutes=120, biome="desert", start_elevation=2950,
    # Mirador Horcones (OSM viewpoint node 7022431005), the lookout facing the south face on the Laguna de Horcones
    # interpretive trail, 200 m east of the lagoon. The lagoon itself lies 78 degrees left of the summit, out of
    # frame; from its shore the trail passes at the observer's feet and a moraine hides most of the face.
    view=dict(name="Mirador Horcones", lat=-32.80534, lon=-69.94116, eye=1.7),
    frame=dict(fov=54.0, horizon_y=690, summit_y=265, summit_x=800),
    # the near band reaches 9 km so the Horcones valley walls (higher in frame than the summit) stay in front
    bands=[0.1, 9.0, 30.0, 50.0, 100.0], soft=[0.25, 0.25, 0.25],
    dem=[("copernicus", {})],
    dem_note="GLO-30 smooths the summit to 6,915 m, 46 m below the surveyed 6,961 m; lifted.",
    snow=dict(line=4600, amp=250, wavelength_m=2000, slope_lo=34, slope_max=55, slope_m_per_deg=25,
              sun_az=0, aspect_m=600, seed=25),
    water=None,
    route_bbox=(-32.820, -70.070, -32.630, -69.930),
    places={
        "horcones": (-32.81096, -69.94245),        # Horcones ranger station, trailhead (OSM; 7summits -32.81090, -69.94251)
        "confluencia": (-32.75819, -69.96724),     # Confluencia camp (OSM way 656097801; 7summits -32.75950, -69.96651)
        "mulas": (-32.64876, -70.05797),           # Plaza de Mulas (OSM node 1504741404; 7summits -32.64764, -70.05770)
        "canada": (-32.64501, -70.04337),          # Plaza Canadá (OSM way 785937031; 7summits -32.64378, -70.04373)
        "nido": (-32.63695, -70.02906),            # Nido de Cóndores (OSM way 656097799; 7summits -32.63807, -70.02926)
        "colera": (-32.63734, -70.01833),          # Cólera (OSM node 2706854166; 7summits -32.63737, -70.01839)
        "independencia": (-32.64619, -70.01557),   # Independencia hut (OSM node 1504741633; 7summits identical)
        "cueva": (-32.65350, -70.01615),           # La Cueva, foot of the Canaleta (OSM node 1504741393; 7summits -32.65344, -70.01619)
        "summit": (-32.65315, -70.01196),          # Cerro Aconcagua (OSM node 1504741757)
    },
    legs=[("osm", ["horcones", "confluencia", "mulas", "canada", "nido", "colera", "independencia", "cueva",
                   "summit"])],
    prefer=r"Canaleta|Travesía|Guanaco",
    trail_name="Normal Route",
    camps=[("Horcones", "horcones", 2950), ("Confluencia", "confluencia", 3390), ("Plaza de Mulas", "mulas", 4300),
           ("Plaza Canadá", "canada", 5050), ("Nido de Cóndores", "nido", 5560), ("Cólera", "colera", 5970),
           ("Independencia", "independencia", 6380), ("La Cueva, foot of the Canaleta", "cueva", 6650)],
    # The Natural Adventure 18-day Normal Route itinerary (days 3-13): Horcones to Confluencia (3-4 h), a rest
    # day with the Plaza Francia hike, 8-9 h from early morning to Plaza de Mulas, three nights there (rest, carry
    # to Canadá, rest), Canadá 5-6 h after breakfast, Nido, a rest day, Cólera early in the morning, summit day
    # from 05:00; summit about 11:00-13:00 (shikhar.com summit-day table). ART (UTC-3).
    clock=[(0, 10.0), ("Confluencia", 14.0), (("Confluencia", 0.001), 56.0), ("Plaza de Mulas", 64.5),
           (("Plaza de Mulas", 0.001), 153.0), ("Plaza Canadá", 158.5), (("Plaza Canadá", 0.001), 177.5),
           ("Nido de Cóndores", 181.0), (("Nido de Cóndores", 0.001), 225.0), ("Cólera", 227.5),
           (("Cólera", 0.001), 245.0), ("Independencia", 247.5), (1, 252.5)],
    tz=-3.0, date="01-15",
    attribution=["copernicus", "osm", "andes_7summits"],
    trail_sources=["OpenStreetMap paths of the Normal Route: Horcones valley to Confluencia, Playa Ancha to Plaza de "
                   "Mulas, the high camps, the Travesía, the Canaleta and the Filo del Guanaco",
                   "Camp positions: OpenStreetMap nodes, cross-checked with the 7summits.com waypoint table; camp "
                   "heights from The Natural Adventure itinerary (Horcones 2,950, Confluencia 3,390, Plaza de Mulas "
                   "4,300, Canadá 5,050, Nido de Cóndores 5,560, Cólera 5,970, Independencia 6,380 m); La Cueva "
                   "6,650 m (OpenStreetMap, 7summits.com)",
                   "Times: The Natural Adventure itinerary and the shikhar.com summit-day table"],
)
