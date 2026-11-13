
import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path


# ==============================
# FR72 PATH CONFIGURATION
# ==============================

PROJECT_DIR = Path(__file__).resolve().parent.parent
TEST_DIR = PROJECT_DIR / "test_files"
BACKUP_DIR = PROJECT_DIR / "backups"


# ==============================
# SHA-256 HASH FUNCTION
# ==============================

def calculate_hash(file_path):
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(4096), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


# ==============================
# BACKUP LIST
# ==============================

def get_backups():
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    backups = [
        folder for folder in BACKUP_DIR.iterdir()
        if folder.is_dir() and folder.name.startswith("backup_")
    ]

    return sorted(
        backups,
        key=lambda folder: folder.stat().st_mtime,
        reverse=True
    )


# ==============================
# CREATE BACKUP
# ==============================

def create_backup():
    if not TEST_DIR.exists():
        print("Error: test_files folder not found.")
        return

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup_path = BACKUP_DIR / f"backup_{timestamp}"

    backup_path.mkdir(parents=True, exist_ok=False)

    manifest = {
        "created_at": datetime.now().isoformat(),
        "files": {}
    }

    copied_count = 0

    for source_file in TEST_DIR.rglob("*"):

        if not source_file.is_file():
            continue

        relative_path = source_file.relative_to(TEST_DIR)
        destination = backup_path / relative_path

        destination.parent.mkdir(parents=True, exist_ok=True)

        shutil.copy2(source_file, destination)

        file_hash = calculate_hash(destination)

        manifest["files"][relative_path.as_posix()] = file_hash

        copied_count += 1

    manifest_path = backup_path / "manifest.json"

    with open(manifest_path, "w", encoding="utf-8") as file:
        json.dump(manifest, file, indent=4)

    print("\nBackup created successfully.")
    print(f"Backup location: {backup_path}")
    print(f"Files backed up: {copied_count}")


# ==============================
# READ MANIFEST
# Supports current and older formats
# ==============================

def read_manifest(backup_path):
    manifest_path = backup_path / "manifest.json"

    if not manifest_path.exists():
        raise FileNotFoundError("manifest.json not found.")

    with open(manifest_path, "r", encoding="utf-8") as file:
        manifest = json.load(file)

    if not isinstance(manifest, dict):
        raise ValueError("Invalid manifest format.")

    files_data = manifest.get("files", manifest)

    if isinstance(files_data, dict):
        return files_data

    if isinstance(files_data, list):
        converted = {}

        for item in files_data:
            if isinstance(item, dict):
                name = item.get("file") or item.get("path") or item.get("name")
                file_hash = item.get("hash") or item.get("sha256")

                if name and file_hash:
                    converted[name] = file_hash

        return converted

    raise ValueError("Unsupported manifest format.")


# ==============================
# VERIFY BACKUP
# ==============================

def verify_backup(backup_path):
    backup_path = Path(backup_path).resolve()
    backup_root = BACKUP_DIR.resolve()

    try:
        backup_path.relative_to(backup_root)
    except ValueError:
        print("Error: Invalid backup location.")
        return False

    if not backup_path.exists() or not backup_path.is_dir():
        print("Error: Backup folder not found.")
        return False

    try:
        files_data = read_manifest(backup_path)

        if not files_data:
            print("Verification failed: No files in manifest.")
            return False

        all_valid = True

        for relative_name, expected_hash in files_data.items():

            relative_path = Path(relative_name)

            if relative_path.is_absolute() or ".." in relative_path.parts:
                print(f"Invalid file path: {relative_name}")
                all_valid = False
                continue

            file_path = (backup_path / relative_path).resolve()

            try:
                file_path.relative_to(backup_path)
            except ValueError:
                print(f"Unsafe file path: {relative_name}")
                all_valid = False
                continue

            if not file_path.is_file():
                print(f"Missing file: {relative_name}")
                all_valid = False
                continue

            actual_hash = calculate_hash(file_path)

            if actual_hash == expected_hash:
                print(f"[OK] {relative_name}")
            else:
                print(f"[FAILED] Hash mismatch: {relative_name}")
                all_valid = False

        if all_valid:
            print("\nBackup verification successful.")
        else:
            print("\nBackup verification failed.")

        return all_valid

    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"Verification error: {error}")
        return False


# ==============================
# RESTORE BACKUP
# ==============================

def restore_backup(backup_path):
    backup_path = Path(backup_path).resolve()
    backup_root = BACKUP_DIR.resolve()
    test_root = TEST_DIR.resolve()

    try:
        backup_path.relative_to(backup_root)
    except ValueError:
        print("Error: Invalid backup location.")
        return

    if not backup_path.exists() or not backup_path.is_dir():
        print("Error: Backup folder not found.")
        return

    print("\nVerifying selected backup before restore...")

    if not verify_backup(backup_path):
        print("Restore cancelled because verification failed.")
        return

    try:
        files_data = read_manifest(backup_path)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"Cannot read manifest: {error}")
        return

    print("\nWARNING: Files with matching names in test_files may be overwritten.")
    confirmation = input(
        "Type RESTORE to confirm the operation: "
    ).strip()

    if confirmation != "RESTORE":
        print("Restore cancelled.")
        return

    test_root.mkdir(parents=True, exist_ok=True)

    restored_count = 0

    for relative_name in files_data:

        relative_path = Path(relative_name)

        if relative_path.is_absolute() or ".." in relative_path.parts:
            print(f"Skipped unsafe path: {relative_name}")
            continue

        source = (backup_path / relative_path).resolve()
        destination = (test_root / relative_path).resolve()

        try:
            source.relative_to(backup_path)
            destination.relative_to(test_root)
        except ValueError:
            print(f"Skipped unsafe path: {relative_name}")
            continue

        if not source.is_file():
            print(f"Skipped missing backup file: {relative_name}")
            continue

        destination.parent.mkdir(parents=True, exist_ok=True)

        shutil.copy2(source, destination)
        restored_count += 1

        print(f"[RESTORED] {relative_name}")

    print("\nRestore completed.")
    print(f"Files restored: {restored_count}")


# ==============================
# SELECT BACKUP
# ==============================

def select_backup():
    backups = get_backups()

    if not backups:
        print("No backups available.")
        return None

    print("\nAvailable backups:")

    for index, backup in enumerate(backups, start=1):
        print(f"{index}. {backup.name}")

    selection = input("\nSelect backup number: ").strip()

    try:
        number = int(selection)
    except ValueError:
        print("Invalid selection. Enter a number only.")
        return None

    if number < 1 or number > len(backups):
        print("Invalid selection.")
        return None

    return backups[number - 1]


# ==============================
# MAIN MENU
# ==============================

def main():

    while True:

        print("\n===== FR72 BACKUP & RECOVERY =====")
        print("1. Create new backup")
        print("2. Verify latest backup")
        print("3. Restore from backup")
        print("4. Exit")

        choice = input("\nSelect option (1/2/3/4): ").strip()

        if choice == "1":
            create_backup()

        elif choice == "2":
            backups = get_backups()

            if not backups:
                print("No backups available.")
            else:
                print(f"\nLatest backup: {backups[0].name}")
                verify_backup(backups[0])

        elif choice == "3":
            selected_backup = select_backup()

            if selected_backup is not None:
                restore_backup(selected_backup)

        elif choice == "4":
            print("Exiting FR72 Backup & Recovery.")
            break

        else:
            print("Invalid option. Select 1, 2, 3 or 4.")


# ==============================
# PROGRAM ENTRY POINT
# ==============================

if __name__ == "__main__":
    main()
