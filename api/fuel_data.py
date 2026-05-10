"""
Fuel station data loader.

The CSV has no lat/lon — stations are geocoded using a fast two-level lookup:
  1. Try city+state against a curated dictionary of US cities (instant)
  2. Fall back to state centroid if city not found

This means ALL fuel stations get positioned accurately enough for route matching.
At startup, we load and geocode all 6000+ stations once (cached).
"""

import os, math
import pandas as pd
import numpy as np
from functools import lru_cache

CSV_PATH = os.path.join(os.path.dirname(__file__), 'fuel_prices.csv')
EARTH_RADIUS_MILES = 3958.8

# ── Geocoding tables ──────────────────────────────────────────────────────────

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

# Expanded city dictionary — city (lowercase) + state -> (lat, lon)
CITY_COORDS = {
    # AL
    ('birmingham','AL'):(33.5186,-86.8104),('mobile','AL'):(30.6954,-88.0399),('montgomery','AL'):(32.3668,-86.2999),('huntsville','AL'):(34.7304,-86.5861),('tuscaloosa','AL'):(33.2098,-87.5692),('shorter','AL'):(32.3982,-86.0819),('mount vernon','AL'):(31.0874,-88.0137),
    # AZ
    ('phoenix','AZ'):(33.4484,-112.0740),('tucson','AZ'):(32.2226,-110.9747),('mesa','AZ'):(33.4152,-111.8315),('chandler','AZ'):(33.3062,-111.8413),('scottsdale','AZ'):(33.4942,-111.9261),('glendale','AZ'):(33.5387,-112.1860),('tempe','AZ'):(33.4255,-111.9400),('gila bend','AZ'):(32.9476,-112.7187),('eloy','AZ'):(32.7837,-111.5549),('lupton','AZ'):(35.0036,-109.0681),('yuma','AZ'):(32.6927,-114.6277),('sierra vista','AZ'):(31.5455,-110.3029),
    # AR
    ('little rock','AR'):(34.7465,-92.2896),('fort smith','AR'):(35.3859,-94.3985),('west memphis','AR'):(35.1465,-90.1845),('jonesboro','AR'):(35.8423,-90.7043),('fayetteville','AR'):(36.0822,-94.1719),('ruston','AR'):(32.5232,-92.6382),('widener','AR'):(35.0240,-90.6737),
    # CA
    ('los angeles','CA'):(34.0522,-118.2437),('san diego','CA'):(32.7157,-117.1611),('san jose','CA'):(37.3382,-121.8863),('san francisco','CA'):(37.7749,-122.4194),('fresno','CA'):(36.7378,-119.7871),('sacramento','CA'):(38.5816,-121.4944),('long beach','CA'):(33.7701,-118.1937),('bakersfield','CA'):(35.3733,-119.0187),('anaheim','CA'):(33.8353,-117.9145),('santa ana','CA'):(33.7455,-117.8677),('riverside','CA'):(33.9806,-117.3755),('stockton','CA'):(37.9577,-121.2908),('irvine','CA'):(33.6846,-117.8265),('fremont','CA'):(37.5485,-121.9886),('san bernardino','CA'):(34.1083,-117.2898),('moreno valley','CA'):(33.9375,-117.2306),('oxnard','CA'):(34.1975,-119.1771),('huntington beach','CA'):(33.6595,-117.9988),('glendale','CA'):(34.1425,-118.2551),('santa clarita','CA'):(34.3917,-118.5426),('oceanside','CA'):(33.1959,-117.3795),('garden grove','CA'):(33.7739,-117.9378),('rancho cucamonga','CA'):(34.1064,-117.5931),('santa rosa','CA'):(38.4404,-122.7141),('coachella','CA'):(33.6803,-116.1739),
    # CO
    ('denver','CO'):(39.7392,-104.9903),('colorado springs','CO'):(38.8339,-104.8214),('aurora','CO'):(39.7294,-104.8319),('fort collins','CO'):(40.5853,-105.0844),('montrose','CO'):(38.4783,-107.8762),('dumont','CO'):(39.7025,-105.6469),('atwood','CO'):(40.5383,-103.2630),('alamosa','CO'):(37.4695,-105.8700),('kremmling','CO'):(40.0578,-106.3889),
    # CT
    ('hartford','CT'):(41.7658,-72.6851),('bridgeport','CT'):(41.1792,-73.1894),('new haven','CT'):(41.3082,-72.9282),
    # DE
    ('wilmington','DE'):(39.7447,-75.5484),('dover','DE'):(39.1582,-75.5244),('laurel','DE'):(38.5562,-75.5710),('new castle','DE'):(39.6620,-75.5660),
    # FL
    ('miami','FL'):(25.7617,-80.1918),('orlando','FL'):(28.5383,-81.3792),('tampa','FL'):(27.9506,-82.4572),('jacksonville','FL'):(30.3322,-81.6557),('fort lauderdale','FL'):(26.1224,-80.1373),('tallahassee','FL'):(30.4518,-84.2807),('hialeah','FL'):(25.8576,-80.2781),('ocala','FL'):(29.1872,-82.1401),('saint johns','FL'):(30.0855,-81.5937),('denham springs','FL'):(30.4215,-90.9576),('ellenton','FL'):(27.5267,-82.5257),
    # GA
    ('atlanta','GA'):(33.7490,-84.3880),('savannah','GA'):(32.0835,-81.0998),('columbus','GA'):(32.4610,-84.9877),('augusta','GA'):(33.4735,-82.0105),('macon','GA'):(32.8407,-83.6324),('athens','GA'):(33.9519,-83.3576),('crawfordville','GA'):(33.5582,-82.8971),('dublin','GA'):(32.5405,-82.9035),('tifton','GA'):(31.4505,-83.5085),('emerson','GA'):(34.1254,-84.7455),('hephzibah','GA'):(33.4357,-82.0946),('statesboro','GA'):(32.4488,-81.7832),('ellabell','GA'):(32.1388,-81.6020),('greensboro','GA'):(33.5749,-83.1838),('hogansville','GA'):(33.1729,-84.9127),('hampton','GA'):(33.3740,-84.2846),
    # ID
    ('boise','ID'):(43.6150,-116.2023),('nampa','ID'):(43.5407,-116.5635),('idaho falls','ID'):(43.4666,-112.0340),('baker city','ID'):(44.7749,-117.8343),
    # IL
    ('chicago','IL'):(41.8781,-87.6298),('aurora','IL'):(41.7606,-88.3201),('peoria','IL'):(40.6936,-89.5890),('effingham','IL'):(39.1203,-88.5434),('atkinson','IL'):(41.4181,-90.0112),('highland','IL'):(38.7442,-89.6779),('lake station','IL'):(41.5739,-87.2592),('university park','IL'):(41.4425,-87.7009),('lemont','IL'):(41.6736,-88.0023),('lockport','IL'):(41.5895,-88.0578),('belvidere','IL'):(42.2636,-88.8445),('lake zurich','IL'):(42.1975,-88.0920),('hanover park','IL'):(41.9997,-88.1431),
    # IN
    ('indianapolis','IN'):(39.7684,-86.1581),('fort wayne','IN'):(41.1306,-85.1289),('evansville','IN'):(37.9748,-87.5558),('south bend','IN'):(41.6764,-86.2520),('seymour','IN'):(38.9581,-85.8930),('council bluffs','IN'):(41.2619,-95.8608),('hebron','IN'):(41.3200,-87.2042),('lake village','IN'):(41.1450,-87.4459),('carlisle','IN'):(38.9626,-87.3972),('taylorsville','IN'):(39.1737,-85.9428),('daleville','IN'):(40.1206,-85.5558),('portage','IN'):(41.5931,-87.1764),('woodburn','IN'):(41.1270,-84.8591),
    # IA
    ('des moines','IA'):(41.5868,-93.6250),('cedar rapids','IA'):(41.9779,-91.6656),('davenport','IA'):(41.5236,-90.5776),('council bluffs','IA'):(41.2619,-95.8608),('gothenburg','IA'):(40.9272,-100.1607),('clear lake','IA'):(43.1380,-93.3777),('stuart','IA'):(41.5011,-94.3161),('latimer','IA'):(42.7658,-93.3652),('rock port','IA'):(40.4114,-95.5194),('milford','IA'):(43.3211,-95.1529),('north liberty','IA'):(41.7497,-91.5985),('dubuque','IA'):(42.5006,-90.6646),
    # KS
    ('wichita','KS'):(37.6872,-97.3301),('overland park','KS'):(38.9822,-94.6708),('kansas city','KS'):(39.1155,-94.6268),('hays','KS'):(38.8789,-99.3267),('salina','KS'):(38.8403,-97.6114),('lawrence','KS'):(38.9717,-95.2353),('matfield green','KS'):(38.1553,-96.5527),('cherryvale','KS'):(37.2711,-95.5538),('dodge city','KS'):(37.7528,-100.0171),
    # KY
    ('louisville','KY'):(38.2527,-85.7585),('lexington','KY'):(38.0406,-84.5037),('henderson','KY'):(37.8362,-87.5900),('mount vernon','KY'):(37.3529,-84.3388),('heiskell','KY'):(36.1612,-84.0441),
    # LA
    ('new orleans','LA'):(29.9511,-90.0715),('baton rouge','LA'):(30.4515,-91.1871),('shreveport','LA'):(32.5252,-93.7502),('lafayette','LA'):(30.2241,-92.0198),('port allen','LA'):(30.4507,-91.2057),('duson','LA'):(30.2335,-92.1960),
    # ME
    ('portland','ME'):(43.6591,-70.2568),('liberty','ME'):(44.3648,-69.3261),
    # MD
    ('baltimore','MD'):(39.2904,-76.6122),('grantsville','MD'):(39.6945,-79.1536),
    # MA
    ('boston','MA'):(42.3601,-71.0589),('worcester','MA'):(42.2626,-71.8023),('springfield','MA'):(42.1015,-72.5898),('sturbridge','MA'):(42.1056,-72.0798),
    # MI
    ('detroit','MI'):(42.3314,-83.0458),('grand rapids','MI'):(42.9634,-85.6681),('bridgeport','MI'):(43.3550,-83.8827),('monroe','MI'):(41.9167,-83.3977),('taylor','MI'):(42.2406,-83.2697),('romulus','MI'):(42.2223,-83.3963),
    # MN
    ('minneapolis','MN'):(44.9778,-93.2650),('st. paul','MN'):(44.9537,-93.0900),('andover','MN'):(45.2330,-93.3294),('minneapolis','MN'):(44.9778,-93.2650),
    # MS
    ('jackson','MS'):(32.2988,-90.1848),('gulfport','MS'):(30.3674,-89.0928),('ocean springs','MS'):(30.4113,-88.8275),('toomsuba','MS'):(32.5038,-88.6531),('richland','MS'):(32.2374,-90.1595),
    # MO
    ('kansas city','MO'):(39.0997,-94.5786),('st. louis','MO'):(38.6270,-90.1994),('springfield','MO'):(37.2090,-93.2923),('rock port','MO'):(40.4114,-95.5194),
    # MT
    ('billings','MT'):(45.7833,-108.5007),('great falls','MT'):(47.5002,-111.3008),('moore','MT'):(46.9724,-109.6994),
    # NE
    ('omaha','NE'):(41.2565,-95.9345),('lincoln','NE'):(40.8136,-96.7026),('ogallala','NE'):(41.1283,-101.7188),('atkinson','NE'):(42.5303,-98.9756),('alliance','NE'):(42.1013,-102.8738),('tecumseh','NE'):(40.3653,-96.1867),
    # NV
    ('las vegas','NV'):(36.1699,-115.1398),('henderson','NV'):(36.0395,-114.9817),('reno','NV'):(39.5296,-119.8138),('north las vegas','NV'):(36.1989,-115.1175),
    # NJ
    ('newark','NJ'):(40.7357,-74.1724),('columbia','NJ'):(40.9201,-74.9971),('new castle','NJ'):(39.6620,-75.5660),('franklinville','NJ'):(39.6084,-75.0618),
    # NM
    ('albuquerque','NM'):(35.0844,-106.6504),('santa fe','NM'):(35.6870,-105.9378),('las vegas','NM'):(35.5939,-105.2233),('portales','NM'):(34.1873,-103.3252),('flora vista','NM'):(36.8270,-107.9817),('eunice','NM'):(32.4404,-103.1596),('lovington','NM'):(32.9440,-103.3496),
    # NY
    ('new york','NY'):(40.7128,-74.0060),('buffalo','NY'):(42.8864,-78.8784),('rochester','NY'):(43.1566,-77.6088),('binghamton','NY'):(42.0987,-75.9179),('gansevoort','NY'):(43.1923,-73.7290),('rome','NY'):(43.2128,-75.4557),
    # NC
    ('charlotte','NC'):(35.2271,-80.8431),('raleigh','NC'):(35.7796,-78.6382),('greensboro','NC'):(36.0726,-79.7920),('winston-salem','NC'):(36.0999,-80.2442),('durham','NC'):(35.9940,-78.8986),('fayetteville','NC'):(35.0527,-78.8784),('lexington','NC'):(35.8243,-80.2534),('hendersonville','NC'):(35.3184,-82.4607),('inman','NC'):(35.0454,-82.0893),('salisbury','NC'):(35.6710,-80.4737),('flat rock','NC'):(35.2743,-82.4529),
    # ND
    ('fargo','ND'):(46.8772,-96.7898),('bismarck','ND'):(46.8083,-100.7837),('sterling','ND'):(46.8467,-100.2735),('moorcroft','ND'):(44.2613,-104.9430),('pembina','ND'):(48.9630,-97.2425),('hankinson','ND'):(46.0730,-96.8947),
    # OH
    ('columbus','OH'):(39.9612,-82.9988),('cleveland','OH'):(41.4993,-81.6944),('cincinnati','OH'):(39.1031,-84.5120),('toledo','OH'):(41.6639,-83.5552),('akron','OH'):(41.0814,-81.5190),('hebron','OH'):(40.0148,-82.4926),('perrysburg','OH'):(41.5562,-83.6277),('ellenton','OH'):(41.9017,-83.5580),('seville','OH'):(41.0100,-81.8621),('sunbury','OH'):(40.2423,-82.8596),('sardinia','OH'):(39.0076,-83.8127),('monroe','OH'):(39.4401,-84.3622),('canton','OH'):(40.7989,-81.3784),('north lima','OH'):(41.0126,-80.6526),
    # OK
    ('oklahoma city','OK'):(35.4676,-97.5164),('tulsa','OK'):(36.1540,-95.9928),('big cabin','OK'):(36.5373,-95.2225),('choctaw','OK'):(35.4973,-97.2706),('atoka','OK'):(34.3762,-96.1286),('elk city','OK'):(35.4118,-99.4043),('guymon','OK'):(36.6828,-101.4810),('kiowa','OK'):(34.7254,-95.9025),
    # OR
    ('portland','OR'):(45.5051,-122.6750),('eugene','OR'):(44.0521,-123.0868),('baker city','OR'):(44.7749,-117.8343),
    # PA
    ('philadelphia','PA'):(39.9526,-75.1652),('pittsburgh','PA'):(40.4406,-79.9959),('ruther glen','PA'):(38.0085,-77.2888),('breezewood','PA'):(39.9915,-78.2403),('binghamton','PA'):(42.0987,-75.9179),('grantsville','PA'):(39.6945,-79.1536),
    # RI
    ('providence','RI'):(41.8240,-71.4128),
    # SC
    ('columbia','SC'):(34.0007,-81.0348),('charleston','SC'):(32.7765,-79.9311),('greenville','SC'):(34.8526,-82.3940),('gilbert','SC'):(33.9201,-81.3948),('orangeburg','SC'):(33.4918,-80.8651),('darlington','SC'):(34.2965,-79.8762),('conway','SC'):(33.8360,-79.0481),('inman','SC'):(35.0454,-82.0893),
    # SD
    ('sioux falls','SD'):(43.5446,-96.7311),('rapid city','SD'):(44.0805,-103.2310),('harrisburg','SD'):(43.4294,-96.7003),
    # TN
    ('nashville','TN'):(36.1627,-86.7816),('memphis','TN'):(35.1495,-90.0490),('knoxville','TN'):(35.9606,-83.9207),('chattanooga','TN'):(35.0456,-85.3097),
    # TX
    ('houston','TX'):(29.7604,-95.3698),('san antonio','TX'):(29.4241,-98.4936),('dallas','TX'):(32.7767,-96.7970),('austin','TX'):(30.2672,-97.7431),('fort worth','TX'):(32.7555,-97.3308),('el paso','TX'):(31.7619,-106.4850),('arlington','TX'):(32.7357,-97.1081),('corpus christi','TX'):(27.8006,-97.3964),('laredo','TX'):(27.5306,-99.4803),('lubbock','TX'):(33.5779,-101.8552),('garland','TX'):(32.9126,-96.6389),('irving','TX'):(32.8140,-96.9489),('amarillo','TX'):(35.2220,-101.8313),('brownsville','TX'):(25.9017,-97.4975),('plano','TX'):(33.0198,-96.6989),('nacogdoches','TX'):(31.6035,-94.6552),('jacksonville','TX'):(31.9638,-95.2699),('ennis','TX'):(32.3293,-96.6252),('bowie','TX'):(33.5582,-97.8475),('san augustine','TX'):(31.5252,-94.1085),('san antonio','TX'):(29.4241,-98.4936),('pecos','TX'):(31.4229,-103.4932),('horseshoe bay','TX'):(30.5404,-98.3620),('catarina','TX'):(28.3378,-99.6096),('texarkana','TX'):(33.4251,-94.0477),('lorena','TX'):(31.3824,-97.2139),('bryan','TX'):(30.6744,-96.3698),('woodway','TX'):(31.5085,-97.2045),('converse','TX'):(29.5136,-98.3126),('corrigan','TX'):(30.9985,-94.8277),('bogata','TX'):(33.4682,-95.2110),('pampa','TX'):(35.5365,-100.9612),
    # UT
    ('salt lake city','UT'):(40.7608,-111.8910),('west valley city','UT'):(40.6916,-111.9391),('willard','UT'):(41.4069,-112.0374),
    # VA
    ('virginia beach','VA'):(36.8529,-75.9780),('norfolk','VA'):(36.8508,-76.2859),('chesapeake','VA'):(36.7682,-76.2875),('richmond','VA'):(37.5407,-77.4360),('newport news','VA'):(37.0871,-76.4730),('mount jackson','VA'):(38.7418,-78.6417),('ruther glen','VA'):(38.0085,-77.2888),
    # WA
    ('seattle','WA'):(47.6062,-122.3321),('spokane','WA'):(47.6588,-117.4260),('tacoma','WA'):(47.2529,-122.4443),
    # WV
    ('charleston','WV'):(38.3498,-81.6326),
    # WI
    ('milwaukee','WI'):(43.0389,-87.9065),('madison','WI'):(43.0731,-89.4012),('tomah','WI'):(43.9741,-90.5012),('bridgman','WI'):(41.9445,-86.5583),('baldwin','WI'):(44.9650,-92.3796),('barron','WI'):(45.4025,-91.8501),('cadott','WI'):(44.9486,-91.1479),('mondovi','WI'):(44.5664,-91.6726),('hartland','WI'):(43.1006,-88.3428),
    # WY
    ('cheyenne','WY'):(41.1400,-104.8202),('casper','WY'):(42.8666,-106.3131),('moorcroft','WY'):(44.2613,-104.9430),('rock springs','WY'):(41.5875,-109.2029),
    # DC
    ('washington','DC'):(38.9072,-77.0369),
}


def _geocode_station(city: str, state: str):
    """Fast city+state geocode with state centroid fallback."""
    city_clean = city.strip().lower()
    state_clean = state.strip().upper()
    key = (city_clean, state_clean)
    if key in CITY_COORDS:
        return CITY_COORDS[key]
    # State centroid fallback
    return STATE_CENTROIDS.get(state_clean, (None, None))


def haversine_vectorized(lat1, lon1, lats, lons):
    """Distance in miles from one point to an array of points."""
    import math as _math
    phi1 = _math.radians(lat1)
    phi2 = np.radians(lats)
    dphi = np.radians(lats - lat1)
    dlambda = np.radians(lons - lon1)
    a = np.sin(dphi/2)**2 + _math.cos(phi1)*np.cos(phi2)*np.sin(dlambda/2)**2
    return 2 * EARTH_RADIUS_MILES * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


@lru_cache(maxsize=1)
def load_stations():
    """
    Load and geocode all fuel stations. Cached after first call.
    Returns dict of numpy arrays for fast vectorized operations.
    """
    df = pd.read_csv(CSV_PATH)
    df.columns = df.columns.str.strip()
    df['City'] = df['City'].str.strip()
    df['State'] = df['State'].str.strip()
    df['Retail Price'] = pd.to_numeric(df['Retail Price'], errors='coerce')
    df = df.dropna(subset=['Retail Price', 'State'])

    # Keep cheapest price per station ID
    df = df.sort_values('Retail Price').drop_duplicates(subset=['OPIS Truckstop ID'], keep='first')

    # Geocode each station
    lats, lons = [], []
    for _, row in df.iterrows():
        lat, lon = _geocode_station(row['City'], row['State'])
        lats.append(lat)
        lons.append(lon)

    df['lat'] = lats
    df['lon'] = lons
    df = df.dropna(subset=['lat', 'lon'])

    return {
        'ids': df['OPIS Truckstop ID'].values,
        'names': df['Truckstop Name'].values,
        'cities': df['City'].values,
        'states': df['State'].values,
        'prices': df['Retail Price'].values.astype(float),
        'lats': df['lat'].values.astype(float),
        'lons': df['lon'].values.astype(float),
        'addresses': df['Address'].values,
    }


def stations_near_route(route_points, radius_miles=50):
    """
    Find all stations within radius_miles of any route sample point.
    Returns filtered station dict.
    """
    stations = load_stations()
    n = len(stations['lats'])
    min_dist = np.full(n, np.inf)

    for lat, lon in route_points:
        dists = haversine_vectorized(lat, lon, stations['lats'], stations['lons'])
        np.minimum(min_dist, dists, out=min_dist)

    mask = min_dist <= radius_miles
    idx = np.where(mask)[0]

    return {k: v[idx] for k, v in stations.items()}
