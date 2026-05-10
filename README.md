<p align="center">
  <img src="banner.svg" alt="Fuel Route Optimizer" width="900"/>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Django-6.0-092E20?style=for-the-badge&logo=django&logoColor=white"/>
  <img src="https://img.shields.io/badge/Django_REST-3.15-2ecc71?style=for-the-badge&logo=django&logoColor=white"/>
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white"/>
  <img src="https://img.shields.io/badge/Routing-OSRM-27ae60?style=for-the-badge&logo=openstreetmap&logoColor=white"/>
  <img src="https://img.shields.io/badge/Stations-6626-1abc9c?style=for-the-badge&logo=gasstation&logoColor=white"/>
</p>

<p align="center">
  <b>A Django REST API that finds the most cost-effective fuel stops for any USA road trip.</b><br/>
  Real fuel price data · Single routing API call · Greedy optimization algorithm
</p>

---

## 🚀 Quick Start

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Then hit the API:

```bash
curl -X POST http://localhost:8000/api/optimize/ \
  -H "Content-Type: application/json" \
  -d '{"start": "Chicago, IL", "end": "Houston, TX"}'
```

---

## 📡 API Endpoints

### `POST /api/optimize/`
Find optimal fuel stops for a USA road trip.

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
    "total_distance_miles": 1082.0,
    "estimated_duration_hours": 19.6
  },
  "vehicle": {
    "range_miles": 500,
    "mpg": 10,
    "tank_capacity_gallons": 50
  },
  "fuel_stops": [
    {
      "stop_number": 1,
      "name": "HUCKS FOOD & FUEL #379",
      "address": "I-57, EXIT 53",
      "city": "Marion",
      "state": "IL",
      "lat": 40.349457,
      "lon": -88.986137,
      "price_per_gallon": 2.929,
      "gallons_added": 13.41,
      "cost_at_stop": 39.28,
      "mile_marker": 134.1
    }
  ],
  "summary": {
    "total_stops": 3,
    "total_gallons_used": 108.2,
    "total_fuel_cost_usd": 232.39,
    "average_price_per_gallon": 2.148
  },
  "map_url": "https://www.google.com/maps/dir/?api=1&origin=...",
  "response_time_seconds": 2.19
}
```

### `GET /api/health/`
Liveness check.
```json
{
  "status": "ok",
  "fuel_stations_loaded": 6626,
  "vehicle_range_miles": 500.0,
  "mpg": 10.0
}
```

---

## 🧠 How It Works

```
POST /api/optimize/
    │
    ├── 1. Geocode start & end ──────── Built-in US city dict (0 API calls, instant)
    │
    ├── 2. Get route geometry ────────── OSRM public server  (1 API call)
    │
    ├── 3. Find nearby stations ──────── Vectorized numpy search (0 API calls)
    │       Sample route every 25 miles
    │       Find all stations within 50-mile radius
    │
    └── 4. Greedy optimizer ──────────── Pure Python (0 API calls)
            Project stations → mile markers
            Pick cheapest reachable station
            Fill to full tank, repeat
```

### Algorithm

| Step | Detail |
|------|--------|
| 🗺️ Routing | One call to OSRM (free, no key needed) returns full route geometry |
| 📍 Station Search | Vectorized haversine across 6,626 stations in milliseconds |
| ⚡ Optimization | Greedy look-ahead: pick cheapest station we can reach that lets us continue |
| ⛽ Fueling | Always fill to full tank at each stop |

---

## 🏗️ Project Structure

```
fuel_optimizer/
├── api/
│   ├── geocoder.py      # Built-in US city → lat/lon dictionary
│   ├── routing.py       # OSRM route fetching (1 API call)
│   ├── fuel_data.py     # CSV loader + numpy spatial search
│   ├── optimizer.py     # Greedy fuel-stop algorithm
│   ├── views.py         # REST endpoints
│   ├── urls.py
│   └── fuel_prices.csv  # 6,626 US fuel stations with prices
├── fuel_optimizer/
│   ├── settings.py
│   └── urls.py
├── requirements.txt
└── manage.py
```

---

## ⚙️ Optional: Better Routing

Get a free API key at [openrouteservice.org](https://openrouteservice.org/) for more accurate routing:

```bash
export ORS_API_KEY=your_key_here
```

Without it, the app uses the free public OSRM server — works great out of the box.

---

## 🧪 Running Tests

```bash
python manage.py test api
```
