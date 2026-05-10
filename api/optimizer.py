"""
Fuel stop optimizer — Greedy with look-ahead.

Logic:
  - Start with full tank (500 miles range)
  - Project all nearby stations onto the route by mile marker
  - From current position, if we can reach the destination -> done
  - Otherwise, among stations reachable from here (within fuel_level miles):
      * Look at stations in the window [current, current + range]
      * Pick the cheapest one, BUT only if we MUST stop before it
        (i.e., if skipping it means we can't reach anything else with fuel)
      * In practice: scan window from cheapest; stop at cheapest we can reach
        after filling up there still gets us forward.
  - Fill up to full tank at each stop.
"""

import numpy as np
from .fuel_data import load_stations, stations_near_route
from .routing import cumulative_distances, _haversine

VEHICLE_RANGE_MILES = 500.0
MPG = 10.0
TANK_CAPACITY = VEHICLE_RANGE_MILES / MPG  # 50 gallons


def project_stations_to_route(nearby, geometry, cum_dists):
    """Project each station to its closest mile-marker on the route."""
    geom_lats = np.array([p[0] for p in geometry])
    geom_lons = np.array([p[1] for p in geometry])
    cum = np.array(cum_dists)

    n = len(nearby['lats'])
    mile_markers = np.zeros(n)

    for i in range(n):
        slat, slon = nearby['lats'][i], nearby['lons'][i]
        # Vectorized distance from this station to every route point
        dlat = np.radians(geom_lats - slat)
        dlon = np.radians(geom_lons - slon)
        phi1 = np.radians(slat)
        phi2 = np.radians(geom_lats)
        a = np.sin(dlat/2)**2 + np.cos(phi1)*np.cos(phi2)*np.sin(dlon/2)**2
        dists = 2 * 3958.8 * np.arcsin(np.sqrt(np.clip(a, 0, 1)))
        best = np.argmin(dists)
        mile_markers[i] = cum[best]

    return mile_markers


def find_optimal_stops(geometry, nearby_stations, total_distance_miles):
    """
    Greedy fuel stop selection.
    Returns (list_of_stops, total_cost).
    """
    cum_dists = cumulative_distances(geometry)
    mile_markers = project_stations_to_route(nearby_stations, geometry, cum_dists)

    # Sort everything by mile marker
    order = np.argsort(mile_markers)
    mm = mile_markers[order]
    prices = nearby_stations['prices'][order].astype(float)
    names = nearby_stations['names'][order]
    cities = nearby_stations['cities'][order]
    states = nearby_stations['states'][order]
    lats = nearby_stations['lats'][order].astype(float)
    lons = nearby_stations['lons'][order].astype(float)
    addresses = nearby_stations['addresses'][order]

    current_mile = 0.0
    fuel_miles = VEHICLE_RANGE_MILES  # start full
    stops = []
    total_cost = 0.0
    visited = set()

    MAX_ITERATIONS = 50  # safety guard

    for _ in range(MAX_ITERATIONS):
        remaining = total_distance_miles - current_mile

        # Can we reach the destination?
        if fuel_miles >= remaining:
            break

        # Stations reachable from here
        reachable = np.where(
            (mm > current_mile + 0.5) &
            (mm <= current_mile + fuel_miles)
        )[0]

        if len(reachable) == 0:
            # No stations in range — stuck (shouldn't happen with dense data)
            break

        # Among reachable, pick cheapest
        # But prefer stations that are far enough ahead to make progress
        # Strategy: find the cheapest station we can reach, then verify
        # we can continue from there (i.e., there's another station within 500mi or dest is reachable)
        
        best_idx = None
        best_price = float('inf')

        for idx in reachable:
            if idx in visited:
                continue
            p = prices[idx]
            station_mile = mm[idx]

            # Can we continue from this station?
            # Either reach destination, or reach another station
            can_continue = (total_distance_miles - station_mile) <= VEHICLE_RANGE_MILES
            if not can_continue:
                next_stations = np.where(
                    (mm > station_mile + 0.5) &
                    (mm <= station_mile + VEHICLE_RANGE_MILES)
                )[0]
                can_continue = len(next_stations) > 0

            if can_continue and p < best_price:
                best_price = p
                best_idx = idx

        if best_idx is None:
            # All reachable stations are dead ends; just take the farthest one
            best_idx = reachable[np.argmax(mm[reachable])]

        visited.add(best_idx)
        station_mile = mm[best_idx]
        miles_traveled = station_mile - current_mile

        # Fuel consumed getting here
        gallons_used = miles_traveled / MPG
        fuel_miles -= miles_traveled

        # Fill to full
        gallons_to_add = TANK_CAPACITY - (fuel_miles / MPG)
        gallons_to_add = max(0.0, min(gallons_to_add, TANK_CAPACITY))
        cost = gallons_to_add * prices[best_idx]
        total_cost += cost
        fuel_miles = VEHICLE_RANGE_MILES  # topped up

        stops.append({
            'stop_number': len(stops) + 1,
            'name': str(names[best_idx]),
            'address': str(addresses[best_idx]),
            'city': str(cities[best_idx]).strip(),
            'state': str(states[best_idx]).strip(),
            'lat': float(lats[best_idx]),
            'lon': float(lons[best_idx]),
            'price_per_gallon': round(float(prices[best_idx]), 3),
            'gallons_added': round(gallons_to_add, 2),
            'cost_at_stop': round(float(cost), 2),
            'mile_marker': round(float(station_mile), 1),
        })

        current_mile = station_mile

    return stops, round(total_cost, 2)


def build_map_url(start_lat, start_lon, end_lat, end_lon, stops):
    """Build a Google Maps URL with all waypoints."""
    if stops:
        waypoints = '|'.join(f'{s["lat"]},{s["lon"]}' for s in stops)
        return (
            f'https://www.google.com/maps/dir/?api=1'
            f'&origin={start_lat},{start_lon}'
            f'&destination={end_lat},{end_lon}'
            f'&waypoints={waypoints}'
            f'&travelmode=driving'
        )
    return (
        f'https://www.google.com/maps/dir/?api=1'
        f'&origin={start_lat},{start_lon}'
        f'&destination={end_lat},{end_lon}'
        f'&travelmode=driving'
    )
