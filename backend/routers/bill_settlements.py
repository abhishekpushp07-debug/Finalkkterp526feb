from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field

from deps import db, require_permission
from bill_settlement_core import get_invoice, positions
from bill_settlement_events import SettlementEvent, RemittanceEvent, cancel_remittance, record_release, record_remittance, update_remittance
from ledger_periods import validate_period

router = APIRouter(prefix="/bills", tags=["Retained bill settlement"])


@router.get("/{bill_id}/position")
async def bill_position(bill_id: str, as_of: str | None = None,
                        limit: int = Query(25, ge=1, le=100),
                        user: dict = Depends(require_permission("bill_view"))):
    validate_period(None, as_of)
    bill = await get_invoice(user, bill_id)
    scope = {"company_id": user["company_id"], "bill_id": bill_id}
    releases = await db.bill_retention_events.find({**scope,
        **({"effective_date": {"$lte": as_of}} if as_of else {})}, {"_id": 0}).sort([("effective_date", -1), ("id", -1)]).limit(limit + 1).to_list(limit + 1)
    remittances = await db.bill_withholding_remittances.find({**scope,
        **({"remittance_date": {"$lte": as_of}} if as_of else {})}, {"_id": 0}).sort([("remittance_date", -1), ("id", -1)]).limit(limit + 1).to_list(limit + 1)
    return {"bill_id": bill_id, "bill_no": bill["bill_no"], "checked_status": bill.get("checked_status", "unchecked"),
        "as_of": as_of, "position": (await positions(user["company_id"], [bill], as_of))[bill_id],
        "retention_events": releases[:limit], "remittances": remittances[:limit],
        "more_retention_events": len(releases) > limit, "more_remittances": len(remittances) > limit,
        "basis": "All posted effective dates unless as_of supplied; release is not cash, remittance is not supplier payment or extra cost"}


@router.post("/{bill_id}/retention")
async def release_retention(bill_id: str, request: SettlementEvent,
                            user: dict = Depends(require_permission("bill_edit"))):
    return await record_release(user, bill_id, request)


@router.post("/{bill_id}/retention/{event_id}/reverse")
async def reverse_retention(bill_id: str, event_id: str, request: SettlementEvent,
                            user: dict = Depends(require_permission("bill_edit"))):
    return await record_release(user, bill_id, request, event_id)


@router.post("/{bill_id}/withholding-remittances")
async def remit_withholding(bill_id: str, request: RemittanceEvent,
                            user: dict = Depends(require_permission("payment_create"))):
    return await record_remittance(user, bill_id, request)


@router.put("/{bill_id}/withholding-remittances/{remittance_id}")
async def edit_withholding_remittance(bill_id: str, remittance_id: str, request: RemittanceEvent,
                                      user: dict = Depends(require_permission("payment_edit"))):
    return await update_remittance(user, bill_id, remittance_id, request)


class CancelReason(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field(min_length=5, max_length=500)


@router.post("/{bill_id}/withholding-remittances/{remittance_id}/cancel")
async def cancel_withholding_remittance(bill_id: str, remittance_id: str, request: CancelReason,
                                        user: dict = Depends(require_permission("payment_edit"))):
    return await cancel_remittance(user, bill_id, remittance_id, request.reason.strip())
