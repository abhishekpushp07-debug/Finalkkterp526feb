from fastapi import APIRouter, Depends
from deps import get_current_user
from source_corrections import SourceCorrection, SourceCorrectionResponse
from source_action_service import perform_correction

router = APIRouter(prefix="/api/source-actions", tags=["Source-linked corrections"])


@router.post("/{module}/{record_id}", response_model=SourceCorrectionResponse)
async def correct_source(module: str, record_id: str, request: SourceCorrection, user=Depends(get_current_user)):
    result = await perform_correction(module, record_id, request, user)
    return {"message": result["message"], "result": result}