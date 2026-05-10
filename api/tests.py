import os
from django.test import TestCase
from rest_framework.test import APIClient


class OptimizeRouteTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_health_check(self):
        """Health check loads all fuel stations."""
        response = self.client.get('/api/health/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['status'], 'ok')
        self.assertGreater(response.data['fuel_stations_loaded'], 1000)

    def test_optimize_missing_fields(self):
        """Returns 400 when both fields missing."""
        response = self.client.post('/api/optimize/', {}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('error', response.data)

    def test_optimize_missing_end(self):
        """Returns 400 when end field missing."""
        response = self.client.post('/api/optimize/', {'start': 'Chicago, IL'}, format='json')
        self.assertEqual(response.status_code, 400)

    def test_optimize_invalid_location(self):
        """Returns 400 for unrecognized city."""
        response = self.client.post('/api/optimize/', {
            'start': 'Fakecity, XX',
            'end': 'Houston, TX',
        }, format='json')
        self.assertEqual(response.status_code, 400)

    def test_optimize_chicago_to_houston(self):
        """
        Full integration test: Chicago, IL → Houston, TX.
        Skipped if routing API is not reachable (sandbox environment).
        """
        response = self.client.post('/api/optimize/', {
            'start': 'Chicago, IL',
            'end': 'Houston, TX',
        }, format='json')

        if response.status_code == 502:
            self.skipTest('Routing API not reachable in this environment')

        self.assertEqual(response.status_code, 200)
        data = response.data

        self.assertIn('route', data)
        self.assertGreater(data['route']['total_distance_miles'], 900)

        self.assertIn('fuel_stops', data)
        for stop in data['fuel_stops']:
            self.assertIn('name', stop)
            self.assertGreater(stop['price_per_gallon'], 1.0)
            self.assertGreater(stop['cost_at_stop'], 0)

        self.assertGreater(data['summary']['total_fuel_cost_usd'], 0)
        self.assertIn('google.com/maps', data['map_url'])
        self.assertLess(data['response_time_seconds'], 15)
