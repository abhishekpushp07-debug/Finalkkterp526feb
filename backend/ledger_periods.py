"""Bounded historical aggregates for date-filtered party ledger openings."""
from datetime import date

from fastapi import HTTPException



def validate_period(from_date, to_date):
    try:
        for value in (from_date, to_date):
            if value and date.fromisoformat(value).isoformat() != value:
                raise ValueError("format")
        if from_date and to_date and from_date > to_date:
            raise ValueError("reversed")
    except ValueError:
        raise HTTPException(400, "Invalid ledger date range") from None

