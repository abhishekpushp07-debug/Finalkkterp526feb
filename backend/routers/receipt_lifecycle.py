from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends
from deps import require_permission
from receipt_models import ReceiptAction, DeductionSettlement, ReceiptPositionResult, ReceiptResult
from receipt_service import receipt_record, events_for, calculate_receipt, settle_receipt, reverse_event, reverse_receipt

router = APIRouter(prefix="/api/govt-receipts", tags=["Receipt lifecycle"])


@router.get("/{receipt_id}/position", response_model=ReceiptPositionResult)
async def position(receipt_id: str, as_of: Optional[date] = None, user=Depends(require_permission("receipt_view"))):
    source = await receipt_record(receipt_id, user)
    return calculate_receipt(source, await events_for(source), (as_of or date.today()).isoformat())


@router.post("/{receipt_id}/settlements", response_model=ReceiptResult)
async def settlement(receipt_id: str, request: DeductionSettlement, user=Depends(require_permission("receipt_create"))):
    return await settle_receipt(receipt_id, request, user)


@router.post("/{receipt_id}/events/{event_id}/reverse", response_model=ReceiptResult)
async def reversal(receipt_id: str, event_id: str, request: ReceiptAction, user=Depends(require_permission("receipt_create"))):
    return await reverse_event(receipt_id, event_id, request, user)


@router.post("/{receipt_id}/reverse", response_model=ReceiptResult)
async def original_reversal(receipt_id: str, request: ReceiptAction, user=Depends(require_permission("receipt_create"))):
    return await reverse_receipt(receipt_id, request, user)