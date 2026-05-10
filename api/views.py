"""
API Views for the Fuel Route Optimizer.
"""

import time
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .routing import geocode_location, get_route, sample_route_points
from .fuel_data import stations_near_route
from .optimizer import find_optimal_stops, build_map_url, VEHICLE_RANGE_MILES, MPG


class OptimizeRouteView(APIView):
    """
    POST /api/optimize/
    
    Body:
        {
            "start": "New York, NY",
            "end": "Los Angeles, CA"
        }

    Returns the optimal fuel stops and total trip cost.
    """

    def post(self, request):
        t0 = time.time()

        start = request.data.get('start', '').strip()
        end = request.data.get('end', '').strip()

        if not start or not end:
            return Response(
                {'error': 'Both "start" and "end" fields are required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # --- Step 1: Geocode both locations ---
        try:
            start_lat, start_lon = geocode_location(start)
        except Exception as e:
            return Response(
                {'error': f'Could not geocode start location "{start}": {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            end_lat, end_lon = geocode_location(end)
        except Exception as e:
            return Response(
                {'error': f'Could not geocode end location "{end}": {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # --- Step 2: Get route (ONE routing API call) ---
        try:
            distance_miles, duration_seconds, geometry = get_route(
                start_lat, start_lon, end_lat, end_lon
            )
        except Exception as e:
            return Response(
                {'error': f'Routing failed: {str(e)}'},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        # --- Step 3: Sample route & find nearby stations (all local) ---
        route_samples = sample_route_points(geometry, interval_miles=25)
        nearby = stations_near_route(route_samples, radius_miles=50)

        if len(nearby['lats']) == 0:
            return Response(
                {'error': 'No fuel stations found along this route.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        # --- Step 4: Run optimizer (local, no API calls) ---
        stops, total_fuel_cost = find_optimal_stops(geometry, nearby, distance_miles)

        # --- Step 5: Calculate total gallons used ---
        total_gallons = distance_miles / MPG
        
        # Build map URL
        map_url = build_map_url(start_lat, start_lon, end_lat, end_lon, stops)

        elapsed = round(time.time() - t0, 2)

        return Response({
            'route': {
                'start': start,
                'end': end,
                'start_coordinates': {'lat': start_lat, 'lon': start_lon},
                'end_coordinates': {'lat': end_lat, 'lon': end_lon},
                'total_distance_miles': round(distance_miles, 1),
                'estimated_duration_hours': round(duration_seconds / 3600, 1),
            },
            'vehicle': {
                'range_miles': VEHICLE_RANGE_MILES,
                'mpg': MPG,
                'tank_capacity_gallons': VEHICLE_RANGE_MILES / MPG,
            },
            'fuel_stops': stops,
            'summary': {
                'total_stops': len(stops),
                'total_gallons_used': round(total_gallons, 2),
                'total_fuel_cost_usd': total_fuel_cost,
                'average_price_per_gallon': round(total_fuel_cost / total_gallons, 3) if total_gallons > 0 else 0,
            },
            'map_url': map_url,
            'response_time_seconds': elapsed,
        })

    def get(self, request):
        """Return API usage info on GET."""
        return Response({
            'endpoint': '/api/optimize/',
            'method': 'POST',
            'description': 'Find optimal fuel stops for a USA road trip.',
            'body': {
                'start': 'Starting location (e.g. "New York, NY")',
                'end': 'Destination (e.g. "Los Angeles, CA")',
            },
            'example': {
                'start': 'Chicago, IL',
                'end': 'Houston, TX',
            },
        })


class HealthCheckView(APIView):
    """GET /api/health/ — quick liveness check."""

    def get(self, request):
        from .fuel_data import load_stations
        stations = load_stations()
        return Response({
            'status': 'ok',
            'fuel_stations_loaded': len(stations['lats']),
            'vehicle_range_miles': VEHICLE_RANGE_MILES,
            'mpg': MPG,
        })
