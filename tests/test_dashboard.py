import unittest
from src import app as dashboard_app


class TestDashboardIntegration(unittest.TestCase):
    def setUp(self):
        self.client = dashboard_app.app.test_client()

    def test_dashboard_renders_incident_guidance(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn("Incident Response Guidance", html)
        self.assertIn("Backup and Recovery Status", html)


if __name__ == "__main__":
    unittest.main()
