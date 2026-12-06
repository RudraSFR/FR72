import shutil
import unittest
from pathlib import Path
from src import backup


class TestBackupAndRestore(unittest.TestCase):
    def test_create_and_restore_backup(self):
        backup.TEST_DIR.mkdir(parents=True, exist_ok=True)
        test_file = backup.TEST_DIR / "demo_doc.txt"
        test_file.write_text("Original clean content", encoding="utf-8")

        created_dir = backup.create_backup()
        try:
            test_file.unlink()
            locked_file = backup.TEST_DIR / "demo_doc.txt.locked"
            locked_file.write_text("Encrypted gibberish", encoding="utf-8")

            restored = backup.restore_latest_backup()
            self.assertTrue(restored)
            self.assertTrue(test_file.exists())
            self.assertEqual(test_file.read_text(encoding="utf-8"), "Original clean content")
            self.assertFalse(locked_file.exists())
        finally:
            if created_dir.exists():
                shutil.rmtree(created_dir, ignore_errors=True)
            if test_file.exists():
                test_file.unlink()


if __name__ == "__main__":
    unittest.main()
