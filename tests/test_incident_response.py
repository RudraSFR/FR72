import unittest
from src.incident_response import get_incident_guidance


class TestIncidentResponse(unittest.TestCase):
    def test_high_risk_with_verified_backup(self):
        result = get_incident_guidance(85, {"available": True, "verified": True})
        self.assertEqual(result["level"], "high")
        self.assertTrue(any("SHA-256 verification" in step for step in result["actions"]))

    def test_high_risk_without_verified_backup(self):
        result = get_incident_guidance(75, {"available": True, "verified": False})
        self.assertEqual(result["level"], "high")
        self.assertTrue(any("not passed verification" in step for step in result["actions"]))

    def test_medium_and_low_risk_guidance(self):
        med = get_incident_guidance(40, {"available": True, "verified": True})
        low = get_incident_guidance(10, {"available": True, "verified": True})
        self.assertEqual(med["level"], "medium")
        self.assertEqual(low["level"], "low")


if __name__ == "__main__":
    unittest.main()
