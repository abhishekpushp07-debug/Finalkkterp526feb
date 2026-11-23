from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import HTTPException

import consumption_service
import material_movements
import receipt_invoicing
import transfer_service
from conversion_models import ChallanConversionRequest
from routers import stock_count
from transfer_models import TransferReceiptRequest


pytestmark = pytest.mark.asyncio
USER = {"id": "user-1", "name": "Auditor", "company_id": "company-1", "is_owner": True}


async def test_partial_transfer_receipts_and_returns_conserve_source_value(monkeypatch):
    transfer = {
        "status": "dispatched", "transfer_date": "2025-01-01", "source_site_id": "origin",
        "destination_site_id": "destination", "line_items": [{"item_id": "item-1", "item_name": "Material",
        "unit": "kg", "quantity": 4, "carrying_rate": 0.005, "amount": 0.02}],
    }

    async def update_transfer(query, update):
        transfer.update(update["$set"])

    monkeypatch.setattr(transfer_service, "db", SimpleNamespace(site_transfers_v2=SimpleNamespace(update_one=update_transfer)))
    monkeypatch.setattr(transfer_service, "fetch_transfer", AsyncMock(return_value=transfer))
    monkeypatch.setattr(transfer_service, "valid_site", AsyncMock())
    monkeypatch.setattr(transfer_service, "move_lines", AsyncMock())
    monkeypatch.setattr(transfer_service, "record_movement", AsyncMock(return_value={"id": "stock-txn", "total_amount": 0}))
    monkeypatch.setattr(transfer_service, "create_audit_log", AsyncMock())
    request = TransferReceiptRequest(receipt_date="2025-01-02", items=[{"line_index": 0, "quantity": 1}], reason="Returned cargo")

    for returning in (False, True, False, False):
        result = await transfer_service.receive_or_return("transfer-1", request, USER, returning=returning)

    amounts = [call.args[2][0]["amount"] for call in transfer_service.move_lines.await_args_list]
    assert amounts == [0.01, 0.01, 0, 0]
    assert transfer["line_items"][0]["settled_value"] == 0.02
    assert result["pending_quantity"] == 0


async def test_partial_consumption_returns_conserve_original_issue_value(monkeypatch):
    source = {"site_id": "site-1", "txn_date": "2025-01-01", "items": [
        {"item_id": "item-1", "item_name": "Material", "unit": "kg", "quantity": 4, "amount": 0.02},
    ]}
    prior = {"index": 0, "quantity": 0, "value": Decimal(0)}

    async def prior_returns(limit):
        return [{**prior, "value": float(prior["value"])}]

    async def save_return(user, site, kind, date, lines, **links):
        prior["quantity"] += lines[0]["quantity"]
        prior["value"] += Decimal(str(lines[0]["amount"]))
        return {"id": "stock-txn"}

    transactions = SimpleNamespace(find_one=AsyncMock(return_value=source),
                                   aggregate=Mock(return_value=SimpleNamespace(to_list=prior_returns)))
    monkeypatch.setattr(consumption_service, "db", SimpleNamespace(stock_transactions=transactions))
    monkeypatch.setattr(consumption_service, "valid_site", AsyncMock())
    monkeypatch.setattr(consumption_service, "move_lines", AsyncMock())
    monkeypatch.setattr(consumption_service, "record_movement", save_return)
    monkeypatch.setattr(consumption_service, "create_audit_log", AsyncMock())
    monkeypatch.setattr(consumption_service, "post_material_use", AsyncMock())
    request = consumption_service.ConsumptionReturnRequest(
        return_date="2025-01-02", items=[{"line_index": 0, "quantity": 1}], reason="Unused material",
    )

    for _ in range(4):
        await consumption_service.return_consumption("issue-1", request, USER)

    amounts = [call.args[2][0]["amount"] for call in consumption_service.move_lines.await_args_list]
    assert amounts == [0.01, 0.01, 0, 0]
    assert prior["value"] == Decimal("0.02")


@pytest.mark.parametrize("approval", [False, True])
async def test_stock_count_rejects_mismatched_explicit_unit(monkeypatch, approval):
    rows = [{"item_id": "item-1", "item_name": "Material", "unit": "kg", "quantity": 20, "value": 60}]
    stock = SimpleNamespace(find=Mock(return_value=SimpleNamespace(to_list=AsyncMock(return_value=rows))))
    count_item = {"item_id": "item-1", "item_name": "Material", "unit": "bag", "physical_qty": 3}
    session = {"site_id": "site-1", "status": "pending", "count_no": "SC01", "count_date": "2025-01-01", "items": [
        {**count_item, "variance_qty": 3},
    ]}
    counts = SimpleNamespace(insert_one=AsyncMock(), find_one=AsyncMock(return_value=session),
                             update_one=AsyncMock(return_value=SimpleNamespace(modified_count=1)))
    monkeypatch.setattr(stock_count, "db", SimpleNamespace(inventory_stock=stock, stock_counts=counts))
    monkeypatch.setattr(stock_count, "get_next_number", AsyncMock(return_value="SC01"))
    monkeypatch.setattr(stock_count, "create_audit_log", AsyncMock())
    monkeypatch.setattr(material_movements, "valid_site", AsyncMock(return_value={}))
    monkeypatch.setattr(material_movements, "move_lines", AsyncMock())
    monkeypatch.setattr(material_movements, "record_movement", AsyncMock())

    with pytest.raises(HTTPException, match="Use the stock position's unit") as error:
        if approval:
            await stock_count.approve_stock_count("count-1", stock_count.ApproveStockCountRequest(), USER)
        else:
            request = stock_count.CreateStockCountRequest(site_id="site-1", count_date="2025-01-01", items=[count_item])
            await stock_count.create_stock_count(request, USER)

    assert error.value.status_code == 400
    counts.insert_one.assert_not_awaited()
    material_movements.move_lines.assert_not_awaited()
    if approval:
        assert counts.update_one.await_args.args[1] == {"$set": {"status": "pending"}}


async def test_stock_count_helper_excludes_stage_positions(monkeypatch):
    rows = [{"item_id": "item-1", "item_name": "Material", "unit": "kg", "quantity": 20,
             "avg_rate": 3, "wp_stage_id": None},
            {"item_id": "item-1", "item_name": "Material", "unit": "kg", "quantity": 7,
             "avg_rate": 3, "wp_stage_id": "stage-1"}]

    def find(query, projection):
        visible = [row for row in rows if "wp_stage_id" not in query or row["wp_stage_id"] == query["wp_stage_id"]]
        return SimpleNamespace(to_list=AsyncMock(return_value=visible))

    monkeypatch.setattr(stock_count, "db", SimpleNamespace(inventory_stock=SimpleNamespace(find=find)))

    result = await stock_count.get_site_stock_for_count("site-1", USER)

    assert len(result["items"]) == 1
    assert result["items"][0]["system_qty"] == 20


async def test_invoice_partial_receipt_skips_zero_quantity_lines_and_preserves_indices(monkeypatch):
    challan = {
        "id": "challan-1", "site_id": "site-1", "party_id": "party-1", "party_type": "supplier", "status": "approved",
        "line_items": [{"item_name": "Placeholder", "quantity": 0, "amount": 0},
                       {"item_name": "Material", "quantity": 2, "amount": 20, "rate": 10}],
        "total_amount": 20, "grand_total": 22, "transport_charge": 2,
    }
    bills = []

    async def read_bills(limit):
        return list(bills)

    async def save_bill(bill):
        bills.append(bill)

    async def update_challan(query, update):
        challan.update(update["$set"])

    prior = SimpleNamespace(limit=Mock(return_value=SimpleNamespace(to_list=read_bills)))
    monkeypatch.setattr(receipt_invoicing, "db", SimpleNamespace(
        challans=SimpleNamespace(find_one=AsyncMock(return_value=challan), update_one=update_challan),
        bills=SimpleNamespace(find=Mock(return_value=prior), insert_one=save_bill),
    ))
    monkeypatch.setattr(receipt_invoicing, "get_next_number", AsyncMock(return_value="BILL01"))
    monkeypatch.setattr(receipt_invoicing, "create_audit_log", AsyncMock())
    monkeypatch.setattr(receipt_invoicing, "on_bill_create", AsyncMock())
    request = ChallanConversionRequest(bill_date="2025-01-02", quantities=[{"line_index": 1, "quantity": 1}])

    first = await receipt_invoicing.invoice_challan("challan-1", request, USER)
    last = await receipt_invoicing.invoice_challan("challan-1", None, USER)

    assert first["remaining_quantities"] == [0, 1]
    assert last["remaining_quantities"] == [0, 0]
    assert [bill["source_challan_lines"] for bill in bills] == [[{"line_index": 1, "quantity": 1}]] * 2
    assert [bill["grand_total"] for bill in bills] == [11, 11]
