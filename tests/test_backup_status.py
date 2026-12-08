import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src import backup


class TestBackupStatus(unittest.TestCase):
    def test_no_backup_available(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(backup, "BACKUP_DIR", Path(temp)):
                result = backup.get_backup_status()

        self.assertFalse(result["available"])
        self.assertFalse(result["verified"])

    def test_valid_backup_passes_verification(self):
        with tempfile.TemporaryDirectory() as temp:
            backup_root = Path(temp)
            snapshot = backup_root / "backup_test"
            snapshot.mkdir()
            sample = snapshot / "sample.txt"
            sample.write_text("FR72 safe test content", encoding="utf-8")

            manifest = {
                "files": {
                    "sample.txt": backup.calculate_hash(sample)
                }
            }
            (snapshot / "manifest.json").write_text(
                json.dumps(manifest), encoding="utf-8"
            )

            with patch.object(backup, "BACKUP_DIR", backup_root):
                result = backup.get_backup_status()

        self.assertTrue(result["available"])
        self.assertTrue(result["verified"])
        self.assertEqual(result["file_count"], 1)

    def test_modified_backup_fails_verification(self):
        with tempfile.TemporaryDirectory() as temp:
            backup_root = Path(temp)
            snapshot = backup_root / "backup_test"
            snapshot.mkdir()
            sample = snapshot / "sample.txt"
            sample.write_text("Original content", encoding="utf-8")

            manifest = {
                "files": {
                    "sample.txt": backup.calculate_hash(sample)
                }
            }
            (snapshot / "manifest.json").write_text(
                json.dumps(manifest), encoding="utf-8"
            )

            sample.write_text("Changed content", encoding="utf-8")

            with patch.object(backup, "BACKUP_DIR", backup_root):
                result = backup.get_backup_status()

        self.assertTrue(result["available"])
        self.assertFalse(result["verified"])
        self.assertIn("SHA-256 mismatch", result["reason"])


if __name__ == "__main__":
    unittest.main()
