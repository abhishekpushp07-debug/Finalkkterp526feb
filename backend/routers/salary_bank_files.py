"""Salary Phase 2 (plan 12 Dec, B2): Bank salary file (Axis, SBI). Making, downloading and settling a file = the right that pays salary;
the file list = the Salary view right (account numbers as the last 4 digits only)."""
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field

import salary_bank_files as files
from deps import get_current_user
from financial_access import salary_access
from salary_bank_layouts import download

router = APIRouter(prefix="/api/salary-v2/bank-files", tags=["Salary bank files"], dependencies=[Depends(salary_access)])
MONTH, DAY, ID = r"^\d{4}-\d{2}$", r"^\d{4}-\d{2}-\d{2}$", Path(..., max_length=64)


class MakeFile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    month: str = Field(pattern=MONTH)
    bank: Literal["axis", "sbi"]
    bank_account_id: str = Field(max_length=64)
    value_date: str = Field(pattern=DAY)
    slip_ids: List[str] = Field(min_length=1, max_length=files.MAX_ROWS)


class BankPaid(BaseModel):
    model_config = ConfigDict(extra="forbid")
    payment_date: str = Field(pattern=DAY)
    bank_ref: str = Field(min_length=3, max_length=60)
    slip_ids: Optional[List[str]] = Field(None, min_length=1, max_length=files.MAX_ROWS)   # None = every row still waiting


class BankFailed(BaseModel):
    model_config = ConfigDict(extra="forbid")
    slip_ids: List[str] = Field(min_length=1, max_length=files.MAX_ROWS)
    reason: str = Field(min_length=3, max_length=200)


class Reason(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field(min_length=3, max_length=200)


@router.get("/slips")
async def bank_file_slips(month: str = Query(..., pattern=MONTH), bank: Literal["axis", "sbi"] = Query(...), user: dict = Depends(get_current_user)):
    return await files.candidates(user, month, bank)


@router.post("")
async def make_bank_file(body: MakeFile, user: dict = Depends(get_current_user)):
    made = await files.make_file(user, body.month, body.bank, body.bank_account_id, body.value_date, body.slip_ids)
    return {"message": f"Bank file {made['file_no']} bani: {made['count']} slips. Slips ab 'Bank file me — wait' hain.", "file": made}


@router.get("")
async def list_bank_files(month: Optional[str] = Query(None, pattern=MONTH), user: dict = Depends(get_current_user)):
    return {"files": await files.files(user, month)}


@router.get("/{file_id}/download")
async def download_bank_file(file_id: str = ID, part: Literal["xls", "sbi", "neft"] = Query(...), user: dict = Depends(get_current_user)):
    doc = await files.one(user, file_id)
    waiting = [r for r in doc["rows"] if r["status"] == files.WAITING]
    if doc["status"] != "open" or not waiting:
        raise HTTPException(409, f"File {doc['file_no']} me ab koi row 'wait' par nahi — bank me dobara upload mat kijiye")
    doc = {**doc, "rows": waiting, "total": files.money(sum(r["amount"] for r in waiting))}
    if part not in files.shown(doc)["parts"]:
        raise HTTPException(404, "Is file ka yeh hissa nahi hai")
    content, name, media = download(doc, part)
    return Response(content, media_type=media, headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"})


@router.post("/{file_id}/paid")
async def bank_file_paid(body: BankPaid, file_id: str = ID, user: dict = Depends(get_current_user)):
    done = await files.bank_paid(user, file_id, body.payment_date, body.bank_ref.strip(), body.slip_ids)
    return {"message": f"{done['file_no']}: payment darj. {done['waiting']} rows abhi wait par.", "file": done}


@router.post("/{file_id}/failed")
async def bank_file_failed(body: BankFailed, file_id: str = ID, user: dict = Depends(get_current_user)):
    done = await files.bank_failed(user, file_id, body.slip_ids, body.reason.strip())
    return {"message": f"{len(body.slip_ids)} rows fail: slips unpaid rahi, nayi file me ja sakti hain.", "file": done}


@router.post("/{file_id}/cancel")
async def cancel_bank_file(body: Reason, file_id: str = ID, user: dict = Depends(get_current_user)):
    done = await files.cancel_file(user, file_id, body.reason.strip())
    return {"message": f"{done['file_no']} cancel: wait wali slips khul gayi.", "file": done}


@router.on_event("startup")
async def bank_file_indexes():
    from deps import raw_db
    await raw_db.salary_bank_files.create_index([("company_id", 1), ("status", 1), ("rows.slip_id", 1)], name="bank_file_open_slips")
    await raw_db.salary_bank_files.create_index([("company_id", 1), ("created_at", -1)], name="bank_file_list")
