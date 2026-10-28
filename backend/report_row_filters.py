"""Post-scope presentation filters; never replace unknown amounts with zero."""
def matches(row, filters, amount_field, text_fields):
    keyword = (filters.get("keyword") or "").strip().casefold()
    if keyword and keyword not in " ".join(str(row.get(k) or "") for k in text_fields).casefold():
        return False
    amount = row.get(amount_field)
    if amount is None:
        return True  # Retain explicitly unknown records rather than certify an incomplete range.
    low, high = filters.get("amount_min"), filters.get("amount_max")
    return (low is None or amount >= low) and (high is None or amount <= high)