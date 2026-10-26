from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from deps import db, get_current_user

router = APIRouter(prefix="/api/business-commands", tags=["Save status"])


class CommandStatus(BaseModel):
    id: str
    state: str
    operation: str
    created_at: str
    finished_at: str | None = None


@router.get("/{command_id}", response_model=CommandStatus)
async def command_status(command_id: str, user: dict = Depends(get_current_user)):
    command = await db.business_commands.find_one(
        {"_id": command_id, "company_id": user["company_id"]},
        {"_id": 0, "creator_id": 1, "state": 1, "operation": 1,
         "created_at": 1, "finished_at": 1})
    if not command:
        raise HTTPException(404, "Save not found")
    if command["creator_id"] != user["id"] and not user.get("is_owner"):
        raise HTTPException(403, "Only the save creator or company owner can view its status")
    command.pop("creator_id", None)
    return CommandStatus(id=command_id, **command)