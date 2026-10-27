"""JSON-safe response boundaries for the dated loan lifecycle."""
from typing import Any, Optional
from pydantic import BaseModel, ConfigDict


class PositionStats(BaseModel):
    model_config = ConfigDict(extra="allow", allow_inf_nan=False)
    principal_outstanding: float
    interest_accrued_total: float
    interest_accrued_unpaid: float
    interest_due_unpaid: float
    interest_paid_total: float
    prepaid_interest: float


class LoanPositionResponse(BaseModel):
    loan_id: str
    as_of: str
    stats: PositionStats
    schedule: list[dict[str, Any]]
    interest_pools: list[dict[str, Any]]
    opening_interest_positions: list[dict[str, Any]] = []
    basis: str


class LoanHistoryResponse(BaseModel):
    entries: list[dict[str, Any]]
    has_more: bool
    next_cursor: Optional[dict[str, str]]


class LoanCommandResponse(BaseModel):
    model_config = ConfigDict(extra="allow")
    message: str