import gc
import os
import tempfile
import unittest

from src.assistant import generate_assistant_reply
from src.app import app
from src.backup import create_backup, restore_backup, verify_backup_integrity
from src.database import get_backups, get_events, init_db, log_event
from src.monitor import RansomwareMonitor


class TestFR72CompleteSuite(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "test_fr72.db")
        init_db(self.db_path)
        self.watch_dir = os.path.join(self.tmpdir.name, "watch")
        self.bkp_dir = os.path.join(self.tmpdir.name, "backups")
        os.makedirs(self.watch_dir, exist_ok=True)
        os.makedirs(self.bkp_dir, exist_ok=True)

    def tearDown(self) -> None:
        gc.collect()
        try:
            self.tmpdir.cleanup()
        except PermissionError:
            pass

    def test_db_log_and_fetch(self) -> None:
        log_event(r"C:\FR72_Test\a.txt", "rename", "CRITICAL", "burst", db_path=self.db_path)
        rows = get_events(severity="CRITICAL", db_path=self.db_path)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["severity"], "CRITICAL")

    def test_severity_thresholds(self) -> None:
        alerts = []
        mon = RansomwareMonitor(
            watch_dir=self.watch_dir,
            window_seconds=10,
            alert_threshold=5,
            warning_threshold=3,
            on_alert=lambda sev, det, files: alerts.append(sev),
        )
        import src.database as db_mod
        orig_default = db_mod.DEFAULT_DB_PATH
        db_mod.DEFAULT_DB_PATH = self.db_path
        try:
            self.assertEqual(mon.process_file_event(r"C:\FR72_Test\1.txt", "modify"), "INFO")
            self.assertEqual(mon.process_file_event(r"C:\FR72_Test\2.txt", "modify"), "INFO")
            self.assertEqual(mon.process_file_event(r"C:\FR72_Test\3.txt", "modify"), "WARNING")
            self.assertEqual(mon.process_file_event(r"C:\FR72_Test\4.txt", "modify"), "WARNING")
            self.assertEqual(mon.process_file_event(r"C:\FR72_Test\5.txt", "modify"), "WARNING")
            self.assertEqual(mon.process_file_event(r"C:\FR72_Test\6.txt", "rename"), "CRITICAL")
        finally:
            db_mod.DEFAULT_DB_PATH = orig_default

    def test_backup_verify_and_restore(self) -> None:
        import src.database as db_mod
        orig_default = db_mod.DEFAULT_DB_PATH
        db_mod.DEFAULT_DB_PATH = self.db_path
        try:
            target = os.path.join(self.watch_dir, "sample.txt")
            with open(target, "w", encoding="utf-8") as f:
                f.write("original clean data")

            snap_dir = create_backup(source_dir=self.watch_dir, backup_root=self.bkp_dir)
            self.assertTrue(snap_dir.exists())
            records = get_backups()
            self.assertEqual(len(records), 1)
            bid = records[0]["id"]

            verified = verify_backup_integrity(bid)
            self.assertTrue(verified[0]["verified"])

            with open(target, "w", encoding="utf-8") as f:
                f.write("encrypted payload")

            restored = restore_backup(bid)
            self.assertTrue(restored["verified"])
            with open(target, "r", encoding="utf-8") as f:
                self.assertEqual(f.read(), "original clean data")
        finally:
            db_mod.DEFAULT_DB_PATH = orig_default

    def test_dashboard_routes_and_guidance(self) -> None:
        client = app.test_client()
        for route in ["/", "/alerts", "/recovery", "/assistant", "/guide", "/settings"]:
            resp = client.get(route)
            self.assertEqual(resp.status_code, 200)
        resp_guide = client.get("/guide")
        self.assertIn(b"Incident Response Guidance", resp_guide.data)

    def test_assistant_rules(self) -> None:
        self.assertIn("ATTACK DETECTED PROTOCOL", generate_assistant_reply("attack", monitoring_active=True))
        self.assertIn("SHA-256", generate_assistant_reply("backup", monitoring_active=True))


if __name__ == "__main__":
    unittest.main()
