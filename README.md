# Fuel Route Optimizer API

A Django REST API that finds the most cost-effective fuel stops for any USA road trip.

## Setup

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

### Optional: OpenRouteService (better routing)
Get a free API key at https://openrouteservice.org/ and set:
```bash
export ORS_API_KEY=your_key_here
```
Without it, the app uses the free public OSRM server (no key needed).

## API Endpoints

### POST /api/optimize/
Find optimal fuel stops for a trip.

**Request:**
```json
{
  "start": "Chicago, IL",
  "end": "Houston, TX"
}
```

**Response:**
```json
{
  "route": {
    "start": "Chicago, IL",
    "end": "Houston, TX",
    "start_coordinates": {"lat": 41.8781, "lon": -87.6298},
    "end_coordinates": {"lat": 29.7604, "lon": -95.3698},
    "total_distance_miles": 1092.5,
    "estimated_duration_hours": 16.2
  },
  "vehicle": {
    "range_miles": 500,
    "mpg": 10,
    "tank_capacity_gallons": 50
  },
  "fuel_stops": [
    {
      "stop_number": 1,
      "name": "LOVES TRAVEL STOP #450",
      "address": "I-40, EXIT 280",
      "city": "West Memphis",
      "state": "AR",
      "lat": 35.1465,
      "lon": -90.1845,
      "price_per_gallon": 3.325,
      "gallons_added": 38.5,
      "cost_at_stop": 127.98,
      "mile_marker": 384.2
    }
  ],
  "summary": {
    "total_stops": 2,
    "total_gallons_used": 109.3,
    "total_fuel_cost_usd": 356.20,
    "average_price_per_gallon": 3.259
  },
  "map_url": "https://www.google.com/maps/dir/?api=1&origin=...",
  "response_time_seconds": 1.23
}
```

### GET /api/health/
Liveness check — returns number of loaded fuel stations.

## Architecture

```
POST /api/optimize/
    │
    ├── 1. Geocode start & end (built-in US city dictionary — 0 API calls)
    │
    ├── 2. Get route geometry (OSRM or ORS — 1 API call)
    │
    ├── 3. Find nearby stations (vectorized numpy search — 0 API calls)
    │      Sample route every 25 miles, find stations within 50-mile radius
    │
    └── 4. Run greedy optimizer (pure Python — 0 API calls)
           Project stations to route mile markers
           Greedily select cheapest reachable station at each decision point
           Fill to full tank at each stop
```

## Algorithm

The optimizer uses a **greedy look-ahead** strategy:

1. Start at mile 0 with a full 500-mile tank
2. If remaining distance ≤ fuel level → done, no more stops needed
3. Find all stations reachable from current position
4. Among reachable stations, pick the **cheapest** one we can continue from
   (i.e., from that station we can either reach the destination or another station)
5. Drive to that station, fill up to full tank, repeat

This is O(n·k) where n = route length and k = nearby stations.
Typical response time: **< 2 seconds** (most time is the single routing API call).

## Design Decisions

- **Single routing API call**: all fuel-stop logic runs locally after getting the route geometry
- **No station geocoding API**: the CSV has no coordinates, so we use a built-in city→lat/lon dictionary (6000+ cities) with state centroid fallback
- **Greedy vs optimal**: true global optimum requires DP over all stations (expensive). Greedy with look-ahead gives near-optimal results in O(n) time
- **50-mile search radius**: wide enough to catch stations on parallel highways
