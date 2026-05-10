"""
Built-in US city geocoder.
No external API needed — covers hundreds of major US cities.
Falls back to state centroid if city not found.
Fast: pure dictionary lookup, zero network calls.
"""

# Major US cities with lat/lon
US_CITIES = {
    # Format: "city, state" -> (lat, lon)  [lowercase for matching]
    "new york, ny": (40.7128, -74.0060),
    "new york city, ny": (40.7128, -74.0060),
    "los angeles, ca": (34.0522, -118.2437),
    "chicago, il": (41.8781, -87.6298),
    "houston, tx": (29.7604, -95.3698),
    "phoenix, az": (33.4484, -112.0740),
    "philadelphia, pa": (39.9526, -75.1652),
    "san antonio, tx": (29.4241, -98.4936),
    "san diego, ca": (32.7157, -117.1611),
    "dallas, tx": (32.7767, -96.7970),
    "san jose, ca": (37.3382, -121.8863),
    "austin, tx": (30.2672, -97.7431),
    "jacksonville, fl": (30.3322, -81.6557),
    "fort worth, tx": (32.7555, -97.3308),
    "columbus, oh": (39.9612, -82.9988),
    "charlotte, nc": (35.2271, -80.8431),
    "san francisco, ca": (37.7749, -122.4194),
    "indianapolis, in": (39.7684, -86.1581),
    "seattle, wa": (47.6062, -122.3321),
    "denver, co": (39.7392, -104.9903),
    "nashville, tn": (36.1627, -86.7816),
    "oklahoma city, ok": (35.4676, -97.5164),
    "el paso, tx": (31.7619, -106.4850),
    "washington, dc": (38.9072, -77.0369),
    "las vegas, nv": (36.1699, -115.1398),
    "memphis, tn": (35.1495, -90.0490),
    "louisville, ky": (38.2527, -85.7585),
    "baltimore, md": (39.2904, -76.6122),
    "milwaukee, wi": (43.0389, -87.9065),
    "albuquerque, nm": (35.0844, -106.6504),
    "tucson, az": (32.2226, -110.9747),
    "fresno, ca": (36.7378, -119.7871),
    "sacramento, ca": (38.5816, -121.4944),
    "mesa, az": (33.4152, -111.8315),
    "kansas city, mo": (39.0997, -94.5786),
    "atlanta, ga": (33.7490, -84.3880),
    "omaha, ne": (41.2565, -95.9345),
    "colorado springs, co": (38.8339, -104.8214),
    "raleigh, nc": (35.7796, -78.6382),
    "long beach, ca": (33.7701, -118.1937),
    "virginia beach, va": (36.8529, -75.9780),
    "minneapolis, mn": (44.9778, -93.2650),
    "tampa, fl": (27.9506, -82.4572),
    "new orleans, la": (29.9511, -90.0715),
    "arlington, tx": (32.7357, -97.1081),
    "bakersfield, ca": (35.3733, -119.0187),
    "honolulu, hi": (21.3069, -157.8583),
    "anaheim, ca": (33.8353, -117.9145),
    "aurora, co": (39.7294, -104.8319),
    "santa ana, ca": (33.7455, -117.8677),
    "corpus christi, tx": (27.8006, -97.3964),
    "riverside, ca": (33.9806, -117.3755),
    "st. louis, mo": (38.6270, -90.1994),
    "lexington, ky": (38.0406, -84.5037),
    "pittsburgh, pa": (40.4406, -79.9959),
    "anchorage, ak": (61.2181, -149.9003),
    "stockton, ca": (37.9577, -121.2908),
    "cincinnati, oh": (39.1031, -84.5120),
    "st. paul, mn": (44.9537, -93.0900),
    "greensboro, nc": (36.0726, -79.7920),
    "toledo, oh": (41.6639, -83.5552),
    "newark, nj": (40.7357, -74.1724),
    "plano, tx": (33.0198, -96.6989),
    "henderson, nv": (36.0395, -114.9817),
    "orlando, fl": (28.5383, -81.3792),
    "chandler, az": (33.3062, -111.8413),
    "laredo, tx": (27.5306, -99.4803),
    "norfolk, va": (36.8508, -76.2859),
    "madison, wi": (43.0731, -89.4012),
    "durham, nc": (35.9940, -78.8986),
    "lubbock, tx": (33.5779, -101.8552),
    "winston-salem, nc": (36.0999, -80.2442),
    "garland, tx": (32.9126, -96.6389),
    "glendale, az": (33.5387, -112.1860),
    "hialeah, fl": (25.8576, -80.2781),
    "reno, nv": (39.5296, -119.8138),
    "baton rouge, la": (30.4515, -91.1871),
    "irvine, ca": (33.6846, -117.8265),
    "chesapeake, va": (36.7682, -76.2875),
    "irving, tx": (32.8140, -96.9489),
    "scottsdale, az": (33.4942, -111.9261),
    "north las vegas, nv": (36.1989, -115.1175),
    "fremont, ca": (37.5485, -121.9886),
    "gilbert, az": (33.3528, -111.7890),
    "san bernardino, ca": (34.1083, -117.2898),
    "birmingham, al": (33.5186, -86.8104),
    "rochester, ny": (43.1566, -77.6088),
    "richmond, va": (37.5407, -77.4360),
    "spokane, wa": (47.6588, -117.4260),
    "des moines, ia": (41.5868, -93.6250),
    "montgomery, al": (32.3668, -86.2999),
    "moreno valley, ca": (33.9375, -117.2306),
    "fayetteville, nc": (35.0527, -78.8784),
    "tacoma, wa": (47.2529, -122.4443),
    "akron, oh": (41.0814, -81.5190),
    "aurora, il": (41.7606, -88.3201),
    "little rock, ar": (34.7465, -92.2896),
    "oxnard, ca": (34.1975, -119.1771),
    "tempe, az": (33.4255, -111.9400),
    "huntington beach, ca": (33.6595, -117.9988),
    "grand rapids, mi": (42.9634, -85.6681),
    "glendale, ca": (34.1425, -118.2551),
    "knoxville, tn": (35.9606, -83.9207),
    "worcester, ma": (42.2626, -71.8023),
    "newport news, va": (37.0871, -76.4730),
    "brownsville, tx": (25.9017, -97.4975),
    "santa clarita, ca": (34.3917, -118.5426),
    "providence, ri": (41.8240, -71.4128),
    "garden grove, ca": (33.7739, -117.9378),
    "fort lauderdale, fl": (26.1224, -80.1373),
    "oceanside, ca": (33.1959, -117.3795),
    "rancho cucamonga, ca": (34.1064, -117.5931),
    "santa rosa, ca": (38.4404, -122.7141),
    "salt lake city, ut": (40.7608, -111.8910),
    "huntsville, al": (34.7304, -86.5861),
    "fort collins, co": (40.5853, -105.0844),
    "tallahassee, fl": (30.4518, -84.2807),
    "worcester, ma": (42.2626, -71.8023),
    "mobile, al": (30.6954, -88.0399),
    "amarillo, tx": (35.2220, -101.8313),
    "columbus, ga": (32.4610, -84.9877),
    "shreveport, la": (32.5252, -93.7502),
    "augusta, ga": (33.4735, -82.0105),
    "jackson, ms": (32.2988, -90.1848),
    "peoria, il": (40.6936, -89.5890),
    "sioux falls, sd": (43.5446, -96.7311),
    "fargo, nd": (46.8772, -96.7898),
    "portland, or": (45.5051, -122.6750),
    "portland, me": (43.6591, -70.2568),
    "miami, fl": (25.7617, -80.1918),
    "buffalo, ny": (42.8864, -78.8784),
    "hartford, ct": (41.7658, -72.6851),
    "boston, ma": (42.3601, -71.0589),
    "detroit, mi": (42.3314, -83.0458),
    "phoenix, az": (33.4484, -112.0740),
    "wichita, ks": (37.6872, -97.3301),
    "el paso, tx": (31.7619, -106.4850),
    "albuquerque, nm": (35.0844, -106.6504),
    "tucson, az": (32.2226, -110.9747),
    "st. louis, mo": (38.6270, -90.1994),
}

# State centroids as fallback
STATE_CENTROIDS = {
    'AL': (32.806671, -86.791130), 'AK': (61.370716, -152.404419),
    'AZ': (33.729759, -111.431221), 'AR': (34.969704, -92.373123),
    'CA': (36.116203, -119.681564), 'CO': (39.059811, -105.311104),
    'CT': (41.597782, -72.755371), 'DE': (39.318523, -75.507141),
    'FL': (27.766279, -81.686783), 'GA': (33.040619, -83.643074),
    'HI': (21.094318, -157.498337), 'ID': (44.240459, -114.478828),
    'IL': (40.349457, -88.986137), 'IN': (39.849426, -86.258278),
    'IA': (42.011539, -93.210526), 'KS': (38.526600, -96.726486),
    'KY': (37.668140, -84.670067), 'LA': (31.169960, -91.867805),
    'ME': (44.693947, -69.381927), 'MD': (39.063946, -76.802101),
    'MA': (42.230171, -71.530106), 'MI': (43.326618, -84.536095),
    'MN': (45.694454, -93.900192), 'MS': (32.741646, -89.678696),
    'MO': (38.456085, -92.288368), 'MT': (46.921925, -110.454353),
    'NE': (41.125370, -98.268082), 'NV': (38.313515, -117.055374),
    'NH': (43.452492, -71.563896), 'NJ': (40.298904, -74.521011),
    'NM': (34.840515, -106.248482), 'NY': (42.165726, -74.948051),
    'NC': (35.630066, -79.806419), 'ND': (47.528912, -99.784012),
    'OH': (40.388783, -82.764915), 'OK': (35.565342, -96.928917),
    'OR': (44.572021, -122.070938), 'PA': (40.590752, -77.209755),
    'RI': (41.680893, -71.511780), 'SC': (33.856892, -80.945007),
    'SD': (44.299782, -99.438828), 'TN': (35.747845, -86.692345),
    'TX': (31.054487, -97.563461), 'UT': (40.150032, -111.862434),
    'VT': (44.045876, -72.710686), 'VA': (37.769337, -78.169968),
    'WA': (47.400902, -121.490494), 'WV': (38.491226, -80.954570),
    'WI': (44.268543, -89.616508), 'WY': (42.755966, -107.302490),
    'DC': (38.897438, -77.026817),
}

STATE_ABBREVS = {v.lower(): k for k, v in {
    'AL': 'Alabama', 'AK': 'Alaska', 'AZ': 'Arizona', 'AR': 'Arkansas',
    'CA': 'California', 'CO': 'Colorado', 'CT': 'Connecticut', 'DE': 'Delaware',
    'FL': 'Florida', 'GA': 'Georgia', 'HI': 'Hawaii', 'ID': 'Idaho',
    'IL': 'Illinois', 'IN': 'Indiana', 'IA': 'Iowa', 'KS': 'Kansas',
    'KY': 'Kentucky', 'LA': 'Louisiana', 'ME': 'Maine', 'MD': 'Maryland',
    'MA': 'Massachusetts', 'MI': 'Michigan', 'MN': 'Minnesota', 'MS': 'Mississippi',
    'MO': 'Missouri', 'MT': 'Montana', 'NE': 'Nebraska', 'NV': 'Nevada',
    'NH': 'New Hampshire', 'NJ': 'New Jersey', 'NM': 'New Mexico', 'NY': 'New York',
    'NC': 'North Carolina', 'ND': 'North Dakota', 'OH': 'Ohio', 'OK': 'Oklahoma',
    'OR': 'Oregon', 'PA': 'Pennsylvania', 'RI': 'Rhode Island', 'SC': 'South Carolina',
    'SD': 'South Dakota', 'TN': 'Tennessee', 'TX': 'Texas', 'UT': 'Utah',
    'VT': 'Vermont', 'VA': 'Virginia', 'WA': 'Washington', 'WV': 'West Virginia',
    'WI': 'Wisconsin', 'WY': 'Wyoming', 'DC': 'District of Columbia',
}.items()}


def geocode(place: str) -> tuple[float, float]:
    """
    Look up a US city/state and return (lat, lon).
    Accepts formats like:
      - "New York, NY"
      - "Los Angeles, CA"
      - "Chicago"
      - "Texas"
    """
    key = place.lower().strip()

    # Direct lookup
    if key in US_CITIES:
        return US_CITIES[key]

    # Try common variations
    for stored_key, coords in US_CITIES.items():
        # "new york" matches "new york, ny"
        city_part = stored_key.split(',')[0].strip()
        if key == city_part:
            return coords
        # "NYC" type partial matches
        if key in stored_key or stored_key.startswith(key):
            return coords

    # Try state-only lookup
    parts = [p.strip() for p in place.split(',')]
    if len(parts) >= 2:
        state_part = parts[-1].strip().upper()
        if state_part in STATE_CENTROIDS:
            return STATE_CENTROIDS[state_part]
    
    # Single word — maybe a state name or abbreviation
    upper = place.strip().upper()
    if upper in STATE_CENTROIDS:
        return STATE_CENTROIDS[upper]

    # Full state name
    lower = place.strip().lower()
    if lower in STATE_ABBREVS:
        abbrev = STATE_ABBREVS[lower]
        return STATE_CENTROIDS[abbrev]

    raise ValueError(
        f'Location "{place}" not found. Please use "City, ST" format (e.g. "Chicago, IL").'
    )
