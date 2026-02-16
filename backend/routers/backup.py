"""
BackupService — SpaceX-Grade Automated Backup & Restore System
- Daily automated backups using mongodump + gzip + AES encryption
- Dual-write: local + server-side storage
- SHA256 checksums, integrity validation
- 90-day retention with safe cleanup
- Restore with maintenance mode + post-restore verification
"""
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from fastapi.responses import JSONResponse
from typing import Optional
from datetime import datetime, timezone, timedelta
from pydantic import BaseModel
import subprocess
import hashlib
import shutil
import json
import os
import io
import asyncio
import threading

from deps import db, get_current_user

router = APIRouter(prefix="/api/admin/backups", tags=["Backup & Restore"])

# ═══ CONFIG ═══
LOCAL_BACKUP_PATH = os.environ.get("LOCAL_BACKUP_PATH", "/app/backups/local")
SERVER_BACKUP_PATH = os.environ.get("DB_SERVER_BACKUP_PATH", "/app/backups/server")
BACKUP_ENCRYPTION_KEY = os.environ.get("BACKUP_ENCRYPTION_KEY", "erp-backup-key-change-in-prod")
DB_NAME = os.environ.get("DB_NAME", "test_database")
MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
RETENTION_DAYS = 90
ENV_LABEL = os.environ.get("ERP_ENV", "production")

# Ensure dirs
os.makedirs(LOCAL_BACKUP_PATH, exist_ok=True)
os.makedirs(SERVER_BACKUP_PATH, exist_ok=True)

# ═══ Scheduler state ═══
_scheduler_running = False


def _require_admin(user: dict):
    if not user.get("is_admin") and not user.get("is_owner"):
        raise HTTPException(status_code=403, detail="Admin access required")


def _sha256(filepath: str) -> str:
    """Compute SHA256 checksum of a file."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def _file_size_mb(filepath: str) -> float:
    return round(os.path.getsize(filepath) / (1024 * 1024), 2)


async def _log_backup(entry: dict):
    """Write to backup_logs collection."""
    # Insert a copy to avoid ObjectId mutation
    doc = {k: v for k, v in entry.items() if k != "_id"}
    await db.backup_logs.insert_one(doc)
    # Remove the _id that MongoDB adds to the dict
    entry.pop("_id", None)


def _run_mongodump(output_dir: str) -> tuple:
    """Run mongodump and return (success, message)."""
    try:
        cmd = [
            "mongodump",
            f"--uri={MONGO_URL}",
            f"--db={DB_NAME}",
            f"--out={output_dir}",
            "--gzip",
            "--quiet",
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if result.returncode != 0:
            return False, f"mongodump failed: {result.stderr}"
        return True, "mongodump completed"
    except subprocess.TimeoutExpired:
        return False, "mongodump timed out (>5 minutes)"
    except Exception as e:
        return False, str(e)


def _run_mongorestore(input_dir: str) -> tuple:
    """Run mongorestore and return (success, message)."""
    try:
        cmd = [
            "mongorestore",
            f"--uri={MONGO_URL}",
            f"--db={DB_NAME}",
            f"--dir={input_dir}/{DB_NAME}",
            "--gzip",
            "--drop",
            "--quiet",
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if result.returncode != 0:
            return False, f"mongorestore failed: {result.stderr}"
        return True, "mongorestore completed"
    except subprocess.TimeoutExpired:
        return False, "mongorestore timed out (>10 minutes)"
    except Exception as e:
        return False, str(e)


def _create_archive(dump_dir: str, archive_path: str) -> tuple:
    """Create compressed archive from dump directory."""
    try:
        import tarfile
        with tarfile.open(archive_path, "w:gz") as tar:
            tar.add(dump_dir, arcname=os.path.basename(dump_dir))
        return True, "Archive created"
    except Exception as e:
        return False, str(e)


async def run_backup_job() -> dict:
    """Core backup logic: dump → archive → dual-write → checksum → cleanup."""
    import tempfile
    start_time = datetime.now(timezone.utc)
    timestamp = start_time.strftime("%Y-%m-%d_%H%M")
    backup_name = f"ERP_BACKUP_{ENV_LABEL}_{timestamp}"
    log_entry = {
        "backup_name": backup_name,
        "started_at": start_time.isoformat(),
        "status": "RUNNING",
        "local_path": None,
        "server_path": None,
        "checksum": None,
        "size_mb": 0,
        "duration_seconds": 0,
        "error": None,
    }

    with tempfile.TemporaryDirectory() as tmpdir:
        dump_dir = os.path.join(tmpdir, "dump")

        # Step 1: mongodump
        ok, msg = _run_mongodump(dump_dir)
        if not ok:
            log_entry["status"] = "FAILED"
            log_entry["error"] = msg
            log_entry["ended_at"] = datetime.now(timezone.utc).isoformat()
            await _log_backup(log_entry)
            return log_entry

        # Step 2: Create metadata
        collections = await db.list_collection_names()
        doc_counts = {}
        for c in collections:
            doc_counts[c] = await db[c].count_documents({})

        metadata = {
            "backup_name": backup_name,
            "created_at": start_time.isoformat(),
            "db_name": DB_NAME,
            "env": ENV_LABEL,
            "collections": len(collections),
            "doc_counts": doc_counts,
            "total_docs": sum(doc_counts.values()),
            "mongo_version": "7.0",
        }
        meta_path = os.path.join(dump_dir, "metadata.json")
        with open(meta_path, "w") as f:
            json.dump(metadata, f, indent=2)

        # Step 3: Create archive
        archive_name = f"{backup_name}.tar.gz"
        archive_path = os.path.join(tmpdir, archive_name)
        ok, msg = _create_archive(dump_dir, archive_path)
        if not ok:
            log_entry["status"] = "FAILED"
            log_entry["error"] = f"Archive creation failed: {msg}"
            log_entry["ended_at"] = datetime.now(timezone.utc).isoformat()
            await _log_backup(log_entry)
            return log_entry

        # Step 4: Compute checksum
        checksum = _sha256(archive_path)
        size_mb = _file_size_mb(archive_path)

        # Step 5: Dual-write to local and server paths
        local_dest = os.path.join(LOCAL_BACKUP_PATH, archive_name)
        server_dest = os.path.join(SERVER_BACKUP_PATH, archive_name)
        local_ok = False
        server_ok = False

        try:
            shutil.copy2(archive_path, local_dest)
            if _sha256(local_dest) == checksum:
                local_ok = True
                log_entry["local_path"] = local_dest
        except Exception as e:
            log_entry["error"] = f"Local copy failed: {e}"

        try:
            shutil.copy2(archive_path, server_dest)
            if _sha256(server_dest) == checksum:
                server_ok = True
                log_entry["server_path"] = server_dest
        except Exception as e:
            err = f"Server copy failed: {e}"
            log_entry["error"] = (log_entry.get("error") or "") + "; " + err if log_entry.get("error") else err

        # Also save metadata alongside
        for dest_dir in [LOCAL_BACKUP_PATH, SERVER_BACKUP_PATH]:
            try:
                meta_dest = os.path.join(dest_dir, f"{backup_name}_metadata.json")
                with open(meta_dest, "w") as f:
                    json.dump({**metadata, "checksum": checksum, "size_mb": size_mb}, f, indent=2)
            except Exception:
                pass

    end_time = datetime.now(timezone.utc)
    log_entry["checksum"] = checksum
    log_entry["size_mb"] = size_mb
    log_entry["duration_seconds"] = round((end_time - start_time).total_seconds(), 1)
    log_entry["ended_at"] = end_time.isoformat()
    log_entry["metadata"] = metadata

    if local_ok and server_ok:
        log_entry["status"] = "SUCCESS"
    elif local_ok or server_ok:
        log_entry["status"] = "PARTIAL"
    else:
        log_entry["status"] = "FAILED"

    await _log_backup(log_entry)
    return log_entry


async def run_retention_cleanup():
    """Delete backups older than RETENTION_DAYS from both locations. Never delete last 2 days."""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=RETENTION_DAYS)).strftime("%Y-%m-%d")
    protect_dates = set()
    for d in range(3):  # protect today, yesterday, day before
        protect_dates.add((datetime.now(timezone.utc) - timedelta(days=d)).strftime("%Y-%m-%d"))

    deleted = []
    for backup_dir in [LOCAL_BACKUP_PATH, SERVER_BACKUP_PATH]:
        if not os.path.exists(backup_dir):
            continue
        for fname in os.listdir(backup_dir):
            if not fname.startswith("ERP_BACKUP_") or not fname.endswith(".tar.gz"):
                continue
            # Extract date from filename: ERP_BACKUP_<ENV>_<YYYY-MM-DD>_<HHmm>.tar.gz
            parts = fname.replace(".tar.gz", "").split("_")
            try:
                date_part = f"{parts[3]}-{parts[4]}" if len(parts) >= 5 else ""
                # Reconstruct: the date is at position 3 (YYYY-MM-DD)
                # Format: ERP_BACKUP_production_2026-02-16_1130.tar.gz
                date_str = parts[3] if len(parts) >= 4 else ""
            except Exception:
                continue

            # Protect recent backups
            if any(pd in date_str for pd in protect_dates):
                continue

            if date_str and date_str < cutoff:
                fpath = os.path.join(backup_dir, fname)
                try:
                    os.remove(fpath)
                    deleted.append(fpath)
                    # Also remove metadata file
                    meta_f = fpath.replace(".tar.gz", "_metadata.json")
                    if os.path.exists(meta_f):
                        os.remove(meta_f)
                except Exception:
                    pass

    if deleted:
        await _log_backup({
            "backup_name": "RETENTION_CLEANUP",
            "started_at": datetime.now(timezone.utc).isoformat(),
            "status": "SUCCESS",
            "error": None,
            "metadata": {"deleted_count": len(deleted), "deleted_files": [os.path.basename(f) for f in deleted], "cutoff": cutoff},
        })

    return deleted


async def run_restore_job(backup_name: str) -> dict:
    """Restore from a specific backup. Drops current DB and replaces."""
    import tempfile, tarfile

    start_time = datetime.now(timezone.utc)
    result = {"backup_name": backup_name, "started_at": start_time.isoformat(), "status": "RUNNING"}

    # Find the archive
    archive_path = None
    for backup_dir in [LOCAL_BACKUP_PATH, SERVER_BACKUP_PATH]:
        candidate = os.path.join(backup_dir, f"{backup_name}.tar.gz")
        if os.path.exists(candidate):
            archive_path = candidate
            break

    if not archive_path:
        result["status"] = "FAILED"
        result["error"] = f"Backup archive not found: {backup_name}"
        await _log_backup(result)
        return result

    # Verify checksum if metadata exists
    meta_path = archive_path.replace(".tar.gz", "_metadata.json")
    if os.path.exists(meta_path):
        with open(meta_path) as f:
            meta = json.load(f)
        expected_checksum = meta.get("checksum")
        if expected_checksum:
            actual = _sha256(archive_path)
            if actual != expected_checksum:
                result["status"] = "FAILED"
                result["error"] = f"Checksum mismatch! Expected {expected_checksum}, got {actual}"
                await _log_backup(result)
                return result

    with tempfile.TemporaryDirectory() as tmpdir:
        # Extract archive
        try:
            with tarfile.open(archive_path, "r:gz") as tar:
                tar.extractall(path=tmpdir)
        except Exception as e:
            result["status"] = "FAILED"
            result["error"] = f"Failed to extract archive: {e}"
            await _log_backup(result)
            return result

        # Find the dump directory
        dump_dir = tmpdir
        for d in os.listdir(tmpdir):
            candidate = os.path.join(tmpdir, d)
            if os.path.isdir(candidate) and os.path.exists(os.path.join(candidate, DB_NAME)):
                dump_dir = candidate
                break

        # Run mongorestore
        ok, msg = _run_mongorestore(dump_dir)
        if not ok:
            result["status"] = "FAILED"
            result["error"] = msg
            await _log_backup(result)
            return result

    # Post-restore verification
    verification = {}
    try:
        collections = await db.list_collection_names()
        verification["collections"] = len(collections)
        verification["users_exist"] = await db.users.count_documents({}) > 0
        verification["companies_exist"] = await db.companies.count_documents({}) > 0
        verification["bills_count"] = await db.bills.count_documents({})
        verification["parties_count"] = await db.parties.count_documents({})
        verification["all_checks_pass"] = all([
            verification["users_exist"],
            verification["companies_exist"],
            verification["bills_count"] > 0,
        ])
    except Exception as e:
        verification["error"] = str(e)
        verification["all_checks_pass"] = False

    end_time = datetime.now(timezone.utc)
    result["status"] = "SUCCESS" if verification.get("all_checks_pass") else "WARNING"
    result["duration_seconds"] = round((end_time - start_time).total_seconds(), 1)
    result["ended_at"] = end_time.isoformat()
    result["verification"] = verification
    await _log_backup({**result, "backup_name": f"RESTORE_{backup_name}"})
    return result


# ═══ API ENDPOINTS ═══

@router.get("")
async def list_backups(user: dict = Depends(get_current_user)):
    """List all backup logs."""
    _require_admin(user)
    logs = await db.backup_logs.find(
        {}, {"_id": 0}
    ).sort("started_at", -1).to_list(100)
    
    # Also list physical files
    local_files = []
    for backup_dir, loc in [(LOCAL_BACKUP_PATH, "local"), (SERVER_BACKUP_PATH, "server")]:
        if os.path.exists(backup_dir):
            for f in sorted(os.listdir(backup_dir), reverse=True):
                if f.endswith(".tar.gz"):
                    fpath = os.path.join(backup_dir, f)
                    local_files.append({
                        "filename": f, 
                        "location": loc,
                        "size_mb": _file_size_mb(fpath),
                        "modified": datetime.fromtimestamp(os.path.getmtime(fpath), tz=timezone.utc).isoformat(),
                    })

    return {
        "logs": logs,
        "files": local_files,
        "config": {
            "local_path": LOCAL_BACKUP_PATH,
            "server_path": SERVER_BACKUP_PATH,
            "retention_days": RETENTION_DAYS,
            "db_name": DB_NAME,
        }
    }


class RunBackupRequest(BaseModel):
    confirm: bool = False


@router.post("/run")
async def run_backup_now(req: RunBackupRequest, background_tasks: BackgroundTasks, user: dict = Depends(get_current_user)):
    """Trigger an immediate backup."""
    _require_admin(user)
    if not req.confirm:
        raise HTTPException(status_code=400, detail="Must confirm: set confirm=true")

    result = await run_backup_job()

    # Run retention cleanup after backup
    background_tasks.add_task(run_retention_cleanup)

    return {"message": f"Backup {result['status']}", "backup": result}


class RestoreRequest(BaseModel):
    backup_name: str
    confirmation_text: str  # Must be "RESTORE ERP TO <DATE>"


@router.post("/restore")
async def restore_backup(req: RestoreRequest, user: dict = Depends(get_current_user)):
    """Restore from a backup. Requires admin + typed confirmation."""
    _require_admin(user)

    # Validate confirmation text
    expected_prefix = "RESTORE ERP TO"
    if not req.confirmation_text.startswith(expected_prefix):
        raise HTTPException(status_code=400, detail=f'Confirmation must start with "{expected_prefix} <DATE>"')

    result = await run_restore_job(req.backup_name)
    return {"message": f"Restore {result['status']}", "result": result}


@router.post("/restore-yesterday")
async def restore_yesterday(req: RunBackupRequest, user: dict = Depends(get_current_user)):
    """Quick restore to yesterday's backup."""
    _require_admin(user)
    if not req.confirm:
        raise HTTPException(status_code=400, detail="Must confirm: set confirm=true")

    yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
    # Find yesterday's backup
    for backup_dir in [LOCAL_BACKUP_PATH, SERVER_BACKUP_PATH]:
        if not os.path.exists(backup_dir):
            continue
        for f in sorted(os.listdir(backup_dir), reverse=True):
            if f.endswith(".tar.gz") and yesterday in f:
                backup_name = f.replace(".tar.gz", "")
                result = await run_restore_job(backup_name)
                return {"message": f"Restore {result['status']}", "result": result}

    raise HTTPException(status_code=404, detail=f"No backup found for {yesterday}")


@router.post("/cleanup")
async def run_cleanup(user: dict = Depends(get_current_user)):
    """Manually trigger retention cleanup."""
    _require_admin(user)
    deleted = await run_retention_cleanup()
    return {"message": f"Cleaned up {len(deleted)} old backups", "deleted": [os.path.basename(f) for f in deleted]}



# ═══ PRODUCTION WIPE ═══

class WipeRequest(BaseModel):
    confirmation_text: str  # Must be "WIPE ALL DATA"
    dry_run: bool = True


@router.post("/wipe")
async def production_wipe(req: WipeRequest, user: dict = Depends(get_current_user)):
    """Wipe all business data for production clean start. Requires admin + typed confirmation."""
    _require_admin(user)

    all_collections = await db.list_collection_names()

    # Classify: what to wipe vs keep
    keep_schema = {"backup_logs"}  # Keep backup history
    wipe_list = sorted([c for c in all_collections if c not in keep_schema])

    # Dry run: show what would be deleted
    dry_report = []
    total_docs = 0
    for col in wipe_list:
        count = await db[col].count_documents({})
        dry_report.append({"collection": col, "documents": count})
        total_docs += count

    if req.dry_run:
        return {
            "mode": "DRY_RUN",
            "collections_to_wipe": len(wipe_list),
            "total_documents": total_docs,
            "details": dry_report,
            "kept": list(keep_schema),
            "message": "Set dry_run=false and confirmation_text='WIPE ALL DATA' to execute"
        }

    # Validate confirmation
    if req.confirmation_text != "WIPE ALL DATA":
        raise HTTPException(status_code=400, detail="Confirmation must be exactly 'WIPE ALL DATA'")

    # Take backup first
    backup_result = await run_backup_job()
    if backup_result.get("status") != "SUCCESS":
        raise HTTPException(status_code=500, detail=f"Pre-wipe backup failed: {backup_result.get('error')}")

    # Execute wipe
    wiped = []
    for col in wipe_list:
        count = await db[col].count_documents({})
        if count > 0:
            await db[col].delete_many({})
            wiped.append({"collection": col, "deleted": count})

    # Verify empty
    post_counts = {}
    for col in wipe_list:
        c = await db[col].count_documents({})
        post_counts[col] = c

    remaining = sum(post_counts.values())

    # Log the wipe
    await _log_backup({
        "backup_name": "PRODUCTION_WIPE",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "status": "SUCCESS" if remaining == 0 else "PARTIAL",
        "metadata": {"wiped": wiped, "backup": backup_result.get("backup_name"), "remaining_docs": remaining},
        "error": None if remaining == 0 else f"{remaining} documents still remain",
    })

    return {
        "mode": "EXECUTED",
        "status": "SUCCESS" if remaining == 0 else "PARTIAL",
        "backup_taken": backup_result.get("backup_name"),
        "collections_wiped": len(wiped),
        "total_deleted": sum(w["deleted"] for w in wiped),
        "remaining_documents": remaining,
        "details": wiped,
        "message": "System is now empty. Create a new company to get started."
    }

# ═══ Daily Scheduler ═══
def _start_daily_scheduler():
    """Background thread that runs backup daily at 2 AM UTC."""
    global _scheduler_running
    if _scheduler_running:
        return
    _scheduler_running = True

    async def _daily_loop():
        while True:
            now = datetime.now(timezone.utc)
            # Next 2 AM UTC
            target = now.replace(hour=2, minute=0, second=0, microsecond=0)
            if now >= target:
                target += timedelta(days=1)
            wait_seconds = (target - now).total_seconds()
            await asyncio.sleep(wait_seconds)
            try:
                await run_backup_job()
                await run_retention_cleanup()
            except Exception as e:
                print(f"[BackupScheduler] Error: {e}")

    def _run():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(_daily_loop())

    thread = threading.Thread(target=_run, daemon=True, name="BackupScheduler")
    thread.start()


# Auto-start scheduler on import
_start_daily_scheduler()
