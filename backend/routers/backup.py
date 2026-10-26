"""Backup safety boundary. Tenant owners are not database operators.

Legacy on-pod archives are preserved, but are not evidence of encrypted,
off-server recoverability. Creation stays fail-closed until that path is
configured and verified; destructive recovery is never a company-user action.
"""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from deps import db, get_current_user, require_ceo

router = APIRouter(prefix="/api/admin/backups", tags=["Backup & Restore"])


class BackupHealth(BaseModel):
    status: Literal["blocked"] = "blocked"
    automated_daily_backup: bool = False
    off_server_verified: bool = False
    recovery_verified: bool = False
    can_run_backup: bool = False
    can_restore: bool = False
    message: str = (
        "Encrypted off-server daily backup setup and recovery verification are pending."
    )


class BackupHistoryEntry(BaseModel):
    backup_name: str
    status: str
    started_at: str | None = None
    size_mb: float = 0


class BackupHistory(BaseModel):
    logs: list[BackupHistoryEntry]
    legacy_only: bool = True


def require_health_access(user: dict) -> None:
    if not any(user.get(role) for role in ("is_owner", "is_admin", "is_ceo")):
        raise HTTPException(403, "Only company administrators can view backup health")


@router.get("", response_model=BackupHealth)
async def backup_health(user: dict = Depends(get_current_user)):
    # An allowlisted response: no global names, counts, dates, paths or logs.
    require_health_access(user)
    return BackupHealth()


@router.get("/history", response_model=BackupHistory)
async def backup_history(user: dict = Depends(require_ceo)):
    rows = await db.backup_logs.find({}, {
        "_id": 0, "backup_name": 1, "status": 1, "started_at": 1, "size_mb": 1,
    }).sort("started_at", -1).limit(50).to_list(50)
    # Old SUCCESS means two local copies, not durable protection. Do not repeat it.
    return BackupHistory(logs=[BackupHistoryEntry(
        backup_name=row.get("backup_name", "Legacy archive"),
        status="LEGACY_UNVERIFIED", started_at=row.get("started_at"),
        size_mb=row.get("size_mb") or 0,
    ) for row in rows])


@router.post("/run")
async def run_backup_now(user: dict = Depends(require_ceo)):
    raise HTTPException(
        503, "Encrypted off-server backups are not configured and verified. "
        "Existing archives are preserved."
    )


@router.post("/cleanup")
async def run_cleanup(user: dict = Depends(require_ceo)):
    raise HTTPException(
        409, "Backup cleanup is disabled until verified recovery points "
        "and retention are available."
    )


@router.post("/restore")
@router.post("/restore-yesterday")
@router.post("/wipe")
async def disabled_recovery(user: dict = Depends(require_ceo)):
    # No path lookup, extraction, subprocess, DB read/write or cleanup may run.
    raise HTTPException(
        409, "Destructive recovery is disabled. An explicitly approved "
        "operator recovery procedure is required."
    )