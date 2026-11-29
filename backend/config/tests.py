from unittest.mock import patch

from django.db import OperationalError
from django.test import SimpleTestCase
from django.urls import reverse
from rest_framework.test import APIClient


class OperationalChecksTests(SimpleTestCase):
    # SimpleTestCase disallows SQL: liveness must work without a database or datasets.
    def setUp(self):
        self.client = APIClient()

    def test_health_is_public_and_data_independent(self):
        response = self.client.get(reverse('health'), HTTP_ACCEPT='application/json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok', 'service': 'northstar-api'})

    def test_health_rejects_writes(self):
        self.assertEqual(self.client.post(reverse('health')).status_code, 405)

    @patch('config.views.connection')
    def test_ready_checks_database(self, connection):
        response = self.client.get(reverse('ready'))
        connection.cursor.return_value.__enter__.return_value.execute.assert_called_once_with('SELECT 1')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok', 'database': 'ok'})

    @patch('config.views.connection')
    def test_ready_reports_database_failure_without_leaking_details(self, connection):
        connection.cursor.side_effect = OperationalError('private connection details')
        response = self.client.get(reverse('ready'))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {'status': 'unavailable', 'database': 'unavailable'})

    def test_simulation_discovery_is_public_and_household_calculation_is_private(self):
        response = self.client.get(reverse('simulation:capabilities'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('manual', response.json()['assumption_methods'])
        preview = self.client.post(reverse('simulation:preview'), {}, format='json')
        self.assertEqual(preview.status_code, 403)
