"""Iteration 168: local unit fixtures for purchase item report source-equations."""

from __future__ import annotations

import pytest

import purchase_item_reports as pir


@pytest.mark.asyncio
async def test_q03_q04_local_edge_equations_monkeypatched_complete(monkeypatch):
    # Module: isolated source equation checks for weighted rates, conversion timing, and missing history labels.
    bills_main = [
        {
            "id": "B-001",
            "party_id": "SUP-1",
            "site_id": "SITE-1",
            "bill_date": "2031-01-10",
            "bill_no": "B001",
            "grand_total": 1200,
            "line_items": [
                {"item_id": "ITEM-1", "item_name": "Cement", "unit": "bag", "quantity": 10, "amount": 1000, "rate": 100},
                {"item_id": "ITEM-1", "item_name": "Cement", "unit": "bag", "quantity": 1, "amount": 200, "rate": 200},
            ],
        },
        {
            "id": "B-010",
            "party_id": "SUP-1",
            "site_id": "SITE-1",
            "bill_date": "2031-01-15",
            "bill_no": "B010",
            "grand_total": 120,
            "line_items": [
                {"item_id": "ITEM-1", "item_name": "Cement", "unit": "bag", "quantity": 1, "amount": 120, "rate": 120}
            ],
        },
        {
            "id": "B-003",
            "party_id": "SUP-1",
            "site_id": "SITE-1",
            "bill_date": "2031-01-12",
            "bill_no": "B003",
            "grand_total": 0,
            "line_items": [
                {"item_id": "ITEM-1", "item_name": "Cement", "unit": "bag", "quantity": 2, "amount": 0, "rate": 0}
            ],
        },
        {
            "id": "B-004",
            "party_id": "SUP-1",
            "site_id": "SITE-1",
            "bill_date": "2031-01-13",
            "bill_no": "B004",
            "grand_total": 0,
            "line_items": [
                {"item_id": "ITEM-1", "item_name": "Cement", "unit": "bag", "quantity": 3, "amount": None, "rate": None}
            ],
        },
        {
            "id": "B-005",
            "party_id": "SUP-1",
            "site_id": "SITE-1",
            "bill_date": "2031-01-11",
            "bill_no": "B005",
            "grand_total": 50,
            "line_items": [
                {"item_id": "ITEM-1", "item_name": "Cement", "unit": "kg", "quantity": 1, "amount": 50, "rate": 50}
            ],
        },
        {
            "id": "B-CONV",
            "party_id": "SUP-1",
            "site_id": "SITE-1",
            "bill_date": "2031-01-20",
            "bill_no": "BCONV",
            "source_challan_id": "C-CONV",
            "grand_total": 300,
            "line_items": [
                {"item_id": "ITEM-1", "item_name": "Cement", "unit": "bag", "quantity": 3, "amount": 300, "rate": 100}
            ],
        },
    ]

    challans = [
        {
            "id": "C-CONV",
            "party_id": "SUP-1",
            "site_id": "SITE-1",
            "challan_date": "2031-01-18",
            "is_converted": True,
            "line_items": [{"item_id": "ITEM-1", "item_name": "Cement", "unit": "bag", "quantity": 3, "amount": 300}],
        },
        {
            "id": "C-FUT",
            "party_id": "SUP-1",
            "site_id": "SITE-1",
            "challan_date": "2031-01-05",
            "is_converted": True,
            "converted_bill_id": "B-FUT",
            "line_items": [{"item_id": "ITEM-1", "item_name": "Cement", "unit": "bag", "quantity": 1, "amount": 100}],
        },
        {
            "id": "C-UNB",
            "party_id": "SUP-1",
            "site_id": "SITE-1",
            "challan_date": "2031-01-07",
            "line_items": [{"item_id": "ITEM-1", "item_name": "Cement", "unit": "bag", "quantity": 2, "amount": 0}],
        },
        {
            "id": "C-OLD",
            "party_id": "SUP-1",
            "site_id": "SITE-1",
            "challan_date": "2031-01-06",
            "is_converted": True,
            "converted_bill_id": "B-MISSING",
            "line_items": [{"item_id": "ITEM-1", "item_name": "Cement", "unit": "bag", "quantity": 2, "amount": 200}],
        },
    ]

    linked_lookup = [
        {"source_challan_id": "C-CONV", "bill_date": "2031-01-20"},
        {"source_challan_id": "C-FUT", "bill_date": "2031-02-10"},
    ]

    parties = [{"id": "SUP-1", "name": "Supplier One"}]

    async def fake_complete(collection, query, limit=10000, projection=None):
        if collection == "bills" and "source_challan_id" in query:
            return linked_lookup
        if collection == "bills":
            return bills_main
        if collection == "challans":
            return challans
        if collection == "parties":
            return parties
        return []

    monkeypatch.setattr(pir, "complete", fake_complete)

    user = {"company_id": "C-1"}
    result = await pir.item_purchase_report(user, "2031-01-01", "2031-01-31", "SITE-1", "SUP-1", "ITEM-1", rates=True)

    summary = result["sections"]["summary"]
    by_item = result["sections"]["by_supplier_item"]
    billed = result["sections"]["billed_line_sources"]
    unbilled = result["sections"]["unbilled_receipt_lines"]
    missing = result["sections"]["missing_history"]

    bag_group = next(g for g in by_item if g["item"] == "Cement" and g["unit"] == "bag")
    kg_group = next(g for g in by_item if g["item"] == "Cement" and g["unit"] == "kg")

    # Weighted 10@100 + 1@200 + 1@120 + 2@0 + 3@100 = 1620 / 17
    assert round(float(bag_group["weighted_rate"]), 6) == 95.294118
    assert round(float(bag_group["min_rate"]), 6) == 0.0
    assert round(float(bag_group["max_rate"]), 6) == 200.0
    assert round(float(bag_group["latest_rate"]), 6) == 100.0
    assert bag_group["latest_date"] == "2031-01-20"

    # Units must not be pooled.
    assert round(float(kg_group["weighted_rate"]), 6) == 50.0

    # Converted before cutoff counted once in billed, not in unbilled.
    assert any(r["source_id"] == "B-CONV" for r in billed)
    assert all(r["source_id"] != "C-CONV" for r in unbilled)

    # Future conversion remains unbilled before conversion date.
    assert any(r["source_id"] == "C-FUT" for r in unbilled)

    # Unresolved old conversion is labelled missing and excluded from unbilled.
    assert any(r.get("source_id") == "C-OLD" and "Conversion date/source unavailable" in r.get("status", "") for r in missing)
    assert all(r["source_id"] != "C-OLD" for r in unbilled)

    # Header bridge equation checks.
    complete_headers = [h for h in result["sections"]["invoice_header_bridge"] if h.get("invoice_face") is not None and h.get("verified_all_line_value") is not None and h.get("header_or_unallocated_difference") is not None]
    assert complete_headers
    for h in complete_headers:
        assert round(float(h["invoice_face"]) - float(h["verified_all_line_value"]), 2) == round(float(h["header_or_unallocated_difference"]), 2)

    assert summary["invoice_count"] == len(bills_main)
    assert summary["unbilled_receipt_count"] == 2