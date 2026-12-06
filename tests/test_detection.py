import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))

import monitor


class TestDetection(unittest.TestCase):
    def setUp(self):
        monitor.clear_history()

    def test_single_file_edit_is_low_risk(self):
        score, reason = monitor.assess_risk("MODIFIED", "test_files/notes.txt", 100.0)
        self.assertLess(score, 30)
        self.assertIn("Low risk", reason)

    def test_moderate_multi_file_changes_are_medium_risk(self):
        t = 200.0
        for i in range(4):
            score, reason = monitor.assess_risk(
                "MODIFIED", f"test_files/file_{i}.txt", t + i * 0.5
            )
        self.assertGreaterEqual(score, 30)
        self.assertLess(score, 70)
        self.assertIn("Medium risk", reason)

    def test_rapid_multi_file_burst_is_high_risk(self):
        t = 300.0
        for i in range(8):
            score, reason = monitor.assess_risk(
                "MODIFIED", f"test_files/doc_{i}.txt", t + i * 0.4
            )
        self.assertGreaterEqual(score, 70)
        self.assertIn("High risk", reason)

    def test_suspicious_extension_rename_triggers_high_risk(self):
        t = 400.0
        for i in range(3):
            monitor.assess_risk("MODIFIED", f"test_files/report_{i}.docx", t + i * 0.3)

        score, reason = monitor.assess_risk(
            "RENAMED/MOVED",
            "test_files/report_3.docx.locked",
            t + 1.0,
            old_path="test_files/report_3.docx",
        )
        self.assertGreaterEqual(score, 70)
        self.assertIn("High risk", reason)

    def test_window_resets_after_ten_seconds(self):
        t = 500.0
        for i in range(7):
            monitor.assess_risk("MODIFIED", f"test_files/temp_{i}.txt", t + i * 0.2)

        score, reason = monitor.assess_risk("MODIFIED", "test_files/clean.txt", t + 15.0)
        self.assertLess(score, 30)
        self.assertIn("Low risk", reason)


if __name__ == "__main__":
    unittest.main()
