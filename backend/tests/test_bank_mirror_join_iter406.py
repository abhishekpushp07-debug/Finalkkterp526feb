"""Phase 10 speed pass: bank_ledger.exclude_mirrored uses two indexed joins; it must leave out exactly the rows the old $expr join did."""
import sys

import pymongo
import pytest
from dotenv import dotenv_values

sys.path.insert(0, "/app/backend")
from bank_ledger import exclude_mirrored

ENV = dotenv_values("/app/backend/.env")
DB = pymongo.MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
SOURCES = (("salary_payments", "source_salary_payment_id"), ("expenses", "source_expense_id"), ("loan_payments_v2", "source_loan_payment_id"))


def old_join(source_field):
    return [{"$lookup": {"from": "payments", "let": {"source_id": "$id", "company": "$company_id", "main_id": "$source_payment_id"},
        "pipeline": [{"$match": {"$expr": {"$and": [
            {"$eq": ["$company_id", "$$company"]},
            {"$or": [{"$eq": [f"${source_field}", "$$source_id"]}, {"$eq": ["$id", "$$main_id"]}]}]}}},
            {"$limit": 1}, {"$project": {"_id": 0, "id": 1}}], "as": "_mirror"}},
        {"$match": {"_mirror": {"$eq": []}}}]


def kept(collection, cid, stages):
    return sorted(d["id"] for d in DB[collection].aggregate([{"$match": {"company_id": cid}}, *stages, {"$project": {"_id": 0, "id": 1}}]))


@pytest.mark.parametrize("collection,field", SOURCES)
def test_same_rows_left_out_in_every_company(collection, field):
    companies = DB[collection].distinct("company_id")
    assert companies
    for cid in companies:
        assert kept(collection, cid, exclude_mirrored(field)) == kept(collection, cid, old_join(field)), (collection, cid)


def test_joins_use_the_mirror_indexes():
    names = DB.payments.index_information()
    assert {f"payments_mirror_{f}" for _, f in SOURCES} <= set(names)
    cid = DB.companies.find_one({"code": "ST7301"}, {"id": 1})["id"]
    plan = DB.command("explain", {"aggregate": "salary_payments", "cursor": {},
                                  "pipeline": [{"$match": {"company_id": cid}}, *exclude_mirrored("source_salary_payment_id")]},
                      verbosity="executionStats")
    join = next(s for s in plan["stages"] if "$lookup" in s)
    assert join["collectionScans"] == 0 and "payments_mirror_source_salary_payment_id" in join["indexesUsed"]
    rows = DB.salary_payments.count_documents({"company_id": cid})
    assert join["totalDocsExamined"] <= rows * 2   # was ~290 payments read per salary payment


def test_output_rows_carry_no_extra_field():
    cid = DB.companies.find_one({"code": "ST7301"}, {"id": 1})["id"]
    for collection, field in SOURCES:
        for doc in DB[collection].aggregate([{"$match": {"company_id": cid}}, *exclude_mirrored(field), {"$limit": 5}]):
            assert "_mirror_main" not in doc and doc.get("_mirror") == []


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
