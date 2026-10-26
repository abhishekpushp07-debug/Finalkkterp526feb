from typing import Literal

from pydantic import BaseModel, Field, field_validator

from ledger_periods import validate_period


class TransferLineItem(BaseModel):
    item_id: str | None = None
    item_name: str
    unit: str = "nos"
    quantity: float = Field(gt=0, allow_inf_nan=False)
    base_rate: float = Field(default=0, ge=0, allow_inf_nan=False)
    final_rate: float = Field(default=0, ge=0, allow_inf_nan=False)
    rate: float = Field(default=0, ge=0, allow_inf_nan=False)
    amount: float = Field(default=0, ge=0, allow_inf_nan=False)
    adjustment_type: Literal["none", "depreciation", "appreciation"] = "none"
    adjustment_pct: float = Field(default=0, ge=0, le=100, allow_inf_nan=False)
    source_wp_stage_id: str | None = None
    wp_stage_id: str | None = None
    base_rate_source: str | None = None
    final_rate_source: str = "auto_adjusted"


class SiteTransferRequest(BaseModel):
    transfer_date: str
    source_site_id: str
    destination_site_id: str
    line_items: list[TransferLineItem] = Field(min_length=1, max_length=100)
    remarks: str | None = None
    vehicle_no: str | None = None

    @field_validator("transfer_date")
    @classmethod
    def valid_date(cls, value):
        validate_period(None, value)
        return value


class ReceiveLine(BaseModel):
    line_index: int = Field(ge=0)
    quantity: float = Field(default=0, ge=0, allow_inf_nan=False)
    disputed_quantity: float = Field(default=0, ge=0, allow_inf_nan=False)


class TransferReceiptRequest(BaseModel):
    receipt_date: str
    items: list[ReceiveLine] = Field(min_length=1, max_length=100)
    reason: str | None = Field(default=None, max_length=500)

    @field_validator("receipt_date")
    @classmethod
    def valid_date(cls, value):
        validate_period(None, value)
        return value