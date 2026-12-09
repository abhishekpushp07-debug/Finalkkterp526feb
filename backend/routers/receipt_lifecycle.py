from datetime import date, datetime
from zoneinfo import ZoneInfo
from typing import Optional
from fastapi import APIRouter, Depends
from deps import require_permission
from receipt_models import ReceiptAction, DeductionSettlement, RaBillGst, ReceiptPositionResult, ReceiptResult
from receipt_service import receipt_record, events_for, calculate_receipt, settle_receipt, reverse_event, reverse_receipt, set_ra_bill_gst

router = APIRouter(prefix="/api/govt-receipts", tags=["Receipt lifecycle"])


@router.get("/{receipt_id}/position", response_model=ReceiptPositionResult)
async def position(receipt_id: str, as_of: Optional[date] = None, user=Depends(require_permission("receipt_view"))):
    source = await receipt_record(receipt_id, user)
    return calculate_receipt(source, await events_for(source), (as_of.isoformat() if as_of else datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()))   # 1F.1 India date


@router.post("/{receipt_id}/settlements", response_model=ReceiptResult)
async def settlement(receipt_id: str, request: DeductionSettlement, user=Depends(require_permission("receipt_create"))):
    return await settle_receipt(receipt_id, request, user)


@router.post("/{receipt_id}/events/{event_id}/reverse", response_model=ReceiptResult)
async def reversal(receipt_id: str, event_id: str, request: ReceiptAction, user=Depends(require_permission("receipt_create"))):
    return await reverse_event(receipt_id, event_id, request, user)


@router.post("/{receipt_id}/reverse", response_model=ReceiptResult)
async def original_reversal(receipt_id: str, request: ReceiptAction, user=Depends(require_permission("receipt_create"))):
    return await reverse_receipt(receipt_id, request, user)


@router.put("/{receipt_id}/ra-bill-gst", response_model=ReceiptResult)
async def ra_bill_gst(receipt_id: str, request: RaBillGst, user=Depends(require_permission("receipt_edit"))):
    # R-BUG-185: the card works on the final gross (GST inside), so the saved way and % are that from now on
    return await set_ra_bill_gst(receipt_id, request.ra_bill_gst, user, {"ra_gst_mode": request.ra_gst_mode or "inside",
                                                                         "ra_gst_rate": request.ra_gst_rate if request.ra_bill_gst is not None else None})
