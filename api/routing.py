"""
Routing module.

Geocoding: Built-in US city dictionary (zero API calls, instant).
Route: OSRM public demo server (ONE API call, free, no key needed).
      Or OpenRouteService if ORS_API_KEY env var is set.
"""

import os
import math
import requests
from .geocoder import geocode as _geocode_local

ORS_API_KEY = os.environ.get('ORS_API_KEY', '')
ORS_BASE = 'https://api.openrouteservice.org/v2'
EARTH_RADIUS_MILES = 3958.8


def geocode_location(place_name: str) -> tuple[float, float]:
    """
    Return (lat, lon) for a US place name.
    Uses built-in dictionary — no external API call.
    """
    return _geocode_local(place_name)


def get_route(start_lat, start_lon, end_lat, end_lon):
    """
    Get driving route between two points. Makes ONE API call.
    Returns: (distance_miles, duration_seconds, geometry_points)
    geometry_points: list of (lat, lon) tuples along the route.
    """
    if ORS_API_KEY:
        return _get_route_ors(start_lat, start_lon, end_lat, end_lon)
    return _get_route_osrm(start_lat, start_lon, end_lat, end_lon)


def _get_route_ors(start_lat, start_lon, end_lat, end_lon):
    """Route via OpenRouteService (requires ORS_API_KEY env var)."""
    url = f'{ORS_BASE}/directions/driving-car/geojson'
    headers = {'Authorization': ORS_API_KEY, 'Content-Type': 'application/json'}
    body = {'coordinates': [[start_lon, start_lat], [end_lon, end_lat]]}
    resp = requests.post(url, json=body, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    feature = data['features'][0]
    props = feature['properties']['summary']
    distance_miles = props['distance'] * 0.000621371
    duration_seconds = props['duration']
    coords = feature['geometry']['coordinates']
    geometry = [(c[1], c[0]) for c in coords]
    return distance_miles, duration_seconds, geometry


def _get_route_osrm(start_lat, start_lon, end_lat, end_lon):
    """Route via public OSRM demo server (no key needed, free)."""
    url = (
        f'http://router.project-osrm.org/route/v1/driving/'
        f'{start_lon},{start_lat};{end_lon},{end_lat}'
        f'?overview=full&geometries=geojson&steps=false'
    )
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    route = data['routes'][0]
    distance_miles = route['distance'] * 0.000621371
    duration_seconds = route['duration']
    coords = route['geometry']['coordinates']
    geometry = [(c[1], c[0]) for c in coords]
    return distance_miles, duration_seconds, geometry


def sample_route_points(geometry, interval_miles=25):
    """Sample points along the route every ~interval_miles for station search."""
    if len(geometry) < 2:
        return geometry
    sampled = [geometry[0]]
    accumulated = 0.0
    for i in range(1, len(geometry)):
        seg = _haversine(*geometry[i-1], *geometry[i])
        accumulated += seg
        if accumulated >= interval_miles:
            sampled.append(geometry[i])
            accumulated = 0.0
    if geometry[-1] not in sampled:
        sampled.append(geometry[-1])
    return sampled


def cumulative_distances(geometry):
    """Return cumulative distance (miles) at each geometry point."""
    dists = [0.0]
    for i in range(1, len(geometry)):
        dists.append(dists[-1] + _haversine(*geometry[i-1], *geometry[i]))
    return dists


def _haversine(lat1, lon1, lat2, lon2):
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
    return 2 * EARTH_RADIUS_MILES * math.asin(math.sqrt(a))
