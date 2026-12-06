import hashlib
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
TEST_DIR = PROJECT_DIR / "test_files"
BACKUP_DIR = PROJECT_DIR / "backups"


def calculate_hash(file_path):
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def create_backup():
    TEST_DIR.mkdir(parents=True, exist_ok=True)
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    files = [p for p in TEST_DIR.rglob("*") if p.is_file()]
    if not files:
        sample = TEST_DIR / "important_notes.txt"
        sample.write_text("FR72 sample protected file.\n", encoding="utf-8")
        files = [sample]

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    target_dir = BACKUP_DIR / f"backup_{timestamp}"
    target_dir.mkdir(parents=True, exist_ok=True)

    manifest_files = {}
    for src_file in files:
        rel_path = src_file.relative_to(TEST_DIR)
        dest_file = target_dir / rel_path
        dest_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_file, dest_file)
        manifest_files[rel_path.as_posix()] = calculate_hash(dest_file)

    manifest = {
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "file_count": len(manifest_files),
        "files": manifest_files,
    }
    (target_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print(f"Backup created: {target_dir.name} ({len(manifest_files)} file(s))")
    return target_dir


def restore_latest_backup():
    if not BACKUP_DIR.exists():
        print("No backups folder found.")
        return False

    backups = [
        d for d in BACKUP_DIR.iterdir()
        if d.is_dir() and d.name.startswith("backup_")
    ]
    backups.sort(key=lambda d: d.stat().st_mtime, reverse=True)
    if not backups:
        print("No backup snapshot available to restore.")
        return False

    latest = backups[0]
    manifest_path = latest / "manifest.json"
    if not manifest_path.exists():
        print("Manifest missing in latest backup.")
        return False

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    files_data = manifest.get("files", {})

    for rel_str, expected_hash in files_data.items():
        backup_file = latest / Path(rel_str)
        if not backup_file.is_file() or calculate_hash(backup_file) != expected_hash:
            print(f"Integrity check failed for {rel_str}. Restore aborted.")
            return False

    TEST_DIR.mkdir(parents=True, exist_ok=True)
    for item in TEST_DIR.iterdir():
        if item.is_file():
            item.unlink()
        elif item.is_dir():
            shutil.rmtree(item)

    for rel_str in files_data:
        src_file = latest / Path(rel_str)
        dest_file = TEST_DIR / Path(rel_str)
        dest_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_file, dest_file)

    print(f"Restore complete from {latest.name} ({len(files_data)} file(s) restored).")
    return True


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--restore":
        restore_latest_backup()
    else:
        create_backup()
