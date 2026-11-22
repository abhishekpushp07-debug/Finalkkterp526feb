"""Explicit financial dates for converting a delivery into an invoice."""
from datetime import date

from pydantic import BaseModel, ConfigDict, StrictStr, Field, field_validator, model_validator


class InvoiceQuantity(BaseModel):
    line_index: int = Field(ge=0)
    quantity: float = Field(gt=0, allow_inf_nan=False)


class ChallanConversionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    bill_date: StrictStr
    due_date: StrictStr | None = None
    quantities: list[InvoiceQuantity] | None = Field(default=None, max_length=100)
    company_challan_no: StrictStr | None = Field(default=None, max_length=60)
    system_challan_no: StrictStr | None = Field(default=None, max_length=60)
    vehicle_no: StrictStr | None = Field(default=None, max_length=60)

    @field_validator("bill_date", "due_date")
    @classmethod
    def calendar_date(cls, value):
        if value is None:
            return value
        try:
            parsed = date.fromisoformat(value)
        except ValueError:
            raise ValueError("Enter a valid date in YYYY-MM-DD format") from None
        if parsed.isoformat() != value:
            raise ValueError("Enter a valid date in YYYY-MM-DD format")
        return value

    @model_validator(mode="after")
    def due_after_bill(self):
        if self.due_date and self.due_date < self.bill_date:
            raise ValueError("Due date cannot be before bill date")
        return self