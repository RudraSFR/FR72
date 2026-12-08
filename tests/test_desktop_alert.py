import unittest
from unittest.mock import patch, MagicMock

from src import desktop_alert


class TestDesktopAlert(unittest.TestCase):
    def setUp(self):
        desktop_alert._last_alert_time = None

    def test_alert_message_contains_risk_and_backup_status(self):
        message = desktop_alert.build_alert_message(
            85,
            "Rapid changes across multiple files",
            {
                "available": True,
                "verified": True,
                "backup_name": "backup_test",
                "file_count": 7,
            },
        )

        self.assertIn("85/100", message)
        self.assertIn("Rapid changes", message)
        self.assertIn("backup_test", message)
        self.assertIn("Verified backup", message)

    def test_low_risk_does_not_trigger_alert(self):
        with patch.object(desktop_alert.platform, "system", return_value="Windows"):
            result = desktop_alert.notify_high_risk_alert(
                20, "Normal activity", {"available": False, "verified": False}
            )

        self.assertFalse(result)

    def test_high_risk_starts_background_alert(self):
        mock_thread = MagicMock()

        with patch.object(desktop_alert.platform, "system", return_value="Windows"), \
             patch.object(desktop_alert.time, "monotonic", return_value=1000.0), \
             patch.object(desktop_alert, "Thread", return_value=mock_thread):
            result = desktop_alert.notify_high_risk_alert(
                85,
                "Suspicious file activity",
                {"available": True, "verified": True, "backup_name": "backup_test", "file_count": 7},
            )

        self.assertTrue(result)
        mock_thread.start.assert_called_once()

    def test_cooldown_prevents_duplicate_alerts(self):
        mock_thread = MagicMock()

        with patch.object(desktop_alert.platform, "system", return_value="Windows"), \
             patch.object(desktop_alert.time, "monotonic", return_value=1000.0), \
             patch.object(desktop_alert, "Thread", return_value=mock_thread):
            first = desktop_alert.notify_high_risk_alert(
                85, "Test alert", {"available": False, "verified": False}
            )
            second = desktop_alert.notify_high_risk_alert(
                90, "Repeated test alert", {"available": False, "verified": False}
            )

        self.assertTrue(first)
        self.assertFalse(second)
        mock_thread.start.assert_called_once()

    def test_non_windows_system_skips_popup(self):
        with patch.object(desktop_alert.platform, "system", return_value="Linux"):
            result = desktop_alert.notify_high_risk_alert(
                90, "Test alert", {"available": False, "verified": False}
            )

        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()

