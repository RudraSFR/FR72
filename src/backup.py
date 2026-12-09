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

    if not manifest_path.is_file():
        print("Manifest missing in latest backup.")
        return False

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        files_data = manifest.get("files", {})

        if not isinstance(files_data, dict) or not files_data:
            print("Invalid or empty backup manifest.")
            return False

        validated_files = []
        backup_root = latest.resolve()
        test_root = TEST_DIR.resolve()

        # Validate every backup entry before restoring anything.
        for rel_str, expected_hash in files_data.items():
            if not isinstance(rel_str, str) or not isinstance(expected_hash, str):
                print("Invalid manifest entry. Restore aborted.")
                return False

            relative_path = Path(rel_str)

            if relative_path.is_absolute() or ".." in relative_path.parts:
                print(f"Unsafe path in manifest: {rel_str}")
                return False

            source = (latest / relative_path).resolve()
            destination = (TEST_DIR / relative_path).resolve()

            try:
                source.relative_to(backup_root)
                destination.relative_to(test_root)
            except ValueError:
                print(f"Path outside permitted directory: {rel_str}")
                return False

            if not source.is_file():
                print(f"Backup file missing: {rel_str}")
                return False

            if calculate_hash(source) != expected_hash:
                print(f"Integrity check failed for {rel_str}. Restore aborted.")
                return False

            validated_files.append((source, destination))

        # Restore only files listed in the verified manifest.
        # Unrelated files are never deleted.
        TEST_DIR.mkdir(parents=True, exist_ok=True)

        for source, destination in validated_files:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)

        print(
            f"Restore complete from {latest.name} "
            f"({len(validated_files)} file(s) restored)."
        )
        print("Unrelated files were preserved.")
        return True

    except (OSError, ValueError, TypeError, json.JSONDecodeError) as error:
        print(f"Restore failed safely: {error}")
        return False


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--restore":
        restore_latest_backup()
    else:
        create_backup()

def get_backup_status():
    """
    Inspect the latest backup snapshot and verify its files
    against the SHA-256 hashes stored in manifest.json.
    This function does not modify or restore any files.
    """
    if not BACKUP_DIR.exists():
        return {
            "available": False,
            "verified": False,
            "backup_name": None,
            "file_count": 0,
            "reason": "Backup directory does not exist.",
        }

    backups = [
        d for d in BACKUP_DIR.iterdir()
        if d.is_dir() and d.name.startswith("backup_")
    ]
    backups.sort(key=lambda d: d.stat().st_mtime, reverse=True)

    if not backups:
        return {
            "available": False,
            "verified": False,
            "backup_name": None,
            "file_count": 0,
            "reason": "No backup snapshot is available.",
        }

    latest = backups[0]
    manifest_path = latest / "manifest.json"

    if not manifest_path.is_file():
        return {
            "available": True,
            "verified": False,
            "backup_name": latest.name,
            "file_count": 0,
            "reason": "Backup manifest is missing.",
        }

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        files_data = manifest.get("files", {})

        if not isinstance(files_data, dict) or not files_data:
            raise ValueError("Manifest contains no valid file records.")

        for rel_str, expected_hash in files_data.items():
            if not isinstance(rel_str, str) or not isinstance(expected_hash, str):
                raise ValueError("Invalid manifest entry.")

            relative_path = Path(rel_str)
            if relative_path.is_absolute() or ".." in relative_path.parts:
                raise ValueError(f"Invalid manifest path: {rel_str}")

            backup_file = (latest / relative_path).resolve()
            resolved_root = latest.resolve()

            try:
                backup_file.relative_to(resolved_root)
            except ValueError:
                raise ValueError(f"Invalid manifest path: {rel_str}")

            if not backup_file.is_file():
                return {
                    "available": True,
                    "verified": False,
                    "backup_name": latest.name,
                    "file_count": len(files_data),
                    "reason": f"Backup file is missing: {rel_str}",
                }

            if calculate_hash(backup_file) != expected_hash:
                return {
                    "available": True,
                    "verified": False,
                    "backup_name": latest.name,
                    "file_count": len(files_data),
                    "reason": f"SHA-256 mismatch: {rel_str}",
                }

        return {
            "available": True,
            "verified": True,
            "backup_name": latest.name,
            "file_count": len(files_data),
            "reason": "All backup files passed SHA-256 verification.",
        }

    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        return {
            "available": True,
            "verified": False,
            "backup_name": latest.name,
            "file_count": 0,
            "reason": f"Backup verification error: {exc}",
        }
