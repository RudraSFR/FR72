import json
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.database import (
    DEFAULT_BACKUP_DIR,
    DEFAULT_WATCH_DIR,
    get_all_settings,
    get_backup_by_id,
    get_backups,
    log_event,
    save_backup,
    update_backup_status,
)
from src.monitor import compute_sha256

TEST_DIR = Path(DEFAULT_WATCH_DIR)
BACKUP_DIR = Path(DEFAULT_BACKUP_DIR)


def calculate_hash(file_path: Any) -> str:
    return compute_sha256(str(file_path))


def _collect_files(target_path: str, specific_files: Optional[List[str]] = None) -> List[str]:
    if specific_files:
        resolved: List[str] = []
        for f in specific_files:
            p = os.path.abspath(str(f))
            if os.path.isfile(p):
                resolved.append(p)
        if resolved:
            return list(dict.fromkeys(resolved))

    root = os.path.abspath(str(target_path))
    if not os.path.exists(root):
        return []
    if os.path.isfile(root):
        return [root]

    files: List[str] = []
    for current_root, _, filenames in os.walk(root):
        for name in filenames:
            files.append(os.path.join(current_root, name))
    return files


def create_backup(
    source_dir: Optional[str] = None,
    backup_root: Optional[str] = None,
    specific_files: Optional[List[str]] = None,
    reason: str = "manual",
) -> Path:
    settings = get_all_settings()
    src_root = os.path.abspath(str(source_dir or settings.get("watched_folder") or TEST_DIR))
    bkp_root = os.path.abspath(str(backup_root or settings.get("backup_folder") or BACKUP_DIR))

    batch_stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    batch_dir = os.path.join(bkp_root, f"backup_{batch_stamp}")
    os.makedirs(batch_dir, exist_ok=True)

    candidates = _collect_files(src_root, specific_files=specific_files)
    manifest_files: Dict[str, str] = {}

    for src_file in candidates:
        try:
            if os.path.commonpath([src_root, src_file]) == src_root:
                rel_path = os.path.relpath(src_file, src_root)
            else:
                rel_path = os.path.basename(src_file)
        except ValueError:
            rel_path = os.path.basename(src_file)

        dest_file = os.path.join(batch_dir, rel_path)
        os.makedirs(os.path.dirname(dest_file), exist_ok=True)
        shutil.copy2(src_file, dest_file)
        digest = compute_sha256(dest_file)
        rel_key = rel_path.replace("\\", "/")
        manifest_files[rel_key] = digest
        save_backup(
            file_path=src_file,
            backup_path=dest_file,
            sha256=digest,
            status="Backed Up",
        )

    try:
        with open(os.path.join(batch_dir, "manifest.json"), "w", encoding="utf-8") as mf:
            json.dump({"source_dir": src_root, "files": manifest_files}, mf)
    except OSError:
        pass

    log_event(
        file_path=src_root,
        action="backup",
        severity="INFO",
        details=f"Backup ({reason}) created {len(candidates)} file(s) at {batch_dir}",
    )
    return Path(batch_dir)


def verify_backup_integrity(backup_id: Optional[int] = None) -> List[Dict[str, Any]]:
    records = [get_backup_by_id(backup_id)] if backup_id is not None else get_backups()
    results: List[Dict[str, Any]] = []

    for rec in records:
        if not rec:
            continue
        bkp_file = rec["backup_path"]
        expected_hash = (rec["sha256"] or "").lower()
        if not os.path.isfile(bkp_file):
            verified = False
            actual_hash = ""
            status_text = "Mismatch"
        else:
            actual_hash = compute_sha256(bkp_file).lower()
            verified = bool(expected_hash and actual_hash == expected_hash)
            status_text = "Verified" if verified else "Mismatch"

        update_backup_status(rec["id"], status_text)
        results.append(
            {
                "id": rec["id"],
                "file_path": rec["file_path"],
                "backup_path": bkp_file,
                "expected_sha256": expected_hash,
                "actual_sha256": actual_hash,
                "verified": verified,
                "status": status_text,
                "badge": "✅ Verified" if verified else "❌ Mismatch",
            }
        )
    return results


def restore_backup(backup_id: int) -> Dict[str, Any]:
    rec = get_backup_by_id(backup_id)
    if not rec:
        return {"ok": False, "id": backup_id, "message": "Backup record not found", "badge": "❌ Mismatch"}

    bkp_file = rec["backup_path"]
    orig_file = rec["file_path"]
    expected_hash = (rec["sha256"] or "").lower()

    if not os.path.isfile(bkp_file):
        update_backup_status(backup_id, "Mismatch")
        log_event(
            file_path=orig_file,
            action="restore",
            severity="WARNING",
            details=f"Restore failed: missing backup file {bkp_file}",
        )
        return {"ok": False, "id": backup_id, "file_path": orig_file, "badge": "❌ Mismatch"}

    os.makedirs(os.path.dirname(os.path.abspath(orig_file)), exist_ok=True)
    shutil.copy2(bkp_file, orig_file)
    restored_hash = compute_sha256(orig_file).lower()
    verified = bool(expected_hash and restored_hash == expected_hash)
    status_label = "Restored (Verified)" if verified else "Restored (Mismatch)"
    update_backup_status(backup_id, status_label)

    log_event(
        file_path=orig_file,
        action="restore",
        severity="INFO",
        details=f"Restored from {bkp_file} | SHA-256 {'Verified' if verified else 'Mismatch'}",
    )
    return {
        "ok": verified,
        "id": backup_id,
        "file_path": orig_file,
        "backup_path": bkp_file,
        "sha256": restored_hash,
        "verified": verified,
        "status": status_label,
        "badge": "✅" if verified else "❌",
    }


def restore_latest_batch() -> Dict[str, Any]:
    backups = get_backups()
    if not backups:
        return {"ok": False, "restored_count": 0, "results": [], "message": "No backups available"}

    latest = backups[0]
    latest_dir = os.path.dirname(os.path.abspath(latest["backup_path"]))
    latest_rows = [b for b in backups if os.path.dirname(os.path.abspath(b["backup_path"])) == latest_dir]

    seen = set()
    unique_rows = []
    for row in latest_rows:
        if row["file_path"] not in seen:
            seen.add(row["file_path"])
            unique_rows.append(row)

    results = [restore_backup(row["id"]) for row in unique_rows]
    success_count = sum(1 for r in results if r.get("verified"))
    return {
        "ok": success_count == len(results) and len(results) > 0,
        "restored_count": len(results),
        "verified_count": success_count,
        "results": results,
    }


def restore_latest_backup(target_dir: Optional[str] = None, backup_root: Optional[str] = None) -> Path:
    root = Path(os.path.abspath(str(backup_root or BACKUP_DIR)))
    dest_root = Path(os.path.abspath(str(target_dir or TEST_DIR)))

    if root.exists():
        subdirs = [p for p in root.iterdir() if p.is_dir()]
        if subdirs:
            latest_snap = max(subdirs, key=lambda p: p.stat().st_mtime)
            dest_root.mkdir(parents=True, exist_ok=True)
            for f in latest_snap.rglob("*"):
                if f.is_file() and f.name != "manifest.json":
                    rel = f.relative_to(latest_snap)
                    out = dest_root / rel
                    out.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(f, out)

    return dest_root


def get_backup_status(expected_hashes: Optional[Dict[str, str]] = None, backup_root: Optional[str] = None) -> Dict[str, Any]:
    root = Path(os.path.abspath(str(backup_root or BACKUP_DIR)))
    if not root.exists():
        return {
            "available": False,
            "verified": False,
            "file_count": 0,
            "status": "No Backup Available",
            "reason": "No backup directory found",
        }

    subdirs = [p for p in root.iterdir() if p.is_dir()]
    if not subdirs:
        return {
            "available": False,
            "verified": False,
            "file_count": 0,
            "status": "No Backup Available",
            "reason": "No backup snapshots found",
        }

    latest_snap = max(subdirs, key=lambda p: p.stat().st_mtime)
    manifest_path = latest_snap / "manifest.json"
    manifest_files: Dict[str, str] = {}
    if manifest_path.exists():
        try:
            manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
            raw_files = manifest_data.get("files") or {}
            manifest_files = {str(k): str(v).lower() for k, v in raw_files.items()}
        except Exception:
            return {
                "available": True,
                "verified": False,
                "file_count": 0,
                "status": "Hash Mismatch",
                "reason": "SHA-256 mismatch: invalid manifest.json",
            }

    if manifest_files:
        for rel_key, expected_h in manifest_files.items():
            target_f = latest_snap / Path(rel_key)
            if not target_f.exists():
                return {
                    "available": True,
                    "verified": False,
                    "file_count": len(manifest_files),
                    "status": "Hash Mismatch",
                    "reason": f"SHA-256 mismatch: missing {rel_key}",
                }
            actual_h = compute_sha256(str(target_f)).lower()
            if actual_h != expected_h:
                return {
                    "available": True,
                    "verified": False,
                    "file_count": len(manifest_files),
                    "status": "Hash Mismatch",
                    "reason": f"SHA-256 mismatch in {rel_key}",
                }

        return {
            "available": True,
            "verified": True,
            "file_count": len(manifest_files),
            "status": "Verified Backup Available",
            "reason": "SHA-256 verified",
            "details": str(latest_snap),
        }

    files = [f for f in latest_snap.rglob("*") if f.is_file() and f.name != "manifest.json"]
    if not files:
        return {
            "available": False,
            "verified": False,
            "file_count": 0,
            "status": "No Backup Available",
            "reason": "Snapshot empty",
        }

    return {
        "available": True,
        "verified": True,
        "file_count": len(files),
        "status": "Verified Backup Available",
        "reason": "Backup files present",
        "details": str(latest_snap),
    }


def get_backup_storage_stats(backup_root: Optional[str] = None) -> Dict[str, Any]:
    settings = get_all_settings()
    root = os.path.abspath(str(backup_root or settings.get("backup_folder") or BACKUP_DIR))
    total_bytes = 0
    if os.path.exists(root):
        for current_root, _, filenames in os.walk(root):
            for name in filenames:
                fp = os.path.join(current_root, name)
                try:
                    total_bytes += os.path.getsize(fp)
                except OSError:
                    pass

    if total_bytes < 1024:
        human_size = f"{total_bytes} B"
    elif total_bytes < 1024 * 1024:
        human_size = f"{total_bytes / 1024:.2f} KB"
    else:
        human_size = f"{total_bytes / (1024 * 1024):.2f} MB"

    records = get_backups()
    latest_time = records[0]["timestamp"] if records else "Never"
    return {
        "backup_root": root,
        "total_bytes": total_bytes,
        "human_size": human_size,
        "total_backups": len(records),
        "last_backup": latest_time,
    }
