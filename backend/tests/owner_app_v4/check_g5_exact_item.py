"""Real Stock Status + Party purchases: picking one item shows that very item, never another item with the same name.

Runs the website's own route code against an in-memory copy (no database write): two items both named "Cement" plus one old
line without an item id. Run: cd /app/backend && python3 tests/owner_app_v4/check_g5_exact_item.py
"""
import asyncio
import sys

sys.path.insert(0, "/app/backend")

from routers import party_purchases, real_stock_status  # noqa: E402

CID = "co-test"
ITEMS = [{"company_id": CID, "id": "cem-a", "name": "Cement", "unit": "bag"}, {"company_id": CID, "id": "cem-b", "name": "Cement", "unit": "bag"},
         {"company_id": CID, "id": "sand", "name": "Sand", "unit": "cft"}]
STOCK = [{"company_id": CID, "site_id": "s1", "item_id": "cem-a", "item_name": "Cement", "unit": "bag", "quantity": 10, "value": 4000},
         {"company_id": CID, "site_id": "s1", "item_id": "cem-b", "item_name": "Cement", "unit": "bag", "quantity": 7, "value": 2450},
         {"company_id": CID, "site_id": "s1", "item_id": "sand", "item_name": "Sand", "unit": "cft", "quantity": 100, "value": 5000}]
LINE = {"unit": "bag", "rate": 400}
TXNS = [{"company_id": CID, "site_id": "s1", "id": "t1", "txn_type": "bill_receive", "txn_date": "2026-11-02", "party_id": "p1", "txn_no": "B-1",
         "items": [{**LINE, "item_id": "cem-a", "item_name": "Cement", "quantity": 10}]},
        {"company_id": CID, "site_id": "s1", "id": "t2", "txn_type": "grn_receive", "txn_date": "2026-11-03", "party_id": "p1", "txn_no": "C-2",
         "items": [{**LINE, "item_id": "cem-b", "item_name": "Cement", "quantity": 7, "rate": 350}]},
        {"company_id": CID, "site_id": "s1", "id": "t3", "txn_type": "grn_receive", "txn_date": "2026-11-04", "party_id": "p1", "txn_no": "C-3",
         "items": [{**LINE, "item_name": "Cement", "quantity": 3}, {"item_name": "Sand", "unit": "cft", "quantity": 20, "rate": 50}]}]
DATA = {"items": ITEMS, "inventory_stock": STOCK, "stock_transactions": TXNS, "site_transfers_v2": [],
        "sites": [{"company_id": CID, "id": "s1", "name": "Site One"}], "parties": [{"company_id": CID, "id": "p1", "name": "Supplier One"}]}


def match(doc, query):
    for key, want in query.items():
        if key == "$and":
            if not all(match(doc, q) for q in want):
                return False
            continue
        if key == "$nor":
            if any(match(doc, q) for q in want):
                return False
            continue
        have = doc.get(key)
        if isinstance(want, dict) and any(k.startswith("$") for k in want):
            for op, arg in want.items():
                ok = {"$in": lambda: have in arg, "$nin": lambda: have not in arg, "$gte": lambda: have is not None and have >= arg,
                      "$lte": lambda: have is not None and have <= arg, "$ne": lambda: have != arg, "$exists": lambda: (key in doc) == arg}[op]()
                if not ok:
                    return False
        elif have != want:
            return False
    return True


class Cursor:
    def __init__(self, rows):
        self.rows = rows

    async def to_list(self, _n):
        return [dict(r) for r in self.rows]

    def __aiter__(self):
        self._it = iter(self.rows)
        return self

    async def __anext__(self):
        try:
            return dict(next(self._it))
        except StopIteration:
            raise StopAsyncIteration from None


class Collection:
    def __init__(self, rows):
        self.rows = rows

    def find(self, query=None, _projection=None):
        return Cursor([r for r in self.rows if match(r, query or {})])


class FakeDB:
    def __getattr__(self, name):
        return self[name]

    def __getitem__(self, name):
        return Collection(DATA.get(name, []))


async def main():
    real_stock_status.db = party_purchases.db = FakeDB()
    owner = {"company_id": CID, "id": "u1", "role": "owner", "is_owner": True}
    bad = []

    def expect(name, ok):
        print("OK " if ok else "BAD", name)
        if not ok:
            bad.append(name)

    one = await real_stock_status.real_stock_status(site_ids="s1", item_ids="cem-a", date_from=None, date_to=None, movement_types=None,
                                                     only_positive=True, user=owner)
    cards = one["item_cards"]
    expect("stock: one card for the picked Cement", len(cards) == 1 and cards[0]["item_id"] == "cem-a")
    expect("stock: only its own 10 bags, not the other Cement's 7", cards and cards[0]["total_qty"] == 10 and cards[0]["total_value"] == 4000)
    expect("stock: bought = its own bill only (10 bags), the nameless old Cement line is left out", cards and cards[0]["total_bought_qty"] == 10)
    expect("stock: total value = 4,000", one["total_stock_value"] == 4000)
    sand = await real_stock_status.real_stock_status(site_ids="s1", item_ids="sand", date_from=None, date_to=None, movement_types=None,
                                                      only_positive=True, user=owner)
    expect("stock: a unique name still finds its old nameless line (Sand bought 20)", sand["item_cards"][0]["total_bought_qty"] == 20)
    every = await real_stock_status.real_stock_status(site_ids="s1", item_ids=None, date_from=None, date_to=None, movement_types=None,
                                                       only_positive=True, user=owner)
    expect("stock: no item picked = all stock (17 bags Cement + Sand)", every["total_stock_value"] == 11450)
    both = await real_stock_status.real_stock_status(site_ids="s1", item_ids="cem-a,cem-b", date_from=None, date_to=None, movement_types=None,
                                                      only_positive=True, user=owner)
    pair = sorted((c["item_id"], c["total_qty"]) for c in both["item_cards"])
    expect("stock: two same-named Cements picked = two cards, each its own id and stock (10 / 7)", pair == [("cem-a", 10), ("cem-b", 7)])
    expect("stock: the two cards carry different names on screen", len({c["item"] for c in both["item_cards"]}) == 2)


    buys = await party_purchases.party_purchases(site_ids="s1", item_ids="cem-a", date_from=None, date_to=None, user=owner)
    lines = [i for p in buys["parties"] for i in p["items"]]
    expect("purchases: only the picked Cement (10 bags, Rs 4,000)", buys["total_value"] == 4000 and [(i["qty"], i["value"]) for i in lines] == [(10, 4000)])
    docs = await party_purchases.party_purchase_documents(item="Cement", unit="bag", party_id="p1", site_ids="s1", item_ids="cem-a",
                                                          date_from=None, date_to=None, user=owner)
    expect("purchase documents: only bill B-1 behind the picked Cement", [d["doc_no"] for d in docs["documents"]] == ["B-1"])
    docs_all = await party_purchase_documents_all(owner)
    expect("purchase documents without a filter: unchanged (all 3 Cement documents)", docs_all == ["C-3", "C-2", "B-1"])
    print("BAD", len(bad), bad)
    return not bad


async def party_purchase_documents_all(owner):
    docs = await party_purchases.party_purchase_documents(item="Cement", unit="bag", party_id="p1", site_ids="s1", item_ids=None,
                                                          date_from=None, date_to=None, user=owner)
    return [d["doc_no"] for d in docs["documents"]]


if __name__ == "__main__":
    sys.exit(0 if asyncio.run(main()) else 1)
